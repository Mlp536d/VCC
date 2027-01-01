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
    assert parse_prevision(charger("vigicrues_previsions_pommeuse_vide.json")) is None
    assert parse_prevision({}) is None


def test_parse_prevision_pic_tendance_centrale():
    p = parse_prevision(charger("vigicrues_previsions_exemple.json"))
    assert p.hauteur_m == pytest.approx(2.43)
    assert p.date_utc == datetime(2027, 1, 1, 21, 0, tzinfo=timezone.utc)


def test_get_json_tolere_commentaire_html_en_tete():
    def handler(request):
        return httpx.Response(200, text='<!-- VIGICRUES 1.12.7 -->\n{"a": 1}')
    client = httpx.Client(transport=httpx.MockTransport(handler))
    assert get_json(client, "https://exemple.fr/x", sleep=lambda s: None) == {"a": 1}
