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
