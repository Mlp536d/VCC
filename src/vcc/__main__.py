"""Point d'entrée : python -m vcc [--dry-run] [--test-envoi] [--config ...] [--etat ...]."""

from __future__ import annotations

import argparse
import logging
import os
import sys
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path

import httpx

from vcc.analyse import mesures_valides, montee_active
from vcc.config import load_config
from vcc.decision import decider
from vcc.envoi import envoyer_whatsapp, ping
from vcc.etat import charger, sauver
from vcc.http import nouveau_client
from vcc.messages import PIED, Contexte, composer
from vcc.modeles import Couleur
from vcc.sources.hubeau import lire_hauteurs
from vcc.sources.vigicrues import lire_prevision, lire_vigilance

log = logging.getLogger("vcc")
ECHECS_MAX = 3


def _essayer(fonction, defaut, nom: str):
    try:
        return fonction()
    except Exception as e:  # une source en panne ne bloque pas les autres
        log.warning("source %s indisponible (%s)", nom, type(e).__name__)
        return defaut


def main(argv: list[str] | None = None, client: httpx.Client | None = None, maintenant: datetime | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s : %(message)s")
    p = argparse.ArgumentParser(prog="vcc")
    p.add_argument("--config", default="config/vcc.toml")
    p.add_argument("--etat", default="etat/etat.json")
    p.add_argument("--dry-run", action="store_true", help="affiche le message, n'envoie rien, ne sauve pas l'état")
    p.add_argument("--test-envoi", action="store_true", help="envoie un message de test puis s'arrête")
    args = p.parse_args(argv)

    cfg = load_config(Path(args.config))
    maintenant = maintenant or datetime.now(timezone.utc)
    telephone = os.environ.get("VCC_CALLMEBOT_PHONE", "")
    cle = os.environ.get("VCC_CALLMEBOT_APIKEY", "")
    hc = os.environ.get("VCC_HEALTHCHECK_URL") or None
    client = client or nouveau_client()

    with client:
        if args.test_envoi:
            if not (telephone and cle):
                log.error("secrets CallMeBot absents")
                return 1
            return 0 if envoyer_whatsapp(client, telephone, cle, f"VCC - test\n{PIED}") else 1

        etat = charger(Path(args.etat))
        st = cfg.stations
        meilleray = mesures_valides(_essayer(lambda: lire_hauteurs(client, st.amont, maintenant), [], "Meilleray"), maintenant, cfg)
        pommeuse = mesures_valides(_essayer(lambda: lire_hauteurs(client, st.reference, maintenant), [], "Pommeuse"), maintenant, cfg)
        if not pommeuse:
            pommeuse = mesures_valides(_essayer(lambda: lire_hauteurs(client, st.secours, maintenant), [], "Pommeuse secours"), maintenant, cfg)
        couleur = _essayer(lambda: lire_vigilance(client, cfg), None, "Vigicrues vigilance")
        couleur_eff = couleur if couleur is not None else etat.derniere_couleur
        prevision = None
        if couleur_eff is not None and couleur_eff >= Couleur.JAUNE:
            prevision = _essayer(lambda: lire_prevision(client, cfg, maintenant), None, "Vigicrues prévisions")

        montee = montee_active(meilleray, etat.montee_active, maintenant, cfg)
        donnees_ok = bool(meilleray or pommeuse or couleur is not None)
        decision, nouvel_etat = decider(etat, couleur, montee, donnees_ok, maintenant, cfg)
        log.info("niveau %s, message %s", decision.niveau.name, decision.type.name if decision.type else "aucun")

        alerte_sources = not donnees_ok or decision.vigicrues_indisponible
        if decision.type is None:
            if not args.dry_run:
                sauver(nouvel_etat, Path(args.etat))
                ping(client, hc, echec=alerte_sources)
            return 0

        texte = composer(decision, Contexte(pommeuse, meilleray, prevision, maintenant), cfg)
        if args.dry_run:
            print(texte)
            return 0
        if not (telephone and cle):
            log.error("secrets CallMeBot absents : message non envoyé")
            ping(client, hc, echec=True)
            return 1
        ok = envoyer_whatsapp(client, telephone, cle, texte)
        if ok:
            sauver(replace(nouvel_etat, echecs_envoi=0), Path(args.etat))
        elif etat.echecs_envoi + 1 >= ECHECS_MAX:
            # Plafond : au-delà, on considère le message parti pour éviter une rafale ; healthchecks signale l'échec.
            log.error("envoi WhatsApp en échec %s fois de suite : état avancé sans confirmation", ECHECS_MAX)
            sauver(replace(nouvel_etat, echecs_envoi=0), Path(args.etat))
        else:
            sauver(replace(etat, echecs_envoi=etat.echecs_envoi + 1), Path(args.etat))
        ping(client, hc, echec=not ok or alerte_sources)
        return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
