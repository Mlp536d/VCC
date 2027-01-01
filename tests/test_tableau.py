import json
import threading
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx
import pytest

import vcc.http
from vcc.config import load_config
from vcc.sources.meteo import parse_meteo
from vcc.sources.vigicrues import parse_bulletin, parse_crues, parse_serie_previsions
from vcc.tableau.collecte import collecter
from vcc.tableau.serveur import Cache, creer_serveur

CFG = load_config(Path("config/vcc.toml"))
FX = Path("tests/fixtures")
MAINTENANT = datetime(2027, 1, 1, 18, 20, tzinfo=timezone.utc)


def charger(nom):
    return json.loads((FX / nom).read_text(encoding="utf-8"))


def test_config_tableau():
    assert CFG.tableau.aubetin == "F657000201" and CFG.tableau.port == 8000


def test_parse_meteo():
    m = parse_meteo(charger("openmeteo_extrait.json"), MAINTENANT)
    assert m["pluie"] == [["2026-12-30", 20.8, False], ["2026-12-31", 1.4, False], ["2027-01-01", 13.8, False], ["2027-01-02", 0.2, True]]
    assert m["sol_actuel"] == pytest.approx(0.427)  # 18h20 UTC = 19h20 Paris
    assert m["sol_7j"] == pytest.approx(0.376)


def test_parse_meteo_invalide():
    assert parse_meteo({}, MAINTENANT) is None


def test_parse_crues():
    assert parse_crues(charger("vigicrues_station_pommeuse_extrait.json")) == [
        ["Crue du 10/10/2024", 3.74, 133], ["Crue du 01/06/2016", 3.42, 109], ["Crue 22/01/2018", 2.9, 77]]
    assert parse_crues({"VigilanceCrues": {"CruesHistoriques": [{"LbUsuel": 5, "ValHauteur": "x"}]}}) == []


def test_parse_bulletin():
    assert parse_bulletin(charger("vigicrues_infovigicru_extrait.geojson")) == datetime(2027, 1, 1, 14, 55, 19, tzinfo=timezone.utc)
    assert parse_bulletin({}) is None


def test_parse_serie_previsions():
    s = parse_serie_previsions(charger("vigicrues_previsions_exemple.json"), datetime(2027, 1, 1, 18, 30, tzinfo=timezone.utc))
    assert s[0] == ["2027-01-01T19:00:00+00:00", 1.97, 2.21, 2.45] and len(s) == 3


class Faux:
    def __init__(self, pannes=()):
        self.pannes = pannes

    def __call__(self, req):
        h, p = req.url.host, req.url.path
        if h in self.pannes:
            return httpx.Response(503)
        if h == "hubeau.eaufrance.fr":
            code, g = req.url.params["code_entite"], req.url.params["grandeur_hydro"]
            obs = [{"code_station": code, "date_obs": (MAINTENANT - timedelta(minutes=10 * i)).strftime("%Y-%m-%dT%H:%M:00Z"),
                    "resultat_obs": (1000 + 10 * (30 - i)) if g == "H" else 3590} for i in range(0, 200)]
            return httpx.Response(206, json={"data": obs})
        if h == "www.vigicrues.gouv.fr":
            if "station" in p:
                return httpx.Response(200, json=charger("vigicrues_station_pommeuse_extrait.json"))
            if "previsions" in p:
                return httpx.Response(200, json=charger("vigicrues_previsions_pommeuse_vide.json"))
            return httpx.Response(200, json=charger("vigicrues_infovigicru_extrait.geojson"))
        if h == "api.open-meteo.com":
            return httpx.Response(200, json=charger("openmeteo_extrait.json"))
        return httpx.Response(404)


@pytest.fixture(autouse=True)
def sans_attente(monkeypatch):
    monkeypatch.setattr(vcc.http, "attendre", lambda s: None)


