from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from vcc.config import load_config
from vcc.decision import Decision, TypeMessage
from vcc.messages import Contexte, composer
from vcc.modeles import Mesure, Niveau, Prevision

CFG = load_config(Path("config/vcc.toml"))
T = datetime(2027, 1, 15, 13, 30, tzinfo=timezone.utc)  # 14h30 à Paris
PIED = "Info indicative, non officielle."


def serie(station, fin_m, pente_cm_h, fin=T, duree_min=60, pas=10):
    n = duree_min // pas
    return [Mesure(station, fin - timedelta(minutes=pas * (n - i)), fin_m - pente_cm_h / 100 * (pas * (n - i) / 60)) for i in range(n + 1)]


def ctx(pom=(2.85, 6), mei=(3.10, 4), prev=Prevision(3.20, datetime(2027, 1, 15, 17, 0, tzinfo=timezone.utc))):
    return Contexte(serie("F655000101", *pom), serie("F652000101", *mei), prev, T)


def test_message_orange_identique_a_la_spec():
    attendu = "\n".join([
        "🟠 VIGIE CRUE COULOMMIERS - ORANGE",
        "Vigicrues : vigilance ORANGE Grand Morin",
        "Pommeuse : 2,85 m ↗ +6 cm/h",
        "Meilleray (amont) : 3,10 m ↗ +4 cm/h",
        "Pic prévu à Pommeuse (Vigicrues) : 3,20 m vers 18h",
        "Risque de débordements importants. Suivez les consignes de la mairie.",
        "Relevé à 14h30 - infos : vigicrues.gouv.fr",
        PIED,
    ])
    assert composer(Decision(TypeMessage.CHANGEMENT, Niveau.ORANGE, False), ctx(), CFG) == attendu


def test_message_montee_identique_a_la_spec():
    attendu = "\n".join([
        "🔵 VIGIE CRUE COULOMMIERS - AVIS DE MONTÉE",
        "Le Grand Morin monte à Meilleray (amont)",
        "Meilleray : 1,42 m ↗ +7 cm/h",
        "Pommeuse : 0,35 m → stable",
        "Pas de vigilance officielle à ce stade.",
        "Relevé à 14h30 - infos : vigicrues.gouv.fr",
        PIED,
    ])
    c = ctx(pom=(0.35, 0), mei=(1.42, 7), prev=None)
    assert composer(Decision(TypeMessage.CHANGEMENT, Niveau.MONTEE, False), c, CFG) == attendu


def test_fin_alerte_identique_a_la_spec():
    attendu = "\n".join([
        "✅ VIGIE CRUE COULOMMIERS - FIN D'ALERTE",
        "Vigicrues : retour au vert depuis 6 h",
        "Pommeuse : 1,10 m ↘ en baisse",
        "Relevé à 14h30 - infos : vigicrues.gouv.fr",
        PIED,
    ])
    c = ctx(pom=(1.10, -3), prev=None)
    assert composer(Decision(TypeMessage.FIN_ALERTE, Niveau.VERT, False), c, CFG) == attendu


def test_rappel_titre_point_de_situation():
    texte = composer(Decision(TypeMessage.RAPPEL, Niveau.ROUGE, False), ctx(), CFG)
    assert texte.splitlines()[0] == "🔴 VIGIE CRUE COULOMMIERS - ROUGE (point de situation)"
    assert "Crue majeure : mettez-vous en sécurité, suivez les consignes officielles." in texte


def test_jaune_phrase_de_risque():
    texte = composer(Decision(TypeMessage.CHANGEMENT, Niveau.JAUNE, False), ctx(), CFG)
    assert texte.splitlines()[0] == "🟡 VIGIE CRUE COULOMMIERS - JAUNE"
    assert "Débordements localisés possibles." in texte


def test_sans_prevision_pas_de_ligne_pic():
    texte = composer(Decision(TypeMessage.CHANGEMENT, Niveau.ORANGE, False), ctx(prev=None), CFG)
    assert "Pic prévu" not in texte


def test_vigicrues_indisponible_signale():
    texte = composer(Decision(TypeMessage.RAPPEL, Niveau.ORANGE, True), ctx(), CFG)
    assert "Vigicrues momentanément indisponible (dernière couleur : ORANGE)" in texte


def test_station_sans_donnee():
    c = Contexte([], serie("F652000101", 3.10, 4), None, T)
    assert "Pommeuse : donnée indisponible" in composer(Decision(TypeMessage.CHANGEMENT, Niveau.JAUNE, False), c, CFG)


@pytest.mark.parametrize("type_,niveau", [(t, n) for t in TypeMessage for n in Niveau])
def test_au_plus_8_lignes_et_pied(type_, niveau):
    for indispo in (False, True):
        lignes = composer(Decision(type_, niveau, indispo), ctx(), CFG).splitlines()
        assert len(lignes) <= 8
        assert lignes[-1] == PIED


@pytest.mark.parametrize("type_,niveau", [(t, n) for t in TypeMessage for n in Niveau])
def test_aucun_tiret_long(type_, niveau):
    texte = composer(Decision(type_, niveau, True), ctx(), CFG)
    assert "\u2013" not in texte and "\u2014" not in texte


def test_heure_en_heure_de_paris():
    assert "Relevé à 14h30" in composer(Decision(TypeMessage.CHANGEMENT, Niveau.JAUNE, False), ctx(), CFG)


def test_pic_demain_precise_le_jour():
    c = ctx(prev=Prevision(3.20, datetime(2027, 1, 16, 17, 0, tzinfo=timezone.utc)))
    assert "Pic prévu à Pommeuse (Vigicrues) : 3,20 m demain vers 18h" in composer(Decision(TypeMessage.CHANGEMENT, Niveau.ORANGE, False), c, CFG)


def test_pic_en_fin_de_prevision():
    c = ctx(prev=Prevision(3.20, datetime(2027, 1, 15, 17, 0, tzinfo=timezone.utc), fin_horizon=True))
    assert "Pommeuse (Vigicrues) : au moins 3,20 m vers 18h (fin de prévision)" in composer(Decision(TypeMessage.CHANGEMENT, Niveau.ORANGE, False), c, CFG)


def test_message_vigicrues_indisponible():
    lignes = composer(Decision(TypeMessage.VIGICRUES_INDISPONIBLE, Niveau.VERT, True), ctx(), CFG).splitlines()
    assert lignes[0] == "⚠️ VIGIE CRUE COULOMMIERS - VIGICRUES INDISPONIBLE"
    assert lignes[-1] == PIED
