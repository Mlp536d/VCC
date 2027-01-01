# ADR 0006 - Exécution sur un serveur en France (runner GitHub auto-hébergé)

- Statut : accepté (01/01/2027), choix du serveur en cours (recherche de VPS par Mathias).
- Contexte : `www.vigicrues.gouv.fr` ne répond pas depuis les serveurs de GitHub Actions (ADR 0005) ni aux appels depuis une page web (pas de CORS). Il répond depuis la France.
- Décision : le workflow `veille.yml` tourne sur un runner auto-hébergé étiqueté `vcc-france`, installé sur un petit VPS en France. Code, secrets, environnement `production` et déclencheur cron-job.org inchangés.
- Sécurité (dépôt public + runner auto-hébergé) :
  - `veille.yml` ne se déclenche que par `workflow_dispatch` (et plus tard `schedule`), jamais sur `push` ni `pull_request` ;
  - `ci.yml`, qui tourne sur les pull requests, reste sur les machines GitHub (`ubuntu-24.04`) ;
  - approbation requise pour les workflows de tout contributeur externe (déjà réglée) : ne jamais approuver une pull request extérieure qui modifie `.github/workflows/` ;
  - `permissions: contents: read` : le serveur ne peut rien écrire dans le dépôt ; l'état reste sur son disque (`~/vcc-etat/etat.json`) ;
  - runner installé sous un utilisateur dédié, sans sudo, en service.
- Alternative écartée pour l'instant : une simple tâche cron sur le serveur, sans GitHub Actions. Plus simple et sans lien d'exécution depuis GitHub, mais elle perd l'environnement `production` et l'historique des exécutions. À reconsidérer si le runner pose problème.
- Coût : quelques euros par mois (à préciser selon le VPS retenu).
