"""Temperaturlogger: Alarm bei Übertemperatur."""

GRENZE_GRAD = 28.0
# Eingebundene Version des Sensormoduls; muss zur Stückliste bestandteile.toml passen.
SENSORMODUL = "2.1.0"


# [impl->req~SAF-0001~1]
def alarm(temperatur_grad: float) -> bool:
    """Alarm, sobald die Temperatur die Grenze überschreitet; genau an der Grenze noch nicht."""
    return temperatur_grad > GRENZE_GRAD


# [impl->req~USE-0003~1, req~USE-0004~1]
def statusleuchte(alarm_aktiv: bool) -> str:
    """Farbe der Statusleuchte: rot bei Alarm, sonst grün."""
    return "rot" if alarm_aktiv else "grün"


def messzyklus(sensor) -> str:
    """Ein Durchlauf vom Sensor bis zur Leuchte."""
    return statusleuchte(alarm(sensor()))


# [impl->req~SEC-0001~1]
def sende(messwerte: list[float], empfaenger: str, gekoppelt: set[str]) -> list[float]:
    """Messwerte für den Empfänger; ein nicht gekoppeltes Gerät erhält keine."""
    return list(messwerte) if empfaenger in gekoppelt else []
