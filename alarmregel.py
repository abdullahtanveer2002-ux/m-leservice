"""Alarmregel for temperaturmålinger i demonstrationen."""

from math import isfinite

ALARMGRAENSE_C = 80


def skal_oprette_alarm(temperatur_c: int | float) -> bool:
    """Afgør, om en temperatur overskrider demonstrationsgrænsen."""
    if type(temperatur_c) not in (int, float):
        raise ValueError("Temperaturen skal være et tal i grader Celsius.")
    if isinstance(temperatur_c, float) and not isfinite(temperatur_c):
        raise ValueError("Temperaturen skal være et endeligt tal.")
    return temperatur_c > ALARMGRAENSE_C
