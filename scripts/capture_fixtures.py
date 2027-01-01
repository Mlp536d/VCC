"""Capture brute des réponses Hub'Eau et Vigicrues (lancé par .github/workflows/capture.yml).

Usage : python scripts/capture_fixtures.py tests/fixtures/raw
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import httpx

URLS = {
    "hubeau_meilleray.json": "https://hubeau.eaufrance.fr/api/v2/hydrometrie/observations_tr?code_entite=F652000101&grandeur_hydro=H&size=300&sort=desc",
    "hubeau_pommeuse.json": "https://hubeau.eaufrance.fr/api/v2/hydrometrie/observations_tr?code_entite=F655000101&grandeur_hydro=H&size=300&sort=desc",
    "vigicrues_infovigicru.json": "https://www.vigicrues.gouv.fr/services/1/InfoVigiCru.jsonld/",
    "vigicrues_troncons_territoire7.json": "https://www.vigicrues.gouv.fr/services/v1.1/TronEntVigiCru.json/?CdEntVigiCru=7&TypEntVigiCru=7",
    "vigicrues_station_pommeuse.json": "https://www.vigicrues.gouv.fr/services/station.json/?CdStationHydro=F655000101",
    "vigicrues_previsions_pommeuse.json": "https://www.vigicrues.gouv.fr/services/previsions.json/?CdStationHydro=F655000101&GrdSerie=H",
    "vigicrues_observations_meilleray.json": "https://www.vigicrues.gouv.fr/services/observations.json/?CdStationHydro=F652000101&GrdSerie=H",
}


def main(dossier: str) -> int:
    sortie = Path(dossier)
    sortie.mkdir(parents=True, exist_ok=True)
    index = {"capture_utc": datetime.now(timezone.utc).isoformat(), "fichiers": {}}
    with httpx.Client(timeout=20, headers={"User-Agent": "VCC (github.com/Mlp536d/VCC)"}) as client:
        for nom, url in URLS.items():
            try:
                r = client.get(url, follow_redirects=True)
                (sortie / nom).write_bytes(r.content)
                index["fichiers"][nom] = {"url": url, "statut": r.status_code, "octets": len(r.content)}
            except httpx.HTTPError as e:
                index["fichiers"][nom] = {"url": url, "erreur": type(e).__name__}
    (sortie / "index.json").write_text(json.dumps(index, indent=2, ensure_ascii=False), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "tests/fixtures/raw"))
