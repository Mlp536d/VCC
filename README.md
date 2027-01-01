# VCC - VigieCrueCoulommiers

Alerte automatique de risque de crue du Grand Morin à Coulommiers (77120), envoyée sur WhatsApp.

> Information indicative. La référence officielle reste [Vigicrues](https://www.vigicrues.gouv.fr) et les consignes de la mairie de Coulommiers.

## Comment ça marche

1. Toutes les 15 minutes, un workflow GitHub Actions, exécuté sur un petit serveur en France, lit :
   - les hauteurs d'eau du Grand Morin à **Meilleray** (amont) et **Pommeuse** (aval) via [Hub'Eau](https://hubeau.eaufrance.fr/page/api-hydrometrie) ;
   - la vigilance officielle du tronçon **Grand Morin aval** via Vigicrues.
2. Il calcule un niveau : Vert, Pré-alerte, Jaune, Orange, Rouge.
3. À chaque changement de niveau, il envoie un message WhatsApp (via CallMeBot).
4. Le message est transféré dans le groupe WhatsApp.

Sources de données : Hub'Eau / Vigicrues (licence ouverte Etalab). Voir aussi le [SMAGE des 2 Morin](https://smage2morin.fr/les-morin-en-direct/).

## Installation

Statut : code prêt, relu et testé (144 tests) ; en attente du serveur en France pour la mise en service. Voir [docs/cadrage.md](docs/cadrage.md), [docs/mise-en-service.md](docs/mise-en-service.md) et [TABLEAU_DE_BORD.md](TABLEAU_DE_BORD.md).

Secrets GitHub Actions attendus (jamais dans le code) : voir [.env.example](.env.example) et [docs/securite.md](docs/securite.md).

## Tableau de bord local (Windows)

Une page qui montre en direct le niveau du Grand Morin à Meilleray, Pommeuse et sur l'Aubetin, la vigilance Vigicrues, la pluie et l'humidité des sols. Elle tourne sur votre PC, qui doit être en France : Vigicrues ne répond pas ailleurs.

1. Python 3.12 ou plus installé (sinon : `winget install Python.Python.3.12`).
2. Double-cliquer sur `lancer.bat` : la première fois, il installe ce qu'il faut (1 à 2 minutes), puis ouvre la page `http://127.0.0.1:8000/` dans le navigateur.
3. Laisser la fenêtre noire ouverte : les données sont relues toutes les 10 minutes. La fermer arrête le tableau de bord.

Le serveur n'écoute que sur votre PC (127.0.0.1) : personne d'autre sur le réseau n'y a accès.

## Développement

```
python3 -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
pytest -q
python -m vcc --dry-run   # lit les sources, affiche le message éventuel, n'envoie rien
```

Vigicrues ne répond que depuis la France : ailleurs, le robot continue avec Hub'Eau et le signale.

## Licence

À définir (MIT proposée).
