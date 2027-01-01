# VCC - Sécurité (secure by design)

## Modèle de menaces

| Actif | Menace | Parade |
|-------|--------|--------|
| Clé API CallMeBot + numéro de Mathias | Fuite dans le dépôt public ou les journaux, envoi de faux messages à Mathias | Secrets dans un environnement GitHub protégé ; la clé et le numéro ne s'affichent jamais dans les journaux (voir « Journaux ») |
| URL healthchecks.io | Faux battements masquant une panne | URL en secret |
| Jeton GitHub du déclencheur externe (cron-job.org) | Usage pour modifier le dépôt | Jeton à grain fin limité à ce seul dépôt et au seul droit « Actions : lecture et écriture », expiration 1 an |
| Compte GitHub Mlp536d | Prise de contrôle, modification du code ou des secrets | 2FA (passkey ou application TOTP, pas de SMS), codes de secours rangés dans KeePassXC |
| Compte cron-job.org | Vol du jeton GitHub qu'il stocke | 2FA activée, mot de passe unique |
| Lien d'invitation du groupe WhatsApp | Entrée d'inconnus dans le groupe | Jamais dans le dépôt ; approbation des nouveaux membres par l'admin (déjà activée) ; réinitialiser le lien s'il a circulé |
| Intégrité des alertes | Donnée aberrante (capteur en panne) déclenchant une fausse alerte | Contrôles de cohérence (saut anormal en 15 min ignoré, donnée trop ancienne ignorée), croisement avec Vigicrues |
| Chaîne d'approvisionnement | Dépendance ou action GitHub piégée | Très peu de dépendances, versions épinglées, actions GitHub épinglées par hash de commit, `pip-audit` en CI, Dependabot |
| Runner auto-hébergé + dépôt public | Pull request malveillante qui ferait exécuter du code sur le serveur | Approbation obligatoire des contributeurs externes, `veille.yml` sans déclencheur push/PR, utilisateur sans droits, aucune écriture vers le dépôt |
| Dépôt public | Pull request malveillante qui tente de lire les secrets | Les workflows lancés par une pull request venant d'un fork ne reçoivent pas les secrets ; jamais de déclencheur `pull_request_target` ; secrets limités à la branche `main` via l'environnement |

### Impact réel d'une fuite de la clé CallMeBot

La clé est liée à ton numéro : un tiers qui l'obtient peut seulement t'envoyer des messages à toi, pas à d'autres, ni lire tes conversations. Le risque se limite à de fausses alertes reçues par toi. Parade : révoquer la clé auprès de CallMeBot et en demander une nouvelle.

### Limite connue de CallMeBot

La clé et le numéro passent dans l'URL (requête GET). Le transport est chiffré (HTTPS), mais le service CallMeBot voit ton numéro et le texte des alertes (données publiques). Accepté pour un usage perso.

## Journaux (point d'attention)

GitHub masque automatiquement la valeur exacte d'un secret dans les journaux, mais pas ses variantes : le numéro encodé dans une URL (`%2B33...`) ne serait pas masqué. Règles :
- le journal `httpx` est réglé sur `WARNING` (en `INFO`, il écrit l'URL complète, clé comprise) ;
- le code ne journalise jamais une URL CallMeBot ni un objet de configuration ;
- le workflow déclare aussi la variante encodée comme valeur à masquer (`::add-mask::`).

## Réglages du dépôt GitHub (checklist)

- [x] Environnement `production` créé, limité à la branche `main` (01/01/2027)
- [ ] Secrets de l'environnement `production` : `VCC_CALLMEBOT_PHONE`, `VCC_CALLMEBOT_APIKEY`, `VCC_HEALTHCHECK_URL` (noms exacts attendus par le code) ; le job d'envoi déclare `environment: production`
- [x] Settings > Actions > General : `GITHUB_TOKEN` en lecture seule par défaut, Actions ne peut ni créer ni approuver de PR, approbation requise pour tout contributeur externe (01/01/2027)
- [x] Ruleset « Protection main » actif : suppression bloquée, force push bloqué, historique linéaire (vérifié par l'API le 01/01/2027)
- [x] Secret scanning et push protection activés (vérifié par l'API le 01/01/2027)
- [x] Dependabot : mises à jour de sécurité activées (vérifié par l'API), mises à jour de versions par `.github/dependabot.yml`
- [x] Workflows : `permissions: contents: read` partout, actions épinglées par hash, `persist-credentials: false`, variantes encodées du numéro masquées dans les journaux
- [ ] Runner auto-hébergé en France : utilisateur dédié sans sudo, `veille.yml` jamais déclenché par push ou pull request (ADR 0006) ; ne jamais approuver une pull request extérieure qui touche `.github/workflows/`

## RGPD

- Donnée personnelle traitée : le numéro de téléphone de Mathias (destinataire), stocké en secret. Aucune donnée des membres du groupe n'est traitée par le robot (le transfert dans le groupe est manuel).
- Données hydrologiques : publiques, licence ouverte Etalab.
- Services tiers : CallMeBot, GitHub, cron-job.org et healthchecks.io ; seuls le texte de l'alerte (données publiques) et le numéro de Mathias (chez CallMeBot) transitent.
- Conservation : l'état ne garde que le dernier niveau et l'heure du dernier envoi ; les journaux GitHub sont conservés 90 jours par défaut (réductible).

## Règles pour le code

- Aucune valeur secrète dans le code, les tests, les exemples ou les messages de commit ; `.env` ignoré par git, seul `.env.example` (valeurs factices) est versionné.
- Le texte des alertes est construit par le code à partir de valeurs numériques et de couleurs validées : aucun texte venu d'une source externe n'est recopié tel quel dans un message.
- Délais d'attente (timeouts) sur tous les appels réseau.

## Rotation

| Élément | Fréquence | Prochaine échéance |
|---------|-----------|--------------------|
| Jeton GitHub de cron-job.org | 1 an (expiration forcée) | à la création + 1 an |
| Clé CallMeBot | en cas de doute de fuite | - |
