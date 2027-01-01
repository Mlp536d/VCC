# Tableau de bord - VCC (VigieCrueCoulommiers)

Dernière mise à jour : 01/01/2027

## À faire par toi (Mathias)

- [ ] Activer CallMeBot sur ton WhatsApp et ranger la clé dans KeePassXC ([mise-en-service.md](docs/mise-en-service.md), étape 1). Ne pas la coller dans le chat.
- [ ] Vérifier la 2FA de ton compte GitHub (passkey ou TOTP, pas de SMS).
- [ ] Ajouter les secrets dans l'environnement `production` avec ces noms exacts : `VCC_CALLMEBOT_PHONE`, `VCC_CALLMEBOT_APIKEY` (et plus tard `VCC_HEALTHCHECK_URL`).
- [ ] Créer les comptes gratuits healthchecks.io et cron-job.org (avec 2FA).
- [ ] Décider des messages éphémères (24 h) dans le groupe WhatsApp.

## Où on en est

Phase 1 (cadrage) validée le 01/01/2027. Dépôt public créé et sécurisé (secret scanning, push protection, Dependabot, ruleset sur `main`, environnement `production`, workflows en lecture seule, approbation des forks). Prochaine étape : phase 2, conception (code du tronçon Vigicrues, calibrage des seuils sur les crues 2024, format final des messages).

## Phases et plans

| Phase | Contenu | Statut |
|-------|---------|--------|
| 1. Cadrage | Sources, canal, périmètre, sécurité, architecture | Terminé (validé) |
| 2. Conception | Niveaux (choix B : vigilance + avis de montée), anti-rafale, formats des messages ([design](docs/superpowers/specs/2027-01-01-vcc-conception-design.md)) | Approuvé (01/01/2027) |
| 3. Construction | 8 tâches ([plan](docs/superpowers/plans/2027-01-01-vcc-construction.md)) : socle + capture des API, HTTP, sources et analyse, état, décision, messages, envoi, workflow | Plan rédigé, à valider |
| 4. Mise en service | Secrets, workflow, déclencheur cron-job.org, healthchecks.io, test d'envoi réel ([mise-en-service.md](docs/mise-en-service.md)) | À faire |
| 5. Rodage | 2 semaines en parallèle de Vigicrues, ajustement des seuils | À faire |
| V2 (option) | Secours ntfy, publication directe dans le groupe (numéro dédié), Météo-France, Aubetin | Idées |

## Journal des décisions

- 01/01/2027 : cadrage validé.
- 01/01/2027 : sources Hub'Eau + Vigicrues (ADR 0001).
- 01/01/2027 : envoi sur le WhatsApp perso via CallMeBot, transfert manuel au groupe ; ntfy reporté en V2 (ADR 0002).
- 01/01/2027 : GitHub Actions + déclencheur externe cron-job.org, dépôt public (ADR 0003).
- 01/01/2027 : déclenchement B = vigilance Vigicrues + avis de montée à Meilleray ; prévision de pic Vigicrues ajoutée aux messages.
