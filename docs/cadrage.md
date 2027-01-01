# VCC - VigieCrueCoulommiers : cadrage

Version 1.0 - 01/01/2027 - statut : cadrage validé par Mathias le 01/01/2027.

## 1. Objectif et critères de succès

**Besoin en une phrase** : prévenir automatiquement Mathias (puis, par transfert, le groupe WhatsApp) dès qu'une crue du Grand Morin menace Coulommiers (77120), à partir des données officielles, sans qu'il ait à surveiller les sites lui-même.

**« Terminé » ressemble à** : un script qui tourne seul sur GitHub, lit les hauteurs d'eau et la vigilance officielle, et envoie un message WhatsApp clair sur le compte perso de Mathias à chaque changement de niveau de risque, message qu'il transfère en un geste dans le groupe.

**Critères de succès mesurables**

| # | Critère | Cible |
|---|---------|-------|
| C1 | Délai entre la publication d'une donnée et l'alerte reçue | < 30 min (objectif 15 min) |
| C2 | Fausses alertes (alerte sans hausse réelle) | 0 sur une saison, grâce à l'hystérésis |
| C3 | Alerte manquée lors d'un passage en vigilance jaune ou plus | 0 |
| C4 | Panne silencieuse du robot | détectée en < 1 h (battement de coeur) |
| C5 | Coût mensuel | 0 EUR |
| C6 | Aucune donnée personnelle ni secret dans le dépôt public | vérifié à chaque commit |

## 2. Recherche et benchmark

### 2.1 Sources de données (vérifiées le 01/01/2027)

| Source | Ce qu'elle donne | Accès | Rôle dans VCC |
|--------|------------------|-------|---------------|
| **Hub'Eau Hydrométrie v2** (`observations_tr`) | Hauteurs (mm) et débits (l/s) quasi temps réel, mis à jour par le producteur toutes les 5 à 60 min | API REST publique, sans clé, licence ouverte Etalab | **Source principale des mesures** |
| **Vigicrues** (vigilance par tronçon) | Couleur officielle vert / jaune / orange / rouge du tronçon « Grand Morin aval » | Flux publics (JSON-LD, GeoJSON, RSS par tronçon) | **Source principale du niveau de risque** |
| **SMAGE des 2 Morin** (Les Morin en direct, plateforme STRYMO de PCM) | Carte des stations Grand Morin et Aubetin à Pommeuse, vigilance Météo-France du 77 | Page web, pas d'API publique connue | Lien « pour en savoir plus » dans les messages ; à contacter pour une éventuelle API |
| Météo-France vigilance | Vigilance départementale (pluie-inondation, etc.) | API avec clé (portail API Météo-France) | V2 |

