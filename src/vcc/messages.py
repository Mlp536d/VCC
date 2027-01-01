"""Composition des messages WhatsApp (modèles fixes de la conception, aucun texte externe)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from zoneinfo import ZoneInfo

from vcc.analyse import tendance_cm_h
from vcc.config import Config
from vcc.decision import Decision, TypeMessage
from vcc.modeles import Mesure, Niveau, Prevision

TITRE = "VIGIE CRUE COULOMMIERS"
SAUT_MAX_M = 0.5  # même valeur que seuils.saut_capteur_max_cm (tendance affichée seulement)
PIED = "Info indicative, non officielle."
LIEN = "infos : vigicrues.gouv.fr"
EMOJI = {Niveau.MONTEE: "🔵", Niveau.JAUNE: "🟡", Niveau.ORANGE: "🟠", Niveau.ROUGE: "🔴"}
RISQUE = {
    Niveau.JAUNE: "Débordements localisés possibles.",
    Niveau.ORANGE: "Risque de débordements importants. Suivez les consignes de la mairie.",
    Niveau.ROUGE: "Crue majeure : mettez-vous en sécurité, suivez les consignes officielles.",
}


@dataclass(frozen=True)
class Contexte:
    pommeuse: list[Mesure]
    meilleray: list[Mesure]
    prevision: Prevision | None
    maintenant: datetime


def _m(h: float) -> str:
    return f"{h:.2f}".replace(".", ",")


def _heure(d: datetime, cfg: Config) -> str:
    return d.astimezone(ZoneInfo(cfg.envoi.fuseau)).strftime("%Hh%M")


def _tendance(mesures: list[Mesure], ctx: Contexte) -> float | None:
    return tendance_cm_h(mesures, 1, 4, ctx.maintenant, SAUT_MAX_M)


def _station(nom: str, mesures: list[Mesure], ctx: Contexte, mots: bool = False) -> str:
    if not mesures:
        return f"{nom} : donnée indisponible"
    texte = f"{nom} : {_m(mesures[-1].hauteur_m)} m"
    t = _tendance(mesures, ctx)
    if t is None:
        return texte
    if t > 1:
        return texte + (" ↗ en hausse" if mots else f" ↗ +{round(t)} cm/h")
    if t < -1:
        return texte + (" ↘ en baisse" if mots else f" ↘ {round(t)} cm/h")
    return texte + " → stable"


def _quand(d: datetime, ctx: Contexte, cfg: Config) -> str:
    z = ZoneInfo(cfg.envoi.fuseau)
    jours = (d.astimezone(z).date() - ctx.maintenant.astimezone(z).date()).days
    heure = _heure(d, cfg).split("h")[0] + "h"
    if jours == 0:
        return f"vers {heure}"
    if jours == 1:
        return f"demain vers {heure}"
    return f"le {d.astimezone(z):%d/%m} vers {heure}"


def _releve(ctx: Contexte, cfg: Config) -> str:
    dates = [s[-1].date_utc for s in (ctx.pommeuse, ctx.meilleray) if s]
    return f"Relevé à {_heure(max(dates) if dates else ctx.maintenant, cfg)} - {LIEN}"


def composer(decision: Decision, ctx: Contexte, cfg: Config) -> str:
    n = decision.niveau
    indispo = decision.vigicrues_indisponible
    t = decision.type

    if t is TypeMessage.VIGICRUES_INDISPONIBLE:
        lignes = [
            f"⚠️ {TITRE} - VIGICRUES INDISPONIBLE",
            "La vigilance officielle n'est plus lue depuis plus d'1 h.",
            _station("Pommeuse", ctx.pommeuse, ctx),
            "Consultez vigicrues.gouv.fr",
        ]
    elif t is TypeMessage.DONNEES_INDISPONIBLES:
        lignes = [f"⚠️ {TITRE} - DONNÉES INDISPONIBLES", "Plus de mesures depuis plus d'1 h.", "Consultez vigicrues.gouv.fr"]
    elif t is TypeMessage.FIN_ALERTE:
        lignes = [
            f"✅ {TITRE} - FIN D'ALERTE",
            f"Vigicrues : retour au vert depuis {cfg.seuils.fin_alerte_vert_depuis_h:g} h",
            _station("Pommeuse", ctx.pommeuse, ctx, mots=True),
            _releve(ctx, cfg),
        ]
    elif t is TypeMessage.FIN_MONTEE or n is Niveau.VERT:
        lignes = [f"🟢 {TITRE} - MONTÉE TERMINÉE", _station("Meilleray", ctx.meilleray, ctx), _releve(ctx, cfg)]
    elif n is Niveau.MONTEE:
        lignes = [
            f"{EMOJI[n]} {TITRE} - AVIS DE MONTÉE" + (" (point de situation)" if t is TypeMessage.RAPPEL else ""),
            "Le Grand Morin monte à Meilleray (amont)",
            _station("Meilleray", ctx.meilleray, ctx),
            _station("Pommeuse", ctx.pommeuse, ctx),
            "Vigicrues momentanément indisponible." if indispo else "Pas de vigilance officielle à ce stade.",
            _releve(ctx, cfg),
        ]
    else:
        vigilance = (
            f"Vigicrues momentanément indisponible (dernière couleur : {n.name})"
            if indispo
            else f"Vigicrues : vigilance {n.name} Grand Morin"
        )
        lignes = [
            f"{EMOJI[n]} {TITRE} - {n.name}" + (" (point de situation)" if t is TypeMessage.RAPPEL else ""),
            vigilance,
            _station("Pommeuse", ctx.pommeuse, ctx),
            _station("Meilleray (amont)", ctx.meilleray, ctx),
        ]
        if ctx.prevision is not None:
            p = ctx.prevision
            if p.fin_horizon:
                lignes.append(f"Prévision à Pommeuse (Vigicrues) : au moins {_m(p.hauteur_m)} m {_quand(p.date_utc, ctx, cfg)} (fin de prévision)")
            else:
                lignes.append(f"Pic prévu à Pommeuse (Vigicrues) : {_m(p.hauteur_m)} m {_quand(p.date_utc, ctx, cfg)}")
        lignes += [RISQUE[n], _releve(ctx, cfg)]
    return "\n".join(lignes + [PIED])
