from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from vcc.config import load_config
from vcc.decision import TypeMessage, decider, niveau_courant
from vcc.etat import Etat
from vcc.modeles import Couleur, Niveau

CFG = load_config(Path("config/vcc.toml"))
T0 = datetime(2027, 1, 15, 13, 0, tzinfo=timezone.utc)  # 14h00 à Paris


def annonce(niveau, envoi=T0 - timedelta(hours=1), **kw):
    return Etat(niveau_annonce=niveau, dernier_envoi_utc=envoi, derniere_donnee_ok_utc=T0,
                derniere_vigicrues_ok_utc=T0, **kw)


def test_niveau_courant():
    assert niveau_courant(None, False) == Niveau.VERT
    assert niveau_courant(Couleur.VERT, True) == Niveau.MONTEE
    assert niveau_courant(Couleur.JAUNE, True) == Niveau.JAUNE
    assert niveau_courant(Couleur.ROUGE, False) == Niveau.ROUGE


def test_premier_lancement_vert_silence():
    d, e = decider(Etat(), Couleur.VERT, False, True, T0, CFG)
    assert d.type is None
    assert e.niveau_annonce == Niveau.VERT


def test_vert_vers_montee():
    d, e = decider(annonce(Niveau.VERT), Couleur.VERT, True, True, T0, CFG)
    assert d.type == TypeMessage.CHANGEMENT and d.niveau == Niveau.MONTEE
    assert e.niveau_annonce == Niveau.MONTEE and e.dernier_envoi_utc == T0


def test_montee_vers_jaune():
    d, e = decider(annonce(Niveau.MONTEE), Couleur.JAUNE, True, True, T0, CFG)
    assert d.type == TypeMessage.CHANGEMENT and e.niveau_annonce == Niveau.JAUNE


def test_orange_vers_jaune_message_immediat():
    d, e = decider(annonce(Niveau.ORANGE), Couleur.JAUNE, False, True, T0, CFG)
    assert d.type == TypeMessage.CHANGEMENT and d.niveau == Niveau.JAUNE


def test_fin_alerte_apres_6h_exactement():
    e = annonce(Niveau.JAUNE, envoi=T0 - timedelta(hours=7))
    d, e = decider(e, Couleur.VERT, False, True, T0, CFG)
    assert d.type is None and e.vert_depuis_utc == T0
    d, _ = decider(e, Couleur.VERT, False, True, T0 + timedelta(hours=5, minutes=59), CFG)
    assert d.type is None
    d, e2 = decider(e, Couleur.VERT, False, True, T0 + timedelta(hours=6), CFG)
    assert d.type == TypeMessage.FIN_ALERTE
    assert e2.niveau_annonce == Niveau.VERT and e2.vert_depuis_utc is None


def test_remontee_pendant_attente_annule():
    e = annonce(Niveau.JAUNE, envoi=T0 - timedelta(hours=1), vert_depuis_utc=T0 - timedelta(hours=2))
    d, e2 = decider(e, Couleur.JAUNE, False, True, T0, CFG)
    assert d.type is None and e2.vert_depuis_utc is None


def test_fin_montee():
    d, e = decider(annonce(Niveau.MONTEE), Couleur.VERT, False, True, T0, CFG)
    assert d.type == TypeMessage.FIN_MONTEE and e.niveau_annonce == Niveau.VERT


def test_rappel_3h():
    e = annonce(Niveau.ORANGE, envoi=T0)
    d, _ = decider(e, Couleur.ORANGE, False, True, T0 + timedelta(hours=2, minutes=59), CFG)
    assert d.type is None
    d, e2 = decider(e, Couleur.ORANGE, False, True, T0 + timedelta(hours=3), CFG)
    assert d.type == TypeMessage.RAPPEL and e2.dernier_envoi_utc == T0 + timedelta(hours=3)


def test_pas_de_rappel_la_nuit_sauf_rouge():
    nuit = datetime(2027, 1, 15, 1, 0, tzinfo=timezone.utc)  # 02h00 à Paris
    e = annonce(Niveau.ORANGE, envoi=nuit - timedelta(hours=4))
    d, _ = decider(e, Couleur.ORANGE, False, True, nuit, CFG)
    assert d.type is None
    e = annonce(Niveau.ROUGE, envoi=nuit - timedelta(hours=4))
    d, _ = decider(e, Couleur.ROUGE, False, True, nuit, CFG)
    assert d.type == TypeMessage.RAPPEL


def test_ecart_15_min_sauf_rouge():
    e = annonce(Niveau.VERT, envoi=T0 - timedelta(minutes=10))
    d, e2 = decider(e, Couleur.JAUNE, False, True, T0, CFG)
    assert d.type is None and e2.niveau_annonce == Niveau.VERT and e2.dernier_envoi_utc == e.dernier_envoi_utc
    d, e2 = decider(e, Couleur.ROUGE, False, True, T0, CFG)
    assert d.type == TypeMessage.CHANGEMENT and e2.niveau_annonce == Niveau.ROUGE


def test_vigicrues_absente_garde_la_couleur():
    e = annonce(Niveau.JAUNE, derniere_couleur=Couleur.JAUNE)
    e = replace(e, derniere_vigicrues_ok_utc=T0 - timedelta(hours=2))
    d, e2 = decider(e, None, False, True, T0, CFG)
    assert d.type == TypeMessage.VIGICRUES_INDISPONIBLE and d.vigicrues_indisponible
    assert d.niveau == Niveau.JAUNE
    assert e2.niveau_annonce == Niveau.JAUNE and e2.vert_depuis_utc is None


def test_donnees_indisponibles_une_seule_fois():
    e = annonce(Niveau.VERT, envoi=T0 - timedelta(hours=5))
    e = replace(e, derniere_donnee_ok_utc=T0 - timedelta(hours=1, minutes=1))
    d, e2 = decider(e, None, False, False, T0, CFG)
    assert d.type == TypeMessage.DONNEES_INDISPONIBLES and e2.indispo_signalee
    d, _ = decider(e2, None, False, False, T0 + timedelta(minutes=30), CFG)
    assert d.type is None
    _, e3 = decider(e2, Couleur.VERT, False, True, T0 + timedelta(hours=1), CFG)
    assert e3.indispo_signalee is False


def test_vigicrues_perdue_au_vert_signalee_une_fois():
    e = annonce(Niveau.VERT, envoi=T0 - timedelta(hours=5), derniere_couleur=Couleur.VERT)
    e = replace(e, derniere_vigicrues_ok_utc=T0 - timedelta(hours=1, minutes=1))
    d, e2 = decider(e, None, False, True, T0, CFG)
    assert d.type == TypeMessage.VIGICRUES_INDISPONIBLE and e2.vigicrues_indispo_signalee
    d, _ = decider(e2, None, False, True, T0 + timedelta(hours=3), CFG)
    assert d.type is None and d.vigicrues_indisponible
    _, e3 = decider(e2, Couleur.VERT, False, True, T0 + timedelta(hours=4), CFG)
    assert e3.vigicrues_indispo_signalee is False
