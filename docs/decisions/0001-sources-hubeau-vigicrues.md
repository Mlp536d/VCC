# ADR 0001 - Sources : Hub'Eau + Vigicrues

- Statut : accepté (01/01/2027)
- Contexte : la page « Les Morin en direct » du SMAGE (plateforme STRYMO) n'a pas d'API publique connue et affiche les mêmes stations que le réseau Vigicrues.
- Décision : lire les mesures via Hub'Eau Hydrométrie v2 (`observations_tr`) et la vigilance via les flux Vigicrues. Le site du SMAGE sert de lien d'information dans les messages.
- Conséquences : sources officielles, gratuites, sans clé, licence Etalab. Dépendance à la disponibilité d'Hub'Eau (tableau de santé public : hubeau.eaufrance.fr/status).
