# ADR 0002 - Canal : WhatsApp perso via CallMeBot, transfert manuel au groupe

- Statut : accepté (01/01/2027), ntfy retiré du MVP le 01/01/2027 à la demande de Mathias, demande de Mathias : « un script tournant sur GitHub et m'envoyant à moi sur mon compte perso WhatsApp ».
- Contexte : l'API Groups officielle exige un compte certifié (OBA) et limite les groupes à 8 participants ; les bibliothèques non officielles violent les CGU et exigent un serveur allumé en continu.
- Décision : envoyer l'alerte sur le WhatsApp de Mathias via CallMeBot (API gratuite, usage personnel), Mathias transfère dans le groupe.
- Conséquences : aucun risque de blocage de compte ; dépendance à un service gratuit sans garantie (un échec d'envoi est signalé par le battement de coeur ; ntfy reste une option V2) ; le transfert au groupe dépend de la disponibilité de Mathias. Plan B : API Cloud WhatsApp officielle (numéro de test, 5 destinataires vérifiés, modèles approuvés).
