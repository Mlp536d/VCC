from pathlib import Path

import pytest

from vcc.config import load_config


def test_charge_config_reelle():
    cfg = load_config(Path("config/vcc.toml"))
    assert cfg.stations.amont == "F652000101"
    assert cfg.stations.reference == "F655000101"
    assert cfg.seuils.montee_declenche_cm_h == 5
    assert cfg.envoi.silence_nuit == "23:00-07:00"


def test_valeur_manquante_refusee(tmp_path):
    f = tmp_path / "vcc.toml"
    f.write_text('[stations]\nreference = "A"\nsecours = "B"\namont = "C"\n', encoding="utf-8")
    with pytest.raises(ValueError):
        load_config(f)
