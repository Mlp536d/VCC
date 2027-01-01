# VCC - Conception (phase 2)

Statut : proposé le 01/01/2027, à approuver par Mathias. Base : `docs/cadrage.md` (validé).

## Intention

Prévenir Mathias sur WhatsApp, pour qu'il transfère au groupe, dès qu'une crue du Grand Morin menace Coulommiers : officiellement (vigilance Vigicrues) et, quelques heures plus tôt quand c'est possible, par un « avis de montée » tiré des mesures à Meilleray (amont).

## Objectifs, non-objectifs, anti-objectifs

- **Objectifs** : ne manquer aucun passage en jaune, orange ou rouge ; donner de l'avance grâce à Meilleray et aux prévisions Vigicrues ; des messages lisibles en 5 secondes, prêts à transférer.
- **Non-objectifs** : prédire le passage au rouge (décision humaine de Vigicrues, sans délai type : février 2024 est resté orange, octobre 2024 est passé au rouge le 9 à 16h, environ 38 h avant le pic à Pommeuse) ; cartographier les rues inondées.
- **Anti-objectifs** (échec même si ça marche techniquement) : des messages en rafale qui font couper les notifications du groupe ; un message qui pourrait passer pour une consigne officielle ; une alerte déclenchée par un capteur en panne.

## Approches étudiées

| | Approche | Avantage | Limite |
|---|----------|----------|--------|
| A | Vigilance officielle seule | Zéro fausse alerte | Aucune avance sur l'État |
| **B** | **A + avis de montée à Meilleray** | **Quelques heures d'avance possibles** | **Risque de message pour rien, limité par un seuil prudent** |
| C | Seuils de hauteur maison à Pommeuse | Indépendant de Vigicrues | Pas d'historique 2024 disponible dans Hub'Eau (un mois seulement), seuils sans base solide |

**Choix de Mathias : B** (01/01/2027).

## Niveaux

Le niveau VCC est calculé à chaque exécution (toutes les 15 min) :

1. Si la vigilance Vigicrues du tronçon est jaune, orange ou rouge : niveau = cette couleur.
2. Sinon, si l'avis de montée est actif : niveau = MONTÉE.
3. Sinon : VERT.

**Avis de montée** (valeurs de départ dans `config/vcc.toml`, ajustées pendant le rodage) :
- se déclenche si la hauteur à Meilleray monte d'au moins **5 cm/h en moyenne sur 2 h**, avec au moins 8 mesures valides sur la fenêtre ;
- s'éteint quand la montée moyenne sur 3 h passe sous **1 cm/h**.

**Anti-rafale** :
- montée d'un niveau : message immédiat ;
- baisse de couleur Vigicrues : message immédiat (c'est une information officielle) ;
- MONTÉE vers VERT : un seul message « montée terminée » ;
- fin d'alerte (retour au VERT après jaune ou plus) : message quand le VERT tient depuis **6 h** ;
- rappel toutes les **3 h** tant que le niveau est au moins jaune, et aucun rappel entre 23h et 7h sauf au rouge ;
- jamais deux messages en moins de 15 min, sauf un passage au rouge.

## Données

- **Hub'Eau** `observations_tr`, grandeur H, stations Meilleray `F652000101`, Pommeuse `F655000101` (secours `F655000102`). Hauteurs reçues en mm, converties en m à l'entrée.
- **Vigicrues** : couleur du tronçon dont dépend Coulommiers et prévision de pic à Pommeuse quand elle existe.
- **Validation** : une mesure de plus de 90 min est ignorée ; un saut de plus de 50 cm en 15 min est ignoré (capteur) ; une couleur hors {vert, jaune, orange, rouge} est ignorée. Sans Vigicrues depuis plus d'1 h : le message le signale et le dernier niveau connu est conservé. Sans aucune source depuis plus d'1 h : message « données indisponibles », une fois.

**Changement par rapport au cadrage** : la prévision de pic publiée par Vigicrues est ajoutée aux messages (le cadrage excluait les prévisions chiffrées). On la reprend telle que Vigicrues la publie, sans calcul maison, parce que c'est elle qui donne la vraie avance au groupe.

## Messages

Emoji de couleur en tête, heure de Paris, virgule décimale, au plus 8 lignes, toujours le lien officiel. Aucun texte externe n'est recopié : seuls des nombres, couleurs et heures validés sont insérés dans des modèles fixes.

**MONTÉE**
```
🔵 VIGIE CRUE COULOMMIERS - AVIS DE MONTÉE
Le Grand Morin monte à Meilleray (amont)
Meilleray : 1,42 m ↗ +7 cm/h
Pommeuse : 0,35 m → stable
Pas de vigilance officielle à ce stade.
Relevé à 14h30 - infos : vigicrues.gouv.fr
```

**JAUNE / ORANGE / ROUGE** (exemple orange)
```
🟠 VIGIE CRUE COULOMMIERS - ORANGE
Vigicrues : vigilance ORANGE Grand Morin
Pommeuse : 2,85 m ↗ +6 cm/h
Meilleray (amont) : 3,10 m ↗ +4 cm/h
Pic prévu à Pommeuse (Vigicrues) : 3,20 m vers 18h
Risque de débordements importants. Suivez les consignes de la mairie.
Relevé à 14h30 - infos : vigicrues.gouv.fr
```
Phrases de risque : jaune « Débordements localisés possibles », orange « Risque de débordements importants », rouge « Crue majeure : mettez-vous en sécurité, suivez les consignes officielles ».

**Rappel** : même modèle, titre suivi de « (point de situation) ».

**Fin d'alerte**
```
✅ VIGIE CRUE COULOMMIERS - FIN D'ALERTE
Vigicrues : retour au vert depuis 6 h
Pommeuse : 1,10 m ↘ en baisse
Relevé à 09h00 - infos : vigicrues.gouv.fr
```

**Pied de message** (dernière ligne, tous les messages) : « Info indicative, non officielle. »

## Laissé au constructeur

- Endpoints Vigicrues exacts, code du tronçon, et vérification que Coulommiers dépend bien de « Grand Morin aval » (ou du tronçon qui le remplace depuis l'extension de novembre 2025).
- Format du fichier d'état sur la branche `etat`.
- Structure du code, noms des modules, tests.
