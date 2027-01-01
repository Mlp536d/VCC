"""Moteur de décision : quel message envoyer, et quel état sauver si l'envoi réussit."""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime, time, timedelta
from enum import Enum
from zoneinfo import ZoneInfo

from vcc.config import Config
from vcc.etat import Etat
from vcc.modeles import Couleur, Niveau

UNE_HEURE = timedelta(hours=1)


class TypeMessage(Enum):
    CHANGEMENT = "changement"
    RAPPEL = "rappel"
    FIN_MONTEE = "fin_montee"
    FIN_ALERTE = "fin_alerte"
    DONNEES_INDISPONIBLES = "donnees_indisponibles"
    VIGICRUES_INDISPONIBLE = "vigicrues_indisponible"


@dataclass(frozen=True)
class Decision:
    type: TypeMessage | None
    niveau: Niveau
    vigicrues_indisponible: bool


def niveau_courant(couleur: Couleur | None, montee: bool) -> Niveau:
    if couleur is not None and couleur >= Couleur.JAUNE:
        return Niveau(int(couleur))
    return Niveau.MONTEE if montee else Niveau.VERT


def _est_la_nuit(maintenant: datetime, cfg: Config) -> bool:
    debut, fin = (time.fromisoformat(h) for h in cfg.envoi.silence_nuit.split("-"))
    h = maintenant.astimezone(ZoneInfo(cfg.envoi.fuseau)).time()
    return h >= debut or h < fin if debut > fin else debut <= h < fin


def decider(
    etat: Etat,
    couleur: Couleur | None,
    montee: bool,
    donnees_ok: bool,
    maintenant: datetime,
    cfg: Config,
) -> tuple[Decision, Etat]:
    # 1. Observations : toujours enregistrées, même sans message.
    obs = replace(etat, montee_active=montee)
    if couleur is not None:
        obs = replace(obs, derniere_couleur=couleur, derniere_vigicrues_ok_utc=maintenant,
                      vigicrues_ko_depuis_utc=None, vigicrues_indispo_signalee=False)
    elif obs.vigicrues_ko_depuis_utc is None:
        obs = replace(obs, vigicrues_ko_depuis_utc=maintenant)
    if donnees_ok:
        obs = replace(obs, derniere_donnee_ok_utc=maintenant, indispo_signalee=False)
    couleur_eff = couleur if couleur is not None else etat.derniere_couleur
    vig_ok, vig_ko = obs.derniere_vigicrues_ok_utc, obs.vigicrues_ko_depuis_utc
    vig_indispo = couleur is None and (
        (vig_ok is not None and maintenant - vig_ok > UNE_HEURE)
        or (vig_ko is not None and maintenant - vig_ko > UNE_HEURE)
    )
    courant = niveau_courant(couleur_eff, montee)
    annonce = etat.niveau_annonce

    def sans_message(e: Etat | None = None) -> tuple[Decision, Etat]:
        return Decision(None, courant, vig_indispo), e if e is not None else obs

    def message(type_: TypeMessage, nouveau: Etat) -> tuple[Decision, Etat]:
        dernier = etat.dernier_envoi_utc
        trop_tot = dernier is not None and maintenant - dernier < timedelta(minutes=cfg.envoi.ecart_min_messages_min)
        vers_rouge = type_ is TypeMessage.CHANGEMENT and courant is Niveau.ROUGE
        if trop_tot and not vers_rouge:
            return sans_message()
        return Decision(type_, courant, vig_indispo), replace(nouveau, dernier_envoi_utc=maintenant)

    # 2. Plus aucune donnée depuis plus d'1 h : signalé une seule fois.
    derniere = etat.derniere_donnee_ok_utc
    if not donnees_ok and not etat.indispo_signalee and (derniere is None or maintenant - derniere > UNE_HEURE):
        return message(TypeMessage.DONNEES_INDISPONIBLES, replace(obs, indispo_signalee=True))

    # 3. Hausse du niveau.
    if courant > annonce:
        return message(TypeMessage.CHANGEMENT, replace(obs, niveau_annonce=courant, vert_depuis_utc=None))

    # 4. Baisse de couleur officielle (jaune ou plus des deux côtés).
    if annonce >= Niveau.JAUNE and Niveau.JAUNE <= courant < annonce:
        return message(TypeMessage.CHANGEMENT, replace(obs, niveau_annonce=courant, vert_depuis_utc=None))

    # 5. Retour au vert après une alerte : fin d'alerte au bout de 6 h.
    if annonce >= Niveau.JAUNE and courant <= Niveau.MONTEE:
        if obs.vert_depuis_utc is None:
            return sans_message(replace(obs, vert_depuis_utc=maintenant))
        if maintenant - obs.vert_depuis_utc >= timedelta(hours=cfg.seuils.fin_alerte_vert_depuis_h):
            return message(TypeMessage.FIN_ALERTE, replace(obs, niveau_annonce=Niveau.VERT, vert_depuis_utc=None))
        return sans_message()
    if courant >= Niveau.JAUNE and obs.vert_depuis_utc is not None:
        obs = replace(obs, vert_depuis_utc=None)

    # 6. Fin de l'avis de montée.
    if annonce is Niveau.MONTEE and courant is Niveau.VERT:
        return message(TypeMessage.FIN_MONTEE, replace(obs, niveau_annonce=Niveau.VERT))

    # 7. Rappel toutes les 3 h, pas la nuit sauf au rouge.
    if courant >= Niveau.JAUNE and courant == annonce:
        dernier = etat.dernier_envoi_utc
        du = dernier is None or maintenant - dernier >= timedelta(hours=cfg.envoi.intervalle_rappel_h)
        if du and (courant is Niveau.ROUGE or not _est_la_nuit(maintenant, cfg)):
            return message(TypeMessage.RAPPEL, obs)

    # 8. Vigicrues illisible depuis plus d'1 h : prévenir une fois (sinon une alerte pourrait être manquée).
    if vig_indispo and not etat.vigicrues_indispo_signalee:
        return message(TypeMessage.VIGICRUES_INDISPONIBLE, replace(obs, vigicrues_indispo_signalee=True))

    # 9. Rien à dire.
    return sans_message()
