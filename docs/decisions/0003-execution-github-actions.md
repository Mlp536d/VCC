# ADR 0003 - Exécution : GitHub Actions, déclencheur externe, dépôt public

- Statut : accepté par Mathias (01/01/2027).
- Contexte : besoin d'un relevé toutes les 15 min, gratuit, sans serveur. Les tâches planifiées GitHub peuvent être retardées et sont désactivées après 60 jours sans activité sur un dépôt public.
- Décision : workflow GitHub Actions déclenché par cron-job.org (`workflow_dispatch`, 15 min) avec la planification GitHub en secours ; dépôt public pour des minutes illimitées ; battement de coeur healthchecks.io.
- Conséquences : 0 EUR ; code visible de tous (aucun secret dedans) ; si le dépôt doit être privé, passer à 30 min pour tenir dans les 2 000 min/mois gratuites.
