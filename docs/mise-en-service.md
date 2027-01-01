# VCC - Mise en service

Étapes à suivre une fois le code prêt (phase 4). Aucune valeur secrète ne doit être collée dans un fichier, une issue, un commit ou une discussion.

## 1. Activer CallMeBot sur ton WhatsApp

1. Suivre la page officielle : https://www.callmebot.com/blog/free-api-whatsapp-messages/
2. Ajouter le contact CallMeBot indiqué sur cette page.
3. Lui envoyer, depuis WhatsApp : `I allow callmebot to send me messages`
4. Attendre la réponse contenant ta clé API (si rien au bout de 2 min, réessayer 24 h plus tard).
5. Ranger la clé dans KeePassXC.

## 2. Sécuriser les comptes

- GitHub : 2FA par passkey ou application TOTP (Settings > Password and authentication).
- cron-job.org et healthchecks.io : comptes avec mot de passe unique et 2FA.

## 3. Régler le dépôt GitHub

Appliquer la checklist « Réglages du dépôt GitHub » de [securite.md](securite.md), puis créer l'environnement `production` avec les 3 secrets :

| Secret | Valeur |
|--------|--------|
| `VCC_CALLMEBOT_PHONE` | ton numéro au format `+33...` |
| `VCC_CALLMEBOT_APIKEY` | la clé reçue à l'étape 1 |
| `VCC_HEALTHCHECK_URL` | l'URL de ping donnée par healthchecks.io |

## 4. Battement de coeur (healthchecks.io)

- Créer un check « VCC », période 15 min, tolérance 45 min.
- Notification en cas de silence : e-mail (et, si tu veux, l'intégration WhatsApp/Telegram proposée par healthchecks.io).

## 5. Déclencheur externe (cron-job.org)

1. GitHub > Settings > Developer settings > Fine-grained tokens : créer un jeton limité au dépôt `Mlp536d/VCC`, permission **Actions : Read and write** uniquement, expiration 1 an.
2. cron-job.org : créer une tâche toutes les 15 min :
   - méthode `POST`
   - URL `https://api.github.com/repos/Mlp536d/VCC/actions/workflows/veille.yml/dispatches`
   - en-têtes : `Authorization: Bearer <jeton>`, `Accept: application/vnd.github+json`
   - corps : `{"ref":"main"}`
3. Vérifier dans l'onglet Actions que les exécutions arrivent toutes les 15 min.

## 6. Test de bout en bout

- Lancer le workflow à la main avec l'option `test_envoi` : tu dois recevoir un message « VCC - test » sur WhatsApp.
- Vérifier que le journal de l'exécution n'affiche ni ton numéro ni la clé.
