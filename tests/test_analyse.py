import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from vcc.analyse import mesures_valides, montee_active, tendance_cm_h
from vcc.config import load_config
from vcc.modeles import Mesure
from vcc.sources.hubeau import parse_hubeau

CFG = load_config(Path("config/vcc.toml"))
T = datetime(2027, 1, 15, 12, 0, tzinfo=timezone.utc)


def serie(pente_cm_h, duree_h, pas_min=10, depart_m=1.0, fin=T):
    n = int(duree_h * 60 / pas_min)
    return [
        Mesure("F652000101", fin - timedelta(minutes=pas_min * (n - i)), depart_m + pente_cm_h / 100 * (pas_min * i / 60))
        for i in range(n + 1)
    ]


def test_parse_hubeau_convertit_mm_en_m():
    data = json.loads(Path("tests/fixtures/hubeau_pommeuse.json").read_text(encoding="utf-8"))
    mesures = parse_hubeau(data)
    assert len(mesures) == 30
    plus_recente = max(mesures, key=lambda m: m.date_utc)
    assert plus_recente.hauteur_m == pytest.approx(-0.01)
    assert plus_recente.date_utc == datetime(2027, 1, 1, 10, 0, tzinfo=timezone.utc)
    assert plus_recente.station == "F655000101"


def test_parse_hubeau_ignore_valeur_invalide():
    data = {"data": [{"code_station": "X", "date_obs": "2027-01-01T10:00:00Z", "resultat_obs": None},
                     {"code_station": "X", "date_obs": "pas une date", "resultat_obs": 5.0},
                     {"code_station": "X", "date_obs": "2027-01-01T10:10:00Z", "resultat_obs": 120.0}]}
    assert [m.hauteur_m for m in parse_hubeau(data)] == [pytest.approx(0.12)]


def test_parse_hubeau_reponse_vide():
    assert parse_hubeau({}) == []


def test_mesure_trop_ancienne_ignoree():
    s91 = serie(0, 1, fin=T - timedelta(minutes=91))
    s89 = serie(0, 1, fin=T - timedelta(minutes=89))
    assert mesures_valides(s91, T, CFG) == []
    assert len(mesures_valides(s89, T, CFG)) == len(s89)


def test_saut_capteur_ignore():
    base = serie(0, 1, pas_min=15)
    fautive = base[:-1] + [Mesure(base[-1].station, base[-1].date_utc, base[-2].hauteur_m + 0.51)]
    correcte = base[:-1] + [Mesure(base[-1].station, base[-1].date_utc, base[-2].hauteur_m + 0.49)]
    assert len(mesures_valides(fautive, T, CFG)) == len(base) - 1
    assert len(mesures_valides(correcte, T, CFG)) == len(base)


def test_tendance_pente():
    assert tendance_cm_h(serie(10, 2), 2, 8, T) == pytest.approx(10.0, abs=0.1)


def test_tendance_trop_peu_de_mesures():
    s = serie(10, 2, pas_min=20)  # 7 mesures sur 2 h
    assert len(s) == 7
    assert tendance_cm_h(s, 2, 8, T) is None


def test_montee_declenche_a_5():
    assert montee_active(serie(5.0, 2, pas_min=15), False, T, CFG) is True
    assert montee_active(serie(4.9, 2, pas_min=15), False, T, CFG) is False


def test_montee_reste_active_au_dessus_de_1():
    assert montee_active(serie(1.2, 3), True, T, CFG) is True
    assert montee_active(serie(0.9, 3), True, T, CFG) is False


def test_montee_sans_donnees():
    assert montee_active([], False, T, CFG) is False


def test_deux_valeurs_aberrantes_consecutives_ignorees():
    s = serie(0, 2, pas_min=10, depart_m=0.80)
    s[-3] = Mesure(s[-3].station, s[-3].date_utc, 1.80)
    s[-2] = Mesure(s[-2].station, s[-2].date_utc, 1.80)
    assert len(mesures_valides(s, T, CFG)) == len(s) - 2
    assert montee_active(s, False, T, CFG) is False


def test_palier_capteur_durable_ne_declenche_pas():
    s = serie(0, 2, pas_min=10, depart_m=0.80)
    s = s[:7] + [Mesure(m.station, m.date_utc, m.hauteur_m + 0.60) for m in s[7:]]
    assert montee_active(s, False, T, CFG) is False


def test_montee_reste_active_sans_donnees():
    assert montee_active([], True, T, CFG) is True


def test_montee_detectee_avec_60_min_de_retard_de_publication():
    s = serie(10, 2, pas_min=10, fin=T - timedelta(minutes=60))
    assert montee_active(s, False, T, CFG) is True
