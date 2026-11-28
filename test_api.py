import unittest
import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from database import gem_maaling

from api import app


class MaalingAPITest(unittest.TestCase):
    def setUp(self):
        self.klient = app.test_client()
        self.enterContext(patch("api.gem_i_mysql", self.gem))
        app.testing = True
        self.addCleanup(setattr, app, "testing", False)
        mappe = self.enterContext(TemporaryDirectory())
        self.db = Path(mappe) / "test.db"
        with self.forbind() as db:
            db.executescript(Path(__file__).with_name("schema.sql").read_text())

    def forbind(self):
        db = sqlite3.connect(self.db)
        self.addCleanup(db.close)
        db.execute("PRAGMA foreign_keys = ON")
        return db

    def gem(self, maaling):
        return gem_maaling(self.forbind(), maaling, parameter="?")

    def send_maaling(self, temperatur, sekund=0):
        svar = self.klient.post("/measurements", json={
            "turbine_id": "VM-17",
            "measured_at": f"2026-11-25T10:15:{sekund:02d}Z",
            "temperature_c": temperatur,
        })
        return svar.status_code, svar.get_json()

    def test_gyldige_maalinger(self):
        for sekund, (temperatur, alarm) in enumerate([(65, False), (80, False), (85, True)]):
            with self.subTest(temperatur=temperatur):
                status, resultat = self.send_maaling(temperatur, sekund)
                self.assertEqual(status, 200)
                self.assertEqual(resultat["turbine_id"], "VM-17")
                self.assertIs(resultat["alarm_required"], alarm)

    def test_ugyldig_temperatur(self):
        status, resultat = self.send_maaling("varm")
        self.assertEqual(status, 400)
        self.assertIn("error", resultat)

        self.assertEqual(self.forbind().execute("SELECT COUNT(*) FROM measurements").fetchone()[0], 0)

    def test_persisteret_hoej_og_normal_maaling(self):
        self.send_maaling(65, 1)
        _, svar = self.send_maaling(85, 2)
        self.send_maaling(85, 2)
        db = self.forbind()
        self.assertEqual(db.execute("SELECT COUNT(*) FROM measurements").fetchone()[0], 2)
        self.assertEqual(db.execute("SELECT COUNT(*) FROM domain_events").fetchone()[0], 3)
        self.assertEqual(db.execute("SELECT measurement_id, status FROM alarms").fetchall(),
                         [(svar["measurement_id"], "open")])
        events = db.execute("SELECT event_type FROM domain_events WHERE measurement_id=?",
                            (svar["measurement_id"],)).fetchall()
        self.assertEqual(set(events), {("Sensor Value Received",), ("Anomaly Detected",)})

    def test_modstridende_gentagelse(self):
        self.send_maaling(65)
        status, _ = self.send_maaling(85)
        self.assertEqual(status, 409)
        self.assertEqual(self.forbind().execute("SELECT temperature_c FROM measurements").fetchall(), [(65,)])

    def test_fejl_ruller_hele_transaktionen_tilbage(self):
        with self.forbind() as db:
            db.execute("CREATE TRIGGER stop_alarm BEFORE INSERT ON alarms "
                       "BEGIN SELECT RAISE(ABORT, 'testfejl'); END")
        with self.assertRaises(sqlite3.IntegrityError):
            self.send_maaling(85)
        for tabel in ("measurements", "domain_events", "alarms"):
            self.assertEqual(self.forbind().execute(f"SELECT COUNT(*) FROM {tabel}").fetchone()[0], 0)