def test_collecter_complet():
    with httpx.Client(transport=httpx.MockTransport(Faux())) as c:
        d = collecter(c, CFG, MAINTENANT)
    assert d["vigilance"]["couleur"] == "VERT" and d["erreurs"] == []
    assert [s["nom"] for s in d["stations"]] == ["Meilleray", "Pommeuse", "Aubetin"]
    mei = d["stations"][0]
    assert mei["dernier"][1] == pytest.approx(1.3) and mei["debit"] == pytest.approx(3.59)
    assert mei["crues"][0][1] == 3.74
    heures = [p[0][:13] for p in mei["serie"]]
    assert len(heures) == len(set(heures))  # un point par heure au plus
    assert d["montee"] is True and d["niveau"] == "MONTEE"  # +60 cm/h dans le faux
    assert d["meteo"]["pluie"][0] == ["2026-12-30", 20.8, False]
    json.dumps(d)  # sérialisable


def test_collecter_sources_en_panne():
    with httpx.Client(transport=httpx.MockTransport(Faux(pannes=("www.vigicrues.gouv.fr", "api.open-meteo.com")))) as c:
        d = collecter(c, CFG, MAINTENANT)
    assert d["vigilance"]["couleur"] is None and d["meteo"] is None
    assert "Vigicrues" in d["erreurs"] and "Météo" in d["erreurs"]
    assert d["stations"][1]["dernier"] is not None


def test_cache_ttl():
    appels = []
    horloge = [0.0]
    cache = Cache(lambda: appels.append(1) or {"n": len(appels)}, ttl_s=600, horloge=lambda: horloge[0])
    assert cache.lire() == {"n": 1} and cache.lire() == {"n": 1}
    horloge[0] = 601
    assert cache.lire() == {"n": 2}


def test_serveur_local(tmp_path):
    (tmp_path / "index.html").write_text("<!DOCTYPE html><title>t</title>", encoding="utf-8")
    srv = creer_serveur(tmp_path, Cache(lambda: {"ok": 1}, ttl_s=600), port=0)
    assert srv.server_address[0] == "127.0.0.1"
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    try:
        assert json.loads(urllib.request.urlopen(base + "/api/donnees").read()) == {"ok": 1}
        assert b"<title>t</title>" in urllib.request.urlopen(base + "/").read()
        with pytest.raises(urllib.error.HTTPError):
            urllib.request.urlopen(base + "/../config/vcc.toml")
    finally:
        srv.shutdown()


def test_page_tableau_presente_et_sans_tiret_long():
    from vcc.tableau.__main__ import STATIC
    page = (STATIC / "index.html").read_text(encoding="utf-8")
    assert "/api/donnees" in page
    assert "\u2013" not in page and "\u2014" not in page


def test_fuseaux_horaires_sans_base_systeme(tmp_path):
    """Windows n'a pas de base IANA : Europe/Paris doit venir du paquet tzdata."""
    import os
    import subprocess
    import sys
    env = dict(os.environ, PYTHONTZPATH=str(tmp_path))  # dossier vide : aucune base système
    r = subprocess.run([sys.executable, "-c", "import vcc.sources.meteo, vcc.decision, vcc.messages"],
                       env=env, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-300:]


class Compteur(Faux):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.vigicrues = 0

    def __call__(self, req):
        if req.url.host == "www.vigicrues.gouv.fr":
            self.vigicrues += 1
        return super().__call__(req)


def test_vigicrues_en_panne_n_est_essaye_qu_une_fois_par_collecte():
    f = Compteur(pannes=("www.vigicrues.gouv.fr",))
    with httpx.Client(transport=httpx.MockTransport(f)) as c:
        collecter(c, CFG, MAINTENANT)
    assert f.vigicrues <= 3  # un seul appel (3 essais), puis les autres appels Vigicrues sont sautés


def test_derniere_mesure_affichee_meme_ancienne():
    class Vieux(Faux):
        def __call__(self, req):
            r = super().__call__(req)
            if req.url.host == "hubeau.eaufrance.fr" and req.url.params["code_entite"] == "F657000201":
                d = r.json()
                for o in d["data"]:
                    o["date_obs"] = (datetime.fromisoformat(o["date_obs"].replace("Z", "+00:00")) - timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:00Z")
                return httpx.Response(206, json=d)
            return r
    with httpx.Client(transport=httpx.MockTransport(Vieux())) as c:
        aub = collecter(c, CFG, MAINTENANT)["stations"][2]
    assert aub["dernier"] is not None and aub["ancienne"] is True
