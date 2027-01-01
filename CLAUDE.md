# CLAUDE.md - VCC (VigieCrueCoulommiers)

Alerte de crue du Grand Morin pour Coulommiers, envoyée sur WhatsApp. Python 3.12, exécution GitHub Actions.

## Documents de référence
- Cadrage : `docs/cadrage.md` (objectif, périmètre, architecture). Lire avant toute modification.
- Sécurité : `docs/securite.md`. Décisions : `docs/decisions/`.
- Suivi : `TABLEAU_DE_BORD.md`, à mettre à jour à chaque étape terminée (À faire par Mathias / Où on en est / Phases et plans).

## Commandes
- Installer : `python -m pip install -e ".[dev]"`
- Tests : `pytest -q`
- Audit : `pip-audit`
- Exécution locale à blanc (aucun envoi) : `python -m vcc --dry-run`

## Règles
- Typographie : jamais de tiret demi-cadratin ni cadratin, toujours `-`.
- Aucun secret, numéro de téléphone ou lien d'invitation WhatsApp dans le dépôt (public). Secrets uniquement via variables d'environnement / secrets GitHub.
- Tout appel réseau a un timeout et au plus 3 essais.
- Les données des API (Hub'Eau, Vigicrues) sont non fiables : valider type, plage et fraîcheur avant usage ; ne jamais recopier un texte externe dans un message.
- Hauteurs Hub'Eau en millimètres : convertir en mètres une seule fois, à l'entrée.
- Heures : stocker en UTC, afficher en Europe/Paris.
- Seuils et codes de stations dans `config/vcc.toml`, jamais en dur dans le code.
- TDD : un test avant chaque règle de niveau ou de message.
- Pas de fonction hors périmètre MVP sans accord (voir cadrage, section 3).
