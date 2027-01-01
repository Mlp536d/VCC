"""Types de données partagés par VCC."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import IntEnum


class Couleur(IntEnum):
    """Couleur de vigilance Vigicrues."""

    VERT = 1
    JAUNE = 2
    ORANGE = 3
    ROUGE = 4


class Niveau(IntEnum):
    """Niveau VCC annoncé au groupe."""

    VERT = 0
    MONTEE = 1
    JAUNE = 2
    ORANGE = 3
    ROUGE = 4


@dataclass(frozen=True)
class Mesure:
    station: str
    date_utc: datetime
    hauteur_m: float


@dataclass(frozen=True)
class Prevision:
    hauteur_m: float
    date_utc: datetime
    fin_horizon: bool = False  # le maximum tombe sur le dernier point : la crue monte encore
