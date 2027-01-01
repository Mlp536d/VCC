import json
from datetime import datetime, timezone
from pathlib import Path

import httpx
import pytest

import vcc.http
from vcc.__main__ import main
from vcc.etat import Etat, charger, sauver
from vcc.modeles import Niveau

FX = Path("tests/fixtures")
MAINTENANT = datetime(2027, 1, 1, 10, 5, tzinfo=timezone.utc)
HUBEAU = json.loads((FX / "hubeau_pommeuse.json").read_text(encoding="utf-8"))


def vigilance(niv):
    g = json.loads((FX / "vigicrues_infovigicru_extrait.geojson").read_text(encoding="utf-8"))
    for f in g["features"]:
        if f["properties"]["CdEntCru"] == "IF16":
            f["properties"]["NivInfViCr"] = niv
    return g


class Faux:
    def __init__(self, niv=1, callmebot=200, pannes=()):
        self.niv, self.callmebot, self.pannes, self.envois, self.pings = niv, callmebot, pannes, [], []

    def __call__(self, req):
        h = req.url.host
        if h in self.pannes:
            return httpx.Response(503)
        if h == "hubeau.eaufrance.fr":
            d = dict(HUBEAU)
            d["data"] = [dict(o, code_station=req.url.params["code_entite"]) for o in HUBEAU["data"]]
            return httpx.Response(206, json=d)
        if h == "www.vigicrues.gouv.fr":
            if "previsions" in req.url.path:
                return httpx.Response(200, json=json.loads((FX / "vigicrues_previsions_pommeuse_vide.json").read_text(encoding="utf-8")))
            return httpx.Response(200, json=vigilance(self.niv))
        if h == "api.callmebot.com":
            self.envois.append(req.url.params["text"])
            return httpx.Response(self.callmebot, text="Message queued")
        if h == "hc-ping.com":
            self.pings.append(str(req.url))
            return httpx.Response(200)
        return httpx.Response(404)


@pytest.fixture(autouse=True)
def env(monkeypatch):
    monkeypatch.setenv("VCC_CALLMEBOT_PHONE", "+33612345678")
    monkeypatch.setenv("VCC_CALLMEBOT_APIKEY", "987654")
    monkeypatch.setenv("VCC_HEALTHCHECK_URL", "https://hc-ping.com/test")
    monkeypatch.setattr(vcc.http, "attendre", lambda s: None)


def lancer(faux, etat_path, *args):
    return main(["--etat", str(etat_path), *args], client=httpx.Client(transport=httpx.MockTransport(faux)), maintenant=MAINTENANT)


def test_premier_lancement_vert_silencieux(tmp_path):
    f, e = Faux(niv=1), tmp_path / "etat.json"
    assert lancer(f, e) == 0
    assert f.envois == [] and charger(e).niveau_annonce == Niveau.VERT
    assert f.pings == ["https://hc-ping.com/test"]


def test_passage_orange_envoie_et_sauve(tmp_path):
    f, e = Faux(niv=3), tmp_path / "etat.json"
    assert lancer(f, e) == 0
    assert len(f.envois) == 1 and f.envois[0].startswith("🟠 VIGIE CRUE COULOMMIERS - ORANGE")
    assert charger(e).niveau_annonce == Niveau.ORANGE


def test_echec_envoi_ne_sauve_pas_etat(tmp_path):
    f, e = Faux(niv=3, callmebot=500), tmp_path / "etat.json"
    sauver(Etat(), e)
    assert lancer(f, e) == 1
    assert charger(e).niveau_annonce == Niveau.VERT and charger(e).echecs_envoi == 1
    assert f.pings == ["https://hc-ping.com/test/fail"]


def test_dry_run_n_envoie_rien(tmp_path, capsys):
    f, e = Faux(niv=3), tmp_path / "etat.json"
    assert lancer(f, e, "--dry-run") == 0
    assert f.envois == [] and not e.exists() and f.pings == []
    assert "ORANGE" in capsys.readouterr().out


def test_vigicrues_en_panne_pas_de_plantage(tmp_path):
    f, e = Faux(pannes=("www.vigicrues.gouv.fr",)), tmp_path / "etat.json"
    assert lancer(f, e) == 0
    assert f.envois == []


def test_toutes_sources_en_panne(tmp_path):
    f, e = Faux(pannes=("www.vigicrues.gouv.fr", "hubeau.eaufrance.fr")), tmp_path / "etat.json"
    assert lancer(f, e) == 0
    assert f.envois and f.envois[0].startswith("⚠️ VIGIE CRUE COULOMMIERS - DONNÉES INDISPONIBLES")
    assert f.pings == ["https://hc-ping.com/test/fail"]


def test_test_envoi(tmp_path):
    f, e = Faux(), tmp_path / "etat.json"
    assert lancer(f, e, "--test-envoi") == 0
    assert f.envois == ["VCC - test\nInfo indicative, non officielle."]
    assert not e.exists()


def test_secrets_manquants(tmp_path, monkeypatch):
    monkeypatch.delenv("VCC_CALLMEBOT_APIKEY")
    f, e = Faux(niv=3), tmp_path / "etat.json"
    assert lancer(f, e) == 1
    assert f.envois == [] and not e.exists()


def test_vigicrues_en_panne_depuis_2h_ping_fail_et_message(tmp_path):
    e = tmp_path / "etat.json"
    from datetime import timedelta
    sauver(Etat(derniere_couleur=None, derniere_vigicrues_ok_utc=MAINTENANT - timedelta(hours=2),
                derniere_donnee_ok_utc=MAINTENANT), e)
    f = Faux(pannes=("www.vigicrues.gouv.fr",))
    assert lancer(f, e) == 0
    assert f.envois and f.envois[0].startswith("⚠️ VIGIE CRUE COULOMMIERS - VIGICRUES INDISPONIBLE")
    assert f.pings == ["https://hc-ping.com/test/fail"]


def test_trois_echecs_d_envoi_puis_l_etat_avance(tmp_path):
    e = tmp_path / "etat.json"
    f = Faux(niv=3, callmebot=500)
    for _ in range(2):
        assert lancer(f, e) == 1
        assert charger(e).niveau_annonce == Niveau.VERT
    assert lancer(f, e) == 1
    assert charger(e).niveau_annonce == Niveau.ORANGE
    assert len(f.envois) == 3
