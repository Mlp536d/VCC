import logging
from datetime import datetime, timezone

from vcc.etat import Etat, charger, sauver
from vcc.modeles import Couleur, Niveau


def test_aller_retour(tmp_path):
    f = tmp_path / "etat" / "etat.json"
    e = Etat(
        niveau_annonce=Niveau.ORANGE,
        derniere_couleur=Couleur.ORANGE,
        montee_active=True,
        dernier_envoi_utc=datetime(2027, 1, 1, 10, 0, tzinfo=timezone.utc),
        vert_depuis_utc=None,
        derniere_vigicrues_ok_utc=datetime(2027, 1, 1, 10, 0, tzinfo=timezone.utc),
        derniere_donnee_ok_utc=datetime(2027, 1, 1, 9, 45, tzinfo=timezone.utc),
        indispo_signalee=False,
    )
    sauver(e, f)
    assert charger(f) == e


def test_fichier_absent_donne_etat_initial(tmp_path):
    e = charger(tmp_path / "absent.json")
    assert e == Etat()
    assert e.niveau_annonce == Niveau.VERT


def test_fichier_corrompu_donne_etat_initial_et_avertit(tmp_path, caplog):
    f = tmp_path / "etat.json"
    f.write_text("{pas du json", encoding="utf-8")
    with caplog.at_level(logging.WARNING):
        assert charger(f) == Etat()
    assert any(r.levelno == logging.WARNING for r in caplog.records)
