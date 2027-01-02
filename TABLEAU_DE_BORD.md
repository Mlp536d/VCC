# Tableau de bord - VCC (VigieCrueCoulommiers)

Dernière mise à jour : 01/01/2027

## À faire par toi (Mathias)

- [ ] Sur le VPS, activer la mise à jour automatique du tableau de bord : `bash /opt/vcc-tableau/VCC/deploy/vps/installer-maj-auto.sh` (après fusion de la branche `maj-auto-vps`, voir ADR 0007)
- [ ] Activer CallMeBot sur ton WhatsApp et ranger la clé dans KeePassXC ([mise-en-service.md](docs/mise-en-service.md), étape 1). Ne pas la coller dans le chat.
- [ ] Vérifier la 2FA de ton compte GitHub (passkey ou TOTP, pas de SMS).
- [ ] Ajouter les secrets dans l'environnement `production` avec ces noms exacts : `VCC_CALLMEBOT_PHONE`, `VCC_CALLMEBOT_APIKEY` (et plus tard `VCC_HEALTHCHECK_URL`).
- [ ] Créer les comptes gratuits healthchecks.io et cron-job.org (avec 2FA).
- [ ] Décider des messages éphémères (24 h) dans le groupe WhatsApp.
- [ ] Choisir le VPS en France (autre discussion), puis suivre `docs/mise-en-service.md` étape 4.

## Où on en est

Robot d'alerte codé, relu et corrigé (144 tests, branche `vcc-construction`, à fusionner après relecture). Vigicrues ne répond pas depuis GitHub : exécution prévue sur un petit serveur en France (ADR 0006), recherche du VPS en cours. Ensuite : page de tableau de bord sur GitHub Pages.

## Phases et plans

| Phase | Contenu | Statut |
|-------|---------|--------|
| 1. Cadrage | Sources, canal, périmètre, sécurité, architecture | Terminé (validé) |
| 2. Conception | Niveaux (choix B : vigilance + avis de montée), anti-rafale, formats des messages ([design](docs/superpowers/specs/2027-01-01-vcc-conception-design.md)) | Approuvé (01/01/2027) |
| 3. Construction | 8 tâches ([plan](docs/superpowers/plans/2027-01-01-vcc-construction.md)) : socle + capture des API, HTTP, sources et analyse, état, décision, messages, envoi, workflow | Terminé (branche `vcc-construction`) |
| 4. Mise en service | VPS en France + runner, secrets, cron-job.org, healthchecks.io, test d'envoi réel ([mise-en-service.md](docs/mise-en-service.md)) | En attente du VPS |
| 5. Rodage | 2 semaines en parallèle de Vigicrues, ajustement des seuils | À faire |
| 6. Tableau de bord | Version locale Windows faite (`lancer.bat`, `python -m vcc.tableau`, `C:\Dev\VCC`) : niveaux, vigilance et prévisions Vigicrues, pluie, humidité des sols, indice indicatif. Reste : version en ligne GitHub Pages alimentée par le serveur en France | En cours |
| V2 (option) | Secours ntfy, publication directe dans le groupe (numéro dédié), Météo-France, Aubetin | Idées |

## Améliorations notées (relecture du 01/01/2027, non bloquantes)

- Écriture de l'état atomique ; état illisible qui ne ferait pas planter le robot.
- Marge de 2 min sur l'écart de 15 min et les rappels.
- Pas de « fin d'alerte » ni « montée terminée » la nuit ; pas de fin d'alerte si Vigicrues est injoignable.
- « Données indisponibles » seulement après 1 h dès le premier lancement.
- Plage de hauteur plausible sur Hub'Eau ; libellé du tronçon lu dans la config.
- Runner : envisager un runner éphémère ; vérifier les droits exacts du jeton cron-job.org.

## Journal des décisions
- 2027-01-02 : ADR 0007, le VPS tire les mises à jour du tableau de bord (main + CI verte, retour arrière).

- 01/01/2027 : cadrage validé.
- 01/01/2027 : sources Hub'Eau + Vigicrues (ADR 0001).
- 01/01/2027 : envoi sur le WhatsApp perso via CallMeBot, transfert manuel au groupe ; ntfy reporté en V2 (ADR 0002).
- 01/01/2027 : GitHub Actions + déclencheur externe cron-job.org, dépôt public (ADR 0003).
- 01/01/2027 : Vigicrues injoignable depuis GitHub ; exécution sur un serveur en France (ADR 0006) ; tronçon IF16 et adresses Vigicrues vérifiées (ADR 0005).
- 01/01/2027 : page de tableau de bord GitHub Pages validée ; version locale Windows livrée dans C:\Dev\VCC (corrigée : fuseaux horaires Windows, redirections Vigicrues).
- 01/01/2027 : déclenchement B = vigilance Vigicrues + avis de montée à Meilleray ; prévision de pic Vigicrues ajoutée aux messages.
