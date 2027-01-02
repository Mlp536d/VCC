# 0007 - Mise à jour automatique du VPS depuis GitHub

Date : 2027-01-02. Statut : proposée.

## Contexte
Le VPS ikesvr fait tourner deux choses :
- le robot d'alerte (workflow `veille.yml` sur le runner auto-hébergé) : il récupère `main` à chaque exécution, donc il est toujours à jour ;
- le tableau de bord (`vcc-tableau.service`, servi par Caddy sur vcc.ioctl.eu) : clone fixe dans `/opt/vcc-tableau/VCC`, mis à jour seulement à la main (`installer-tableau.sh --maj`).

## Décision
Le VPS **tire** les mises à jour (minuteur systemd `vcc-maj.timer`, toutes les 10 min). GitHub ne pousse rien vers le VPS : pas de clé SSH ni de secret de déploiement dans GitHub.
Une version n'est installée que si :
1. elle est sur `main` (protégée, historique linéaire) et suit la version en place (`merge --ff-only`) ;
2. le job `tests` de la CI est vert pour ce commit précis (API publique GitHub, sans jeton).
Après redémarrage, `/api/donnees` doit répondre 200 ; sinon retour automatique à la version précédente, et la version refusée n'est plus réessayée jusqu'au commit suivant.
Les dépendances ne sont réinstallées que si `pyproject.toml` change.

## Alternatives écartées
- Déploiement poussé par GitHub Actions (SSH) : demande une clé privée dans GitHub, surface d'attaque plus grande.
- Job de déploiement sur le runner existant : le runner (utilisateur vcc) devrait obtenir des droits sudo sur un autre service.
- Watchtower / webhook : inutile sans conteneur, webhook exposé sur Internet.

## Conséquences
- Délai de mise en ligne : CI (~1 min) puis au plus ~11 min.
- Le script tourne en root mais est copié dans `/usr/local/sbin` : un commit ne peut pas modifier seul ce qui s'exécute en root ; il faut relancer `installer-maj-auto.sh`.
- git tourne en tant que `vcctab` (propriétaire du clone).
