# ADR 0004 - Stack : Python 3.12, dépendances minimales

- Statut : proposé, à valider en conception.
- Décision : Python 3.12, `httpx` pour HTTP, `pytest` pour les tests, état en JSON sur une branche `etat`.
- Raison : lisible, tests simples, aucune compilation, très peu de dépendances à auditer.
