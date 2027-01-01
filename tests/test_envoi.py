import logging
from pathlib import Path

import httpx

from vcc.envoi import envoyer_whatsapp, ping

TEL = "+33612345678"
CLE = "987654"


def client(handler):
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_envoi_parametres():
    vus = []

    def h(req):
        vus.append(req)
        return httpx.Response(200, text="Message queued. You will receive it in a few seconds.")

    assert envoyer_whatsapp(client(h), TEL, CLE, "Bonjour Coulommiers") is True
    u = vus[0].url
    assert (u.scheme, u.host, u.path) == ("https", "api.callmebot.com", "/whatsapp.php")
    assert u.params["phone"] == TEL and u.params["apikey"] == CLE and u.params["text"] == "Bonjour Coulommiers"


def test_envoi_echec_renvoie_false():
    assert envoyer_whatsapp(client(lambda r: httpx.Response(500)), TEL, CLE, "x") is False


def test_envoi_200_avec_erreur_de_cle():
    assert envoyer_whatsapp(client(lambda r: httpx.Response(200, text="APIKey is invalid")), TEL, CLE, "x") is False


def test_envoi_pas_de_relance_sur_500():
    vus = []

    def h(req):
        vus.append(req)
        return httpx.Response(500)

    envoyer_whatsapp(client(h), TEL, CLE, "x")
    assert len(vus) == 1


def test_envoi_relance_sur_erreur_de_connexion():
    vus = []

    def h(req):
        vus.append(req)
        if len(vus) < 3:
            raise httpx.ConnectError("refus", request=req)
        return httpx.Response(200, text="Message queued")

    assert envoyer_whatsapp(client(h), TEL, CLE, "x", sleep=lambda s: None) is True
    assert len(vus) == 3


def test_ping_fail():
    vus = []
    ping(client(lambda r: vus.append(r) or httpx.Response(200)), "https://hc-ping.com/abc", echec=True)
    assert str(vus[0].url) == "https://hc-ping.com/abc/fail"


def test_ping_sans_url_ne_fait_rien():
    vus = []
    ping(client(lambda r: vus.append(r) or httpx.Response(200)), None, echec=False)
    assert vus == []


def test_ping_ne_leve_jamais():
    def h(req):
        raise httpx.ConnectError("x", request=req)
    ping(client(h), "https://hc-ping.com/abc", echec=False)


def test_aucun_secret_dans_les_logs(caplog):
    with caplog.at_level(logging.DEBUG):
        envoyer_whatsapp(client(lambda r: httpx.Response(200, text="Message queued")), TEL, CLE, "x")
        envoyer_whatsapp(client(lambda r: httpx.Response(500)), TEL, CLE, "x")
    journal = caplog.text
    assert TEL not in journal and "%2B33" not in journal and "33612345678" not in journal and CLE not in journal
