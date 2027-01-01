# VCC - VigieCrueCoulommiers

Alerte automatique de risque de crue du Grand Morin à Coulommiers (77120), envoyée sur WhatsApp.

> Information indicative. La référence officielle reste [Vigicrues](https://www.vigicrues.gouv.fr) et les consignes de la mairie de Coulommiers.

## Comment ça marche

1. Toutes les 15 minutes, un workflow GitHub Actions lit :
   - les hauteurs d'eau du Grand Morin à **Meilleray** (amont) et **Pommeuse** (aval) via [Hub'Eau](https://hubeau.eaufrance.fr/page/api-hydrometrie) ;
   - la vigilance officielle du tronçon **Grand Morin aval** via Vigicrues.
2. Il calcule un niveau : Vert, Pré-alerte, Jaune, Orange, Rouge.
3. À chaque changement de niveau, il envoie un message WhatsApp (via CallMeBot).
4. Le message est transféré dans le groupe WhatsApp.

Sources de données : Hub'Eau / Vigicrues (licence ouverte Etalab). Voir aussi le [SMAGE des 2 Morin](https://smage2morin.fr/les-morin-en-direct/).

## Installation

Statut : cadrage validé, code à venir. Voir [docs/cadrage.md](docs/cadrage.md), [docs/mise-en-service.md](docs/mise-en-service.md) et [TABLEAU_DE_BORD.md](TABLEAU_DE_BORD.md).

Secrets GitHub Actions attendus (jamais dans le code) : voir [.env.example](.env.example) et [docs/securite.md](docs/securite.md).

## Licence

À définir (MIT proposée).
