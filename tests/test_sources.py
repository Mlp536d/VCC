import json
from datetime import datetime, timezone
from pathlib import Path

import httpx
import pytest

from vcc.http import get_json
from vcc.modeles import Couleur
from vcc.sources.vigicrues import parse_couleur, parse_prevision

FX = Path("tests/fixtures")


def charger(nom):
    return json.loads((FX / nom).read_text(encoding="utf-8"))


def test_parse_couleur_fixture_reelle():
    data = charger("vigicrues_infovigicru_extrait.geojson")
    assert parse_couleur(data, "IF16") == Couleur.VERT
    assert parse_couleur(data, "CO3") == Couleur.ORANGE
    assert parse_couleur(data, "LC134") == Couleur.JAUNE


def test_parse_couleur_troncon_absent():
    assert parse_couleur(charger("vigicrues_infovigicru_extrait.geojson"), "ZZ99") is None


@pytest.mark.parametrize("niv", [0, 5, "3", None, 2.5])
def test_parse_couleur_valeur_inconnue(niv):
    data = {"features": [{"properties": {"CdEntCru": "IF16", "NivInfViCr": niv}}]}
    assert parse_couleur(data, "IF16") is None


def test_parse_couleur_reponse_invalide():
    assert parse_couleur([], "IF16") is None
    assert parse_couleur({"features": "x"}, "IF16") is None


def test_parse_prevision_absente():
    t = datetime(2027, 1, 1, 14, 0, tzinfo=timezone.utc)
    assert parse_prevision(charger("vigicrues_previsions_pommeuse_vide.json"), t) is None
    assert parse_prevision({}, t) is None


def test_parse_prevision_pic_tendance_centrale():
    p = parse_prevision(charger("vigicrues_previsions_exemple.json"), datetime(2027, 1, 1, 14, 0, tzinfo=timezone.utc))
    assert p.hauteur_m == pytest.approx(2.43)
    assert p.date_utc == datetime(2027, 1, 1, 21, 0, tzinfo=timezone.utc)


def test_get_json_tolere_commentaire_html_en_tete():
    def handler(request):
        return httpx.Response(200, text='<!-- VIGICRUES 1.12.7 -->\n{"a": 1}')
    client = httpx.Client(transport=httpx.MockTransport(handler))
    assert get_json(client, "https://exemple.fr/x", sleep=lambda s: None) == {"a": 1}


MAINTENANT = datetime(2027, 1, 1, 18, 30, tzinfo=timezone.utc)


def test_prevision_ignore_les_points_passes_et_aberrants():
    data = {"Simul": {"DtProdSimul": "2027-01-01T13:51:38+00:00", "Prevs": [
        {"DtPrev": "2027-01-01T17:00:00+00:00", "ResMoyPrev": 9.0},
        {"DtPrev": "2027-01-01T19:00:00+00:00", "ResMoyPrev": 2.5},
        {"DtPrev": "2027-01-01T20:00:00+00:00", "ResMoyPrev": 55.0},
        {"DtPrev": "2027-01-01T21:00:00+00:00", "ResMoyPrev": 2.1}]}}
    p = parse_prevision(data, MAINTENANT)
    assert p.hauteur_m == pytest.approx(2.5) and p.fin_horizon is False


def test_prevision_qui_monte_encore_en_fin_d_horizon():
    p = parse_prevision(charger("vigicrues_previsions_exemple.json"), MAINTENANT)
    assert p.hauteur_m == pytest.approx(2.43) and p.fin_horizon is True


def test_prevision_trop_ancienne_ignoree():
    data = charger("vigicrues_previsions_exemple.json")
    assert parse_prevision(data, datetime(2027, 1, 2, 18, 0, tzinfo=timezone.utc)) is None
