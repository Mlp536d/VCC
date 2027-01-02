#!/usr/bin/env bash
# Mise à jour automatique du tableau de bord VCC sur le VPS (lancé par vcc-maj.timer).
# Le VPS tire les mises à jour : rien n'est poussé depuis GitHub, aucun secret n'est nécessaire.
# Une version n'est déployée que si elle est sur main ET que la CI GitHub (job « tests ») est verte.
# Si la nouvelle version ne répond pas, retour automatique à la précédente.
set -euo pipefail

CODE="${VCC_CODE:-/opt/vcc-tableau/VCC}"
VENV="${VCC_VENV:-/opt/vcc-tableau/venv}"
SERVICE="${VCC_SERVICE:-vcc-tableau.service}"
BRANCHE="main"
DEPOT_API="https://api.github.com/repos/Mlp536d/VCC"
SANTE_URL="${VCC_SANTE_URL:-http://127.0.0.1:8000/api/donnees}"
SANTE_ESSAIS="${VCC_SANTE_ESSAIS:-20}"
SANTE_PAUSE="${VCC_SANTE_PAUSE:-3}"
PIP="${VCC_PIP:-$VENV/bin/pip}"
ETAT="${VCC_ETAT:-/var/lib/vcc-maj}"   # mémorise la dernière version refusée
# Commandes git exécutées en tant que l'utilisateur du tableau de bord (vide dans les tests)
EN_TAB="${VCC_EN_TAB-runuser -u vcctab --}"

log() { echo "vcc-maj : $*"; }
g() { $EN_TAB git -C "$CODE" "$@"; }

sante_ok() {
  local code
  for _ in $(seq 1 "$SANTE_ESSAIS"); do
    code="$(curl -s -o /dev/null -w '%{http_code}' --max-time 5 "$SANTE_URL" || true)"
    [[ "$code" == "200" ]] && return 0
    sleep "$SANTE_PAUSE"
  done
  return 1
}

g fetch --quiet origin "$BRANCHE"
AVANT="$(g rev-parse HEAD)"
APRES="$(g rev-parse "origin/$BRANCHE")"
if [[ "$AVANT" == "$APRES" ]]; then
  exit 0
fi
if [[ "$(cat "$ETAT/refusee" 2>/dev/null || true)" == "$APRES" ]]; then
  exit 0   # cette version a déjà échoué au contrôle de santé : on attend la suivante
fi

# CI verte obligatoire pour ce commit précis
CI="$(curl -fsS --max-time 15 -H 'Accept: application/vnd.github+json' -H 'User-Agent: vcc-maj' \
      "$DEPOT_API/commits/$APRES/check-runs?check_name=tests" 2>/dev/null \
      | python3 -c 'import json,sys
try:
    runs = json.load(sys.stdin).get("check_runs", [])
except ValueError:
    runs = []
print("ok" if runs and all(r.get("status") == "completed" and r.get("conclusion") == "success" for r in runs) else "non")' \
      || echo non)"
if [[ "$CI" != "ok" ]]; then
  log "nouvelle version ${APRES:0:7} en attente : CI pas (encore) verte"
  exit 0
fi

if ! g merge --ff-only --quiet "origin/$BRANCHE"; then
  log "ERREUR : main ne suit pas la version installée (historique réécrit ?), rien n'est changé" >&2
  exit 1
fi
log "version ${AVANT:0:7} -> ${APRES:0:7} : $(g log -1 --format=%s)"

# Dépendances : réinstallées seulement si pyproject.toml a changé
if ! g diff --quiet "$AVANT" "$APRES" -- pyproject.toml && [[ -x "$PIP" ]]; then
  log "dépendances modifiées, réinstallation"
  mapfile -t DEPS < <(python3 -c 'import sys,tomllib; print("\n".join(tomllib.load(open(sys.argv[1],"rb"))["project"]["dependencies"]))' "$CODE/pyproject.toml")
  $EN_TAB "$PIP" install -q "${DEPS[@]}"
fi

systemctl restart "$SERVICE"
if sante_ok; then
  log "tableau de bord OK en ${APRES:0:7}"
  exit 0
fi

log "ERREUR : la version ${APRES:0:7} ne répond pas, retour à ${AVANT:0:7}" >&2
g reset --hard --quiet "$AVANT"
mkdir -p "$ETAT" && echo "$APRES" > "$ETAT/refusee"
systemctl restart "$SERVICE"
exit 1
