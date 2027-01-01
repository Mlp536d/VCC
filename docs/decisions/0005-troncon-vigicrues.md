# ADR 0005 - Tronçon et endpoints Vigicrues

- Statut : accepté (01/01/2027), accessibilité depuis GitHub Actions non résolue.
- Tronçon : **IF16 « Grand Morin aval »**, relevé par Mathias le 01/01/2027 depuis un navigateur en France.
- Endpoints (publics, sans clé) :
  - couleur des tronçons : `https://www.vigicrues.gouv.fr/services/InfoVigiCru.geojson` (environ 1 Mo ; `/services/1/InfoVigiCru.geojson` y redirige, et `station.json/` redirige vers `station.json/index.php` : le client suit les redirections https, vérifié le 01/01/2027), filtrer `properties.CdEntCru = IF16`, champ `NivInfViCr` (1 vert, 2 jaune, 3 orange, 4 rouge) ; l'ancienne adresse `vigicrues.geojson` et les champs `CdEntVigiCru` / `NivSituVigiCruEnt` renvoient une erreur 404 (vérifié le 01/01/2027) ;
  - fiche station (crues de référence) : `https://www.vigicrues.gouv.fr/services/station.json/?CdStationHydro=F655000101` ;
  - prévisions (publiées seulement en vigilance) : `https://www.vigicrues.gouv.fr/services/previsions.json/?CdStationHydro=F655000101&FormatDate=iso`, liste `Simul.Prevs` de `{DtPrev, ResMinPrev, ResMoyPrev, ResMaxPrev}` en m : la valeur basse a 9 chances sur 10 d'être dépassée, la centrale 5 sur 10, la haute 1 sur 10 (texte officiel `CommentSimul`) ;
  - composition du tronçon : `https://www.vigicrues.gouv.fr/services/v1.1/TronEntVigiCru.json/?CdEntVigiCru=IF16&TypEntVigiCru=8` (stations Meilleray, Pommeuse, Pommeuse [Le Poncet], Couilly-Pont-aux-Dames).
- Crues de référence à Pommeuse : 3,74 m (10/10/2024), 3,42 m (01/06/2016), 2,90 m (22/01/2018).
- Station Aubetin à Pommeuse : `F657000201` (hors périmètre MVP).
- **Problème constaté** : depuis les serveurs de GitHub Actions, `www.vigicrues.gouv.fr` ne répond pas (délai de connexion dépassé sur 5 adresses, 2 captures le 01/01/2027 à 10h27 et 10h30 UTC), alors que Hub'Eau répond. Depuis la France, Vigicrues répond. Depuis une page web, Vigicrues refuse les appels (pas d'en-têtes CORS) : la page de tableau de bord devra lire un fichier déposé par le serveur. Décision d'hébergement en attente (voir tableau de bord).
- La carte « Les Morin en direct » (iframe `smage2morin.strymo.fr`) n'est pas lue automatiquement : son robots.txt interdit l'accès aux robots, et elle reprend les mêmes données officielles.
