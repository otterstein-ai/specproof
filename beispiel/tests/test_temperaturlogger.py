from temperaturlogger import alarm, messzyklus, sende, statusleuchte


# [utest~test_alarm_ueber_28_grad~1->req~SAF-0001~1]
def test_alarm_ueber_28_grad():
    assert alarm(28.5)


# [utest~test_kein_alarm_genau_bei_28_grad~1->req~SAF-0001~1]
def test_kein_alarm_genau_bei_28_grad():
    assert not alarm(28.0)


# [utest~test_gruen_ohne_alarm~1->req~USE-0003~1]
def test_gruen_ohne_alarm():
    assert statusleuchte(alarm(20.0)) == "grün"


# [itest~test_rot_vom_sensor_bis_zur_leuchte~1->req~USE-0004~1]
def test_rot_vom_sensor_bis_zur_leuchte():
    assert messzyklus(lambda: 28.5) == "rot"


# [negtest~test_fremdes_geraet_erhaelt_nichts~1->req~SEC-0001~1]
def test_fremdes_geraet_erhaelt_nichts():
    assert sende([21.5], "fremd", {"eigen"}) == []


def test_gekoppeltes_geraet_erhaelt_messwerte():
    assert sende([21.5], "eigen", {"eigen"}) == [21.5]