**Stations retenues** (référentiel Hub'Eau, département 77) :

| Code | Station | Position par rapport à Coulommiers | Usage |
|------|---------|-----------------------------------|-------|
| `F652000101` | Le Grand Morin à Meilleray | Amont | **Anticipation** : en octobre 2024, le pic y est arrivé à 07h10 UTC, contre 13h30 à Pommeuse (environ 6 h d'avance, un seul épisode, à confirmer) |
| `F655000101` | Le Grand Morin à Pommeuse | Aval immédiat (environ 5 km) | **Station de référence** du tronçon ; pic d'octobre 2024 : 3,74 m |
| `F655000102` | Le Grand Morin à Pommeuse - rive droite provisoire | Aval immédiat | Secours si `F655000101` ne répond pas |

Il n'existe pas de station hydrométrique dans Coulommiers même : Pommeuse sert de référence, Meilleray d'alerte précoce.

### 2.2 Canaux d'envoi vers WhatsApp (vérifiés le 01/01/2027)

| Option | Fonctionne depuis GitHub Actions | Coût | Conformité | Limites | Verdict |
|--------|----------------------------------|------|------------|---------|---------|
| **CallMeBot** (message vers son propre numéro) | Oui, un simple appel HTTP | Gratuit | Service tiers, API gratuite réservée à l'usage personnel | Service partagé sans garantie, parfois lent ; envoi uniquement vers soi | **Retenu pour le MVP** |
| API Cloud WhatsApp officielle, numéro de test Meta | Oui (appel HTTPS) | Gratuit vers 5 numéros vérifiés | Officiel | Hors fenêtre de 24 h, seuls des modèles (templates) approuvés passent ; jeton de test valable 24 h, jeton permanent plus lourd à obtenir | Plan B si CallMeBot devient instable |
| API Groups officielle (publication directe dans le groupe) | Oui | Payant au message | Officiel | Réservée aux comptes certifiés (OBA) et limitée à 8 participants par groupe | Écartée |
| Bibliothèque non officielle (Baileys, whatsapp-web.js, WAHA) avec numéro dédié admin du groupe | Non (session persistante, serveur allumé en continu) | Carte SIM + VPS | Contraire aux CGU WhatsApp, risque de blocage du numéro | Maintenance, faux paquets npm piégés déjà observés | Écartée pour le MVP, envisageable en V2 avec numéro dédié |
| ntfy.sh (notification push) | Oui | Gratuit | Service ouvert, auto-hébergeable | Application ntfy à installer | Non retenu pour l'instant (V2 possible comme secours) |

### 2.3 Projets existants

| Projet | Ce qu'il fait | Pourquoi il ne suffit pas |
|--------|---------------|--------------------------|
| vigicrues.gouv.fr | Référence officielle, cartes, bulletins | Pas de notification WhatsApp, il faut aller voir |
| sentival.fr | Bulletins PDF par station (Pommeuse, Couilly) | Consultation, pas de push WhatsApp |
| Intégrations Home Assistant (capteurs REST Hub'Eau / RSS Vigicrues) | Capteurs domotiques | Nécessite un serveur Home Assistant |
| Acteur Apify « French River Levels » | Dernière hauteur par commune via Hub'Eau | Pas d'alerte, pas de WhatsApp |

**Conclusion : construire**, car aucun outil ne combine Vigicrues + stations du Grand Morin + WhatsApp. Le projet reste petit : réutilisation directe des API publiques, aucune brique lourde.

## 3. Périmètre

### MVP (V1)
1. Relever toutes les 15 min les hauteurs de Meilleray et Pommeuse (Hub'Eau) et la couleur Vigicrues du tronçon Grand Morin aval.
2. Calculer un **niveau VCC** : Vert, Pré-alerte (hausse rapide à Meilleray), Jaune, Orange, Rouge (couleurs Vigicrues).
3. Envoyer un message WhatsApp à Mathias (CallMeBot) **uniquement au changement de niveau**, puis un point toutes les 3 h tant que le niveau est au moins Jaune, et un message de fin d'alerte.
4. Battement de coeur : ping healthchecks.io à chaque exécution ; si le robot se tait plus d'1 h, Mathias est prévenu.
5. Mémoriser l'état (dernier niveau, dernier envoi) entre deux exécutions.

### Hors périmètre V1
- Publication automatique directe dans le groupe WhatsApp (transfert manuel par Mathias).
- Prévisions chiffrées, cartes, graphiques, site web.
- Canal de secours ntfy (V2).
- Météo-France, Petit Morin, Aubetin, autres villes.
- Commandes interactives (« /niveau ») depuis WhatsApp.

## 4. Sécurité et conformité

Voir [securite.md](securite.md). Points clés : secrets uniquement dans les secrets GitHub Actions, aucun numéro de téléphone, clé API ni lien d'invitation du groupe dans le dépôt, permissions GitHub minimales, dépendances épinglées et auditées, textes des messages fixés par le code (aucun contenu tiers recopié tel quel).

## 5. Interface

L'interface, c'est le message WhatsApp. Il doit se lire en 5 secondes sur un téléphone, même transféré.

**Hypothèse retenue** : groupe de proches et voisins, ton factuel et calme, toujours un renvoi vers la source officielle.

Exemple (niveau Orange) :

```
🟠 VIGIE CRUE COULOMMIERS - ORANGE
Grand Morin : vigilance ORANGE (Vigicrues)

Pommeuse : 2,85 m ↗ +6 cm/h
Meilleray (amont) : 3,10 m ↗ +4 cm/h
Relevé à 14h30

Risque de débordement important.
Suivez les consignes de la mairie.
Infos : vigicrues.gouv.fr
```

Règles : un emoji de couleur en tête (lisible sans lire), heures en heure de Paris, virgule décimale, pas plus de 8 lignes, un lien officiel.

**Réglages du groupe observés** : seuls les admins publient (bon pour un canal d'alerte) ; les messages éphémères à 24 h sont activés, donc une alerte disparaîtra au bout d'un jour, sauf si elle est gardée ou si le délai est modifié.

## 6. Connectivité

- **Entrées** : Hub'Eau (HTTPS, JSON, sans clé) ; Vigicrues (HTTPS, JSON/GeoJSON, sans clé).
- **Sorties** : CallMeBot (HTTPS GET, clé API) ; healthchecks.io (HTTPS GET, URL secrète).
- **Déclenchement** : GitHub Actions. Les tâches planifiées de GitHub peuvent partir en retard (souvent de quelques minutes, parfois bien plus sur un dépôt neuf) et sont désactivées après 60 jours sans activité sur un dépôt public. Parade : un déclencheur externe gratuit (cron-job.org) appelle `workflow_dispatch` toutes les 15 min avec un jeton GitHub à droits limités ; la planification GitHub reste en filet de sécurité.
- **Erreurs** : 3 essais avec attente progressive ; si une source est muette, on garde le dernier niveau connu et on le signale dans le message ; si toutes les sources sont muettes plus d'1 h, alerte « données indisponibles ».

## 7. Architecture, stack, coûts, risques

```
cron-job.org (15 min) ──► GitHub Actions (workflow_dispatch)
                               │
                               ▼
                        vcc (Python 3.12)
              ┌────────────────┼─────────────────┐
              ▼                ▼                 ▼
          Hub'Eau         Vigicrues      état (branche "etat", JSON)
              └───────┬────────┘
                      ▼
              moteur de niveaux (hystérésis)
                      │ changement ?
          ┌───────────┴────────────┐
          ▼                        ▼
      CallMeBot             healthchecks.io
     (WhatsApp de            (battement
       Mathias)               de coeur)
          │
          ▼
   transfert manuel dans le groupe WhatsApp
```

**Stack** : Python 3.12, bibliothèque standard + `httpx` (HTTP) + `pytest`. Pas de base de données : l'état tient dans un petit fichier JSON commité sur une branche dédiée, uniquement quand il change.

**Coûts** : 0 EUR. Dépôt public = minutes GitHub Actions gratuites. En dépôt privé (2 000 min/mois sur l'offre gratuite), il faudrait espacer à 30 min.

**Risques et parades**

| Risque | Parade |
|--------|--------|
| CallMeBot lent ou arrêté | Le battement de coeur signale les échecs d'envoi ; plan B : ntfy ou API Cloud officielle |
| Retard ou arrêt des tâches planifiées GitHub | Déclencheur externe + battement de coeur |
| Seuils mal calibrés | Seuils en configuration, calibrés sur les crues de février et octobre 2024 (historique Hub'Eau) avant mise en service |
| Station en panne pendant une crue | Station de secours + niveau Vigicrues indépendant |
| Alerte prise pour une consigne officielle | Mention systématique « information indicative, se référer à Vigicrues et à la mairie » |
| Fuite du numéro ou de la clé | Secrets GitHub uniquement, revue avant chaque commit |

## Points ouverts (à trancher en conception)

1. Code exact du tronçon Vigicrues « Grand Morin aval » et format du flux à interroger.
2. Seuils de pré-alerte (vitesse de montée à Meilleray) et de fin d'alerte, à calibrer sur l'historique 2024.
3. Garder ou non les messages éphémères dans le groupe.
4. Demander au SMAGE s'il expose une API ou un flux de données.
