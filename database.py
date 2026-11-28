"""Gem en måling og dens konsekvenser i én transaktion."""

from contextlib import closing
import os
from uuid import uuid4


class Maalekonflikt(Exception):
    """En anden temperatur er allerede registreret for møllen og tidspunktet."""


class DatabaseUtilgaengelig(Exception):
    """Transaktionen kunne ikke fuldføres."""


def gem_maaling(forbindelse, maaling, parameter="%s"):
    maaling_id = str(uuid4())
    noegle = (maaling["turbine_id"], maaling["measured_at"])
    dublet_sql = "ON DUPLICATE KEY UPDATE id=measurements.id"
    if parameter == "?":
        dublet_sql = "ON CONFLICT (turbine_id, measured_at) DO NOTHING"

    try:
        with closing(forbindelse.cursor()) as cursor:
            def koer(sql, vaerdier):
                cursor.execute(sql.replace("%s", parameter), vaerdier)

            koer(
                """INSERT INTO measurements
                   (id, turbine_id, measured_at, temperature_c, alarm_required)
                   VALUES (%s, %s, %s, %s, %s) """ + dublet_sql,
                (maaling_id, *noegle, maaling["temperature_c"], maaling["alarm_required"]),
            )
            koer("SELECT id, temperature_c FROM measurements WHERE turbine_id=%s AND measured_at=%s", noegle)
            gemt_id, temperatur = cursor.fetchone()
            if temperatur != maaling["temperature_c"]:
                raise Maalekonflikt("Der findes allerede en anden måling for møllen på dette tidspunkt.")
            if gemt_id == maaling_id:
                event_sql = "INSERT INTO domain_events (measurement_id, event_type) VALUES (%s, %s)"
                koer(event_sql, (gemt_id, "Sensor Value Received"))
                if maaling["alarm_required"]:
                    koer(event_sql, (gemt_id, "Anomaly Detected"))
                    koer("INSERT INTO alarms (measurement_id, status) VALUES (%s, %s)", (gemt_id, "open"))
        forbindelse.commit()
        return gemt_id
    except Exception:
        forbindelse.rollback()
        raise


def gem_i_mysql(maaling):
    import mysql.connector

    try:
        with closing(mysql.connector.connect(
            host=os.environ["MYSQL_HOST"],
            database=os.environ["MYSQL_DATABASE"],
            user=os.environ["MYSQL_USER"],
            password=os.environ["MYSQL_PASSWORD"],
            connection_timeout=4,
        )) as forbindelse:
            return gem_maaling(forbindelse, maaling)
    except mysql.connector.Error as fejl:
        raise DatabaseUtilgaengelig from fejl
