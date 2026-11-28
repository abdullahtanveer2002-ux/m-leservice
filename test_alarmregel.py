import unittest

from alarmregel import skal_oprette_alarm


class AlarmregelTest(unittest.TestCase):
    def test_under_graensen(self):
        self.assertFalse(skal_oprette_alarm(79))

    def test_paa_graensen(self):
        self.assertFalse(skal_oprette_alarm(80))

    def test_over_graensen(self):
        self.assertTrue(skal_oprette_alarm(80.1))

    def test_ugyldig_temperatur(self):
        for temperatur in ("varm", True, None, float("nan"), float("inf")):
            with self.subTest(temperatur=temperatur):
                with self.assertRaises(ValueError):
                    skal_oprette_alarm(temperatur)


if __name__ == "__main__":
    unittest.main()
