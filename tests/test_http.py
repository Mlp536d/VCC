import httpx
import pytest

from vcc.http import SourceIndisponible, get_json, nouveau_client
from vcc.modeles import Couleur, Niveau


def _client(reponses):
    appels = []

    def handler(request):
        appels.append(request)
        return reponses[len(appels) - 1]

    return httpx.Client(transport=httpx.MockTransport(handler)), appels


def test_reussit_au_troisieme_essai():
    client, appels = _client([httpx.Response(503), httpx.Response(503), httpx.Response(200, json={"ok": 1})])
    attentes = []
    assert get_json(client, "https://exemple.fr/api", sleep=attentes.append) == {"ok": 1}
    assert len(appels) == 3
    assert attentes == [2, 4]


def test_echoue_apres_trois_essais():
    client, appels = _client([httpx.Response(503)] * 3)
    with pytest.raises(SourceIndisponible):
        get_json(client, "https://exemple.fr/api", sleep=lambda s: None)
    assert len(appels) == 3


def test_refuse_http_non_chiffre():
    client, appels = _client([httpx.Response(200, json={})])
    with pytest.raises(ValueError):
        get_json(client, "http://exemple.fr/api", sleep=lambda s: None)
    assert appels == []


def test_timeout_configure():
    with nouveau_client() as client:
        assert client.timeout.read == 10
        assert client.timeout.connect == 10


def test_niveaux_ordonnes():
    assert Niveau.MONTEE > Niveau.VERT
    assert Niveau.ROUGE > Niveau.ORANGE > Niveau.JAUNE > Niveau.MONTEE
    assert Couleur.ROUGE > Couleur.VERT


def test_accepte_206_reponse_paginee_hubeau():
    client, appels = _client([httpx.Response(206, json={"data": []})])
    assert get_json(client, "https://exemple.fr/api", sleep=lambda s: None) == {"data": []}
    assert len(appels) == 1


def test_suit_une_redirection_https():
    def h(req):
        if req.url.host == "www.exemple.fr":
            return httpx.Response(301, headers={"Location": "https://exemple.fr/services/x/index.php"})
        return httpx.Response(200, json={"ok": True})
    c = httpx.Client(transport=httpx.MockTransport(h))
    assert get_json(c, "https://www.exemple.fr/services/x/", sleep=lambda s: None) == {"ok": True}


def test_refuse_une_redirection_vers_http():
    def h(req):
        if req.url.scheme == "https":
            return httpx.Response(302, headers={"Location": "http://exemple.fr/x"})
        return httpx.Response(200, json={"piege": True})
    c = httpx.Client(transport=httpx.MockTransport(h))
    with pytest.raises(SourceIndisponible):
        get_json(c, "https://exemple.fr/x", sleep=lambda s: None)


def test_echec_journalise_l_hote_et_la_cause(caplog):
    import logging
    c = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(403)))
    with caplog.at_level(logging.WARNING), pytest.raises(SourceIndisponible):
        get_json(c, "https://exemple.fr/api?cle=secret", sleep=lambda s: None)
    assert "exemple.fr" in caplog.text and "403" in caplog.text and "secret" not in caplog.text
