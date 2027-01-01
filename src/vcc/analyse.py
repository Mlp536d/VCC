"""Validation des mesures, tendance et avis de montée."""

from __future__ import annotations

from datetime import datetime, timedelta

from vcc.config import Config
from vcc.modeles import Mesure

QUINZE_MIN = timedelta(minutes=15)


def mesures_valides(mesures: list[Mesure], maintenant: datetime, cfg: Config) -> list[Mesure]:
    """Série triée, sans sauts de capteur ; vide si la mesure la plus récente est trop ancienne."""
    serie = sorted((m for m in mesures if m.date_utc <= maintenant), key=lambda m: m.date_utc)
    if not serie or maintenant - serie[-1].date_utc > timedelta(minutes=cfg.seuils.donnee_trop_ancienne_min):
        return []
    saut_max_m = cfg.seuils.saut_capteur_max_cm / 100
    gardees = [serie[0]]
    for m in serie[1:]:
        ref = gardees[-1]
        permis = saut_max_m * max(m.date_utc - ref.date_utc, QUINZE_MIN) / QUINZE_MIN
        if abs(m.hauteur_m - ref.hauteur_m) > permis:
            continue
        gardees.append(m)
    return gardees


def _sans_sauts(points: list[tuple[datetime, float]], saut_max_m: float | None) -> list[tuple[datetime, float]]:
    """Neutralise les marches brusques (capteur recalé) : un écart de plus de saut_max_m en 30 min ou moins est retiré."""
    if saut_max_m is None or not points:
        return points
    corriges, decalage = [points[0]], 0.0
    for (d0, h0), (d1, h1) in zip(points, points[1:]):
        if d1 - d0 <= 2 * QUINZE_MIN and abs(h1 - h0) > saut_max_m:
            decalage -= h1 - h0
        corriges.append((d1, h1 + decalage))
    return corriges


def tendance_cm_h(
    mesures: list[Mesure], fenetre_h: float, mesures_min: int, maintenant: datetime, saut_max_m: float | None = None
) -> float | None:
    """Pente par moindres carrés (cm/h) sur la fenêtre qui finit à la dernière mesure, ou None si trop peu de mesures."""
    serie = sorted((m.date_utc, m.hauteur_m) for m in mesures if m.date_utc <= maintenant)
    if not serie:
        return None
    fin = serie[-1][0]
    debut = fin - timedelta(hours=fenetre_h)
    serie = _sans_sauts([p for p in serie if p[0] >= debut], saut_max_m)
    points = [((d - debut).total_seconds() / 3600, h * 100) for d, h in serie]
    if len(points) < max(mesures_min, 2):
        return None
    n = len(points)
    mx = sum(x for x, _ in points) / n
    my = sum(y for _, y in points) / n
    den = sum((x - mx) ** 2 for x, _ in points)
    if den == 0:
        return None
    return sum((x - mx) * (y - my) for x, y in points) / den


def montee_active(mesures_amont: list[Mesure], etait_active: bool, maintenant: datetime, cfg: Config) -> bool:
    s = cfg.seuils
    valides = mesures_valides(mesures_amont, maintenant, cfg)
    saut = s.saut_capteur_max_cm / 100
    if etait_active:
        t = tendance_cm_h(valides, s.montee_fenetre_eteint_h, s.montee_mesures_min, maintenant, saut)
        # Sans mesure, on ne peut pas dire que la montée est finie : l'avis reste actif.
        return t is None or t >= s.montee_eteint_cm_h
    t = tendance_cm_h(valides, s.montee_fenetre_declenche_h, s.montee_mesures_min, maintenant, saut)
    return t is not None and t >= s.montee_declenche_cm_h
