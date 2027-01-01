# VCC - Plan de construction

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** un robot Python lancé par GitHub Actions toutes les 15 min qui calcule le niveau de crue pour Coulommiers et envoie les messages WhatsApp prévus par la conception via CallMeBot.

**Architecture:** fonctions pures et testées hors ligne (analyse, niveaux, décision, messages) entourées d'une fine couche réseau (Hub'Eau, Vigicrues, CallMeBot, healthchecks.io). L'état tient dans `etat.json` sur la branche `etat`. Les réponses réelles des API sont capturées une fois par un workflow dédié et servent de fixtures.

**Tech Stack:** Python 3.12 (préinstallé sur `ubuntu-24.04`), `httpx`, `pytest`, `pip-audit`, `tomllib`, `zoneinfo`.

**Spec:** `docs/superpowers/specs/2027-01-01-vcc-conception-design.md` (+ `docs/cadrage.md`, `docs/securite.md`)

## Global Constraints

- Typographie : jamais de tiret demi-cadratin ni cadratin, partout (code, messages, docs, commits).
- Aucun secret, numéro réel ni lien WhatsApp dans le dépôt. Secrets lus uniquement dans `VCC_CALLMEBOT_PHONE`, `VCC_CALLMEBOT_APIKEY`, `VCC_HEALTHCHECK_URL`.
- Tout appel réseau : timeout 10 s, au plus 3 essais (attentes 2 s puis 4 s).
- Logger `httpx` et `httpcore` réglés sur `WARNING` ; aucune URL CallMeBot ni objet de config journalisé.
- Hauteurs Hub'Eau en mm, converties en m une seule fois à l'entrée. Heures stockées en UTC, affichées en `Europe/Paris`.
- Seuils, stations et tronçon lus dans `config/vcc.toml`, jamais en dur.
- Messages : modèles fixes de la spec, virgule décimale, au plus 8 lignes, dernière ligne « Info indicative, non officielle. ». Aucun texte externe inséré.
- Workflows : actions épinglées par hash de commit, `permissions` minimales, job d'envoi avec `environment: production`, pas de `pull_request_target`.
- Stations : Meilleray `F652000101`, Pommeuse `F655000101`, secours `F655000102`.

## Review Focus

1. Vigicrues répond mais sans le tronçon attendu (renommé depuis l'extension de novembre 2025) : niveau conservé + mention « Vigicrues indisponible », jamais de retour silencieux au vert. Test en Task 5.
2. Hub'Eau renvoie une série vide ou avec des trous la nuit : l'avis de montée ne se déclenche pas sans 8 mesures valides. Test en Task 3.
3. Premier lancement sans branche `etat` : état initial VERT, aucun message envoyé. Tests en Task 4 et Task 5, étape workflow en Task 8.
4. CallMeBot renvoie une erreur : l'état n'est pas mis à jour (le message repartira au prochain passage) et le ping healthchecks part en `/fail`. Test en Task 7.
5. Deux exécutions simultanées (déclencheur externe + planification GitHub) : `concurrency` dans le workflow, sans annulation de l'exécution en cours. Vérification en Task 8.

---

### Task 1: Socle du projet et capture des réponses réelles des API

**Files:**
- Create: `pyproject.toml`, `src/vcc/config.py`, `tests/test_config.py`
- Create: `.github/workflows/ci.yml`, `.github/workflows/capture.yml`, `scripts/capture_fixtures.py`
- Modify: `config/vcc.toml` (renseigner `troncon_code` une fois capturé)

**Interfaces:**
- Produces: `load_config(path: Path) -> Config` ; `Config` (dataclass figée) avec `stations.reference/secours/amont: str`, `vigicrues.troncon_code: str`, `vigicrues.troncon_libelle: str`, `seuils.*` et `envoi.*` typés (int, float ou str selon `config/vcc.toml`).

- [ ] **Step 1:** `pyproject.toml` : paquet `vcc` sous `src/`, `requires-python = ">=3.12"`, dépendance `httpx` épinglée en plage mineure, extra `dev` = `pytest`, `pip-audit`. Vérifier : `python -m pip install -e ".[dev]"` réussit.
- [ ] **Step 2: Test qui échoue** `tests/test_config.py::test_charge_config_reelle` : `cfg = load_config(Path("config/vcc.toml"))` ; `cfg.stations.amont == "F652000101"` ; `cfg.seuils.montee_declenche_cm_h == 5` ; `cfg.envoi.silence_nuit == "23:00-07:00"`. Et `test_valeur_manquante_refusee` : un TOML sans `[seuils]` lève `ValueError`.
- [ ] **Step 3:** `pytest tests/test_config.py -v` : FAIL (import).
- [ ] **Step 4:** implémenter `load_config` avec `tomllib`, erreur explicite si une clé manque.
- [ ] **Step 5:** `pytest -q` : PASS.
- [ ] **Step 6:** `ci.yml` : sur `push` et `pull_request` vers `main`, `permissions: contents: read`, checkout épinglé, `pip install -e ".[dev]"`, `pytest -q`, `pip-audit`. Aucun secret. Hash de `actions/checkout` obtenu par `git ls-remote https://github.com/actions/checkout refs/tags/v4*` (dernier tag v4).
- [ ] **Step 7:** `scripts/capture_fixtures.py` : télécharge et enregistre brut dans `tests/fixtures/raw/` (un fichier par URL, plus `index.json` avec statut HTTP et date) :
  - `https://hubeau.eaufrance.fr/api/v2/hydrometrie/observations_tr?code_entite=F652000101&grandeur_hydro=H&size=300&sort=desc`
  - idem pour `F655000101`
  - `https://www.vigicrues.gouv.fr/services/1/InfoVigiCru.jsonld/`
  - `https://www.vigicrues.gouv.fr/services/v1.1/TronEntVigiCru.json/?CdEntVigiCru=7&TypEntVigiCru=7`
  - `https://www.vigicrues.gouv.fr/services/station.json/?CdStationHydro=F655000101`
  - `https://www.vigicrues.gouv.fr/services/previsions.json/?CdStationHydro=F655000101&GrdSerie=H`
  - `https://www.vigicrues.gouv.fr/services/observations.json/?CdStationHydro=F652000101&GrdSerie=H`
  Une URL en échec est notée dans `index.json`, sans arrêter le script.
- [ ] **Step 8:** `capture.yml` : `on: push` sur la branche `capture-fixtures` uniquement, `permissions: contents: write`, lance le script puis commite `tests/fixtures/raw/` sur cette même branche.
- [ ] **Step 9:** commiter, pousser `main`, puis pousser la branche `capture-fixtures` ; attendre le commit du robot (`git fetch origin capture-fixtures`, 5 min max) ; copier les fixtures utiles dans `main` sous `tests/fixtures/`.
- [ ] **Step 10:** lire les réponses Vigicrues : trouver le tronçon qui contient Coulommiers (commune 77131) ou la station de Pommeuse, noter son code dans `config/vcc.toml` (`troncon_code`) et dans `docs/decisions/0005-troncon-vigicrues.md` (code, libellé, fichier source, endpoints retenus pour vigilance et prévision). Si aucun endpoint ne répond depuis GitHub : s'arrêter et le signaler à Mathias.
- [ ] **Step 11:** commit « Socle, configuration et fixtures réelles Hub'Eau / Vigicrues ».

### Task 2: Modèles et client HTTP

**Files:**
- Create: `src/vcc/modeles.py`, `src/vcc/http.py`, `tests/test_http.py`

**Interfaces:**
- Produces:
  - `Mesure(station: str, date_utc: datetime, hauteur_m: float)` (dataclass figée)
  - `Couleur` (Enum ordonnée) : `VERT < JAUNE < ORANGE < ROUGE`
  - `Niveau` (Enum ordonnée) : `VERT < MONTEE < JAUNE < ORANGE < ROUGE`
  - `Prevision(hauteur_m: float, date_utc: datetime)`
  - `get_json(client: httpx.Client, url: str, params: dict | None = None) -> dict | list` ; lève `SourceIndisponible` après 3 échecs.

- [ ] **Step 1: Tests qui échouent** avec `httpx.MockTransport` : `test_reussit_au_troisieme_essai` (deux 503 puis 200, renvoie le JSON) ; `test_echoue_apres_trois_essais` (trois 503, lève `SourceIndisponible`) ; `test_timeout_configure` (le client créé par `nouveau_client()` a un timeout de 10 s) ; `test_niveaux_ordonnes` (`Niveau.MONTEE > Niveau.VERT` et `Niveau.ROUGE > Niveau.ORANGE`). Les attentes de relance sont injectables (`sleep=`) pour que les tests soient instantanés.
- [ ] **Step 2:** `pytest tests/test_http.py -v` : FAIL.
- [ ] **Step 3:** implémenter `nouveau_client() -> httpx.Client` (timeout 10 s, en-tête `User-Agent: VCC (github.com/Mlp536d/VCC)`), `get_json` et les modèles ; régler `httpx` et `httpcore` sur `WARNING` dans `http.py`.
- [ ] **Step 4:** `pytest -q` : PASS.
- [ ] **Step 5:** commit.

### Task 3: Sources et analyse des mesures

**Files:**
- Create: `src/vcc/sources/hubeau.py`, `src/vcc/sources/vigicrues.py`, `src/vcc/analyse.py`
- Test: `tests/test_sources.py`, `tests/test_analyse.py`

**Interfaces:**
- Consumes: `get_json`, `Mesure`, `Couleur`, `Prevision`, `Config`.
- Produces:
  - `parse_hubeau(data: dict) -> list[Mesure]` (mm vers m ici et nulle part ailleurs)
  - `lire_hauteurs(client, code_station: str) -> list[Mesure]`
  - `parse_couleur(data, troncon_code: str) -> Couleur | None` (None si tronçon absent ou couleur inconnue)
  - `parse_prevision(data) -> Prevision | None` (pic : valeur maximale de la série de prévision)
  - `lire_vigilance(client, cfg) -> Couleur | None` et `lire_prevision(client, cfg) -> Prevision | None`
  - `mesures_valides(mesures: list[Mesure], maintenant: datetime, cfg) -> list[Mesure]`
  - `tendance_cm_h(mesures: list[Mesure], fenetre_h: float, mesures_min: int, maintenant: datetime) -> float | None`
  - `montee_active(mesures_amont: list[Mesure], etait_active: bool, maintenant: datetime, cfg) -> bool`

- [ ] **Step 1: Tests qui échouent** (fixtures de Task 1) :
  - `test_parse_hubeau_convertit_mm_en_m` : une observation `resultat_obs = -10.0` donne `hauteur_m == -0.01`.
  - `test_parse_couleur_fixture_reelle` : la fixture InfoVigiCru donne une `Couleur` pour le tronçon configuré.
  - `test_parse_couleur_troncon_absent` : un tronçon inconnu donne `None`.
  - `test_parse_prevision_absente` : une réponse sans série donne `None`.
  - `test_mesure_trop_ancienne_ignoree` : une mesure de 91 min est retirée, une de 89 min est gardée.
  - `test_saut_capteur_ignore` : +51 cm en 15 min retire la mesure fautive ; +49 cm la garde.
  - `test_tendance_pente` : 13 mesures sur 2 h montant de 10 cm/h donnent `10.0` (à 0,1 près).
  - `test_tendance_trop_peu_de_mesures` : 7 mesures sur 2 h donnent `None`.
  - `test_montee_declenche_a_5` : pente 5,0 cm/h sur 2 h avec 8 mesures, `etait_active=False`, donne `True` ; 4,9 donne `False`.
  - `test_montee_reste_active_au_dessus_de_1` : `etait_active=True`, pente 1,2 cm/h sur 3 h, donne `True` ; 0,9 donne `False`.
  - `test_montee_sans_donnees` : liste vide, `etait_active=True`, donne `False`.
- [ ] **Step 2:** `pytest tests/test_sources.py tests/test_analyse.py -v` : FAIL.
- [ ] **Step 3:** implémenter. Tendance = pente par moindres carrés (hauteur en cm contre temps en h) sur les mesures de la fenêtre. Hystérésis : déclenchement sur `montee_fenetre_declenche_h` et `montee_declenche_cm_h`, maintien sur `montee_fenetre_eteint_h` et `montee_eteint_cm_h`. Station de secours utilisée pour Pommeuse si la référence n'a aucune mesure valide.
- [ ] **Step 4:** `pytest -q` : PASS.
- [ ] **Step 5:** commit.

### Task 4: État persistant

**Files:**
- Create: `src/vcc/etat.py`, `tests/test_etat.py`

**Interfaces:**
- Produces: `Etat` (dataclass) : `niveau_annonce: Niveau = VERT`, `derniere_couleur: Couleur | None = None`, `montee_active: bool = False`, `dernier_envoi_utc: datetime | None = None`, `vert_depuis_utc: datetime | None = None`, `derniere_vigicrues_ok_utc: datetime | None = None`, `derniere_donnee_ok_utc: datetime | None = None`, `indispo_signalee: bool = False`. `charger(path: Path) -> Etat` (fichier absent : `Etat()`) ; `sauver(etat: Etat, path: Path) -> None` (JSON, dates ISO UTC).

- [ ] **Step 1: Tests qui échouent** : `test_aller_retour` (sauver puis charger redonne un état égal) ; `test_fichier_absent_donne_etat_initial` ; `test_fichier_corrompu_donne_etat_initial_et_avertit` (log WARNING).
- [ ] **Step 2:** FAIL. **Step 3:** implémenter. **Step 4:** `pytest -q` : PASS. **Step 5:** commit.

### Task 5: Moteur de décision

**Files:**
- Create: `src/vcc/decision.py`, `tests/test_decision.py`

**Interfaces:**
- Consumes: `Etat`, `Niveau`, `Couleur`, `Config`.
- Produces:
  - `niveau_courant(couleur: Couleur | None, montee: bool) -> Niveau` (couleur jaune ou plus prime ; sinon MONTEE si montée ; sinon VERT)
  - `TypeMessage` (Enum) : `CHANGEMENT`, `RAPPEL`, `FIN_MONTEE`, `FIN_ALERTE`, `DONNEES_INDISPONIBLES`
  - `Decision(type: TypeMessage | None, niveau: Niveau, vigicrues_indisponible: bool)`
  - `decider(etat: Etat, couleur: Couleur | None, montee: bool, donnees_ok: bool, maintenant: datetime, cfg) -> tuple[Decision, Etat]` : l'état renvoyé est celui à sauver **si l'envoi réussit**.

Règles, dans cet ordre :
1. Couleur absente : on garde `etat.derniere_couleur` ; `vigicrues_indisponible=True` si `derniere_vigicrues_ok_utc` a plus de 1 h.
2. Aucune donnée valide depuis plus de 1 h et `indispo_signalee` faux : `DONNEES_INDISPONIBLES` (une seule fois ; remis à faux au retour des données).
3. Niveau courant plus haut que l'annoncé : `CHANGEMENT`.
4. Annoncé et courant tous deux jaune ou plus, courant plus bas : `CHANGEMENT`.
5. Annoncé jaune ou plus, courant VERT ou MONTEE : démarrer `vert_depuis_utc` ; `FIN_ALERTE` quand cela dure depuis `fin_alerte_vert_depuis_h` (6 h), niveau annoncé repassé à VERT. Remontée à jaune ou plus pendant l'attente : `vert_depuis_utc` remis à None, sans message.
6. Annoncé MONTEE, courant VERT : `FIN_MONTEE`.
7. Courant jaune ou plus, égal à l'annoncé, dernier envoi il y a 3 h ou plus : `RAPPEL`, sauf entre 23h et 7h (heure de Paris) quand le niveau n'est pas ROUGE.
8. Sinon aucun message.
Écart minimal : si le dernier envoi date de moins de 15 min, aucun message sauf un `CHANGEMENT` vers ROUGE ; l'état n'avance pas, la décision sera reprise au passage suivant.

- [ ] **Step 1: Tests qui échouent** (un test par règle, valeurs de la spec) : `test_premier_lancement_vert_silence` ; `test_vert_vers_montee` ; `test_montee_vers_jaune` ; `test_orange_vers_jaune_message_immediat` ; `test_fin_alerte_apres_6h_exactement` (5 h 59 : rien ; 6 h 00 : FIN_ALERTE) ; `test_remontee_pendant_attente_annule` ; `test_fin_montee` ; `test_rappel_3h` (2 h 59 : rien ; 3 h : RAPPEL) ; `test_pas_de_rappel_la_nuit_sauf_rouge` (orange à 02h00 Paris : rien ; rouge : RAPPEL) ; `test_ecart_15_min_sauf_rouge` ; `test_vigicrues_absente_garde_la_couleur` (jaune puis None pendant 2 h : aucun retour au vert, `vigicrues_indisponible=True`) ; `test_donnees_indisponibles_une_seule_fois`.
- [ ] **Step 2:** FAIL. **Step 3:** implémenter `decider` comme fonction pure. **Step 4:** `pytest -q` : PASS. **Step 5:** commit.

### Task 6: Messages

**Files:**
- Create: `src/vcc/messages.py`, `tests/test_messages.py`

**Interfaces:**
- Consumes: `Decision`, `Mesure`, `Prevision`, `analyse.tendance_cm_h`.
- Produces: `Contexte(pommeuse: list[Mesure], meilleray: list[Mesure], prevision: Prevision | None, maintenant: datetime)` ; `composer(decision: Decision, ctx: Contexte) -> str`.

Copie exacte de la spec (section Messages). Règles de forme : hauteur `f"{h:.2f}"` avec virgule ; tendance sur 1 h : `↗ +N cm/h` si > 1, `↘ -N cm/h` si < -1, `→ stable` sinon, `N` entier arrondi ; heures `14h30` en `Europe/Paris` ; ligne de prévision seulement si `prevision` non None ; ligne « Vigicrues momentanément indisponible » ajoutée si `vigicrues_indisponible` ; dernière ligne « Info indicative, non officielle. ». `DONNEES_INDISPONIBLES` : `⚠️ VIGIE CRUE COULOMMIERS - DONNÉES INDISPONIBLES` / `Plus de mesures depuis plus d'1 h.` / `Consultez vigicrues.gouv.fr` / pied. `FIN_MONTEE` : `🟢 VIGIE CRUE COULOMMIERS - MONTÉE TERMINÉE` / hauteur Meilleray / relevé / pied.

- [ ] **Step 1: Tests qui échouent** : `test_message_orange_identique_a_la_spec` (texte complet attendu, avec les valeurs de l'exemple de la spec plus le pied) ; `test_message_montee_identique_a_la_spec` ; `test_fin_alerte_identique_a_la_spec` ; `test_sans_prevision_pas_de_ligne_pic` ; `test_au_plus_8_lignes` (pour chaque type et chaque niveau) ; `test_aucun_tiret_long` (aucun `\u2013` ni `\u2014` dans aucun message) ; `test_heure_en_heure_de_paris` (14h30 UTC en janvier donne `15h30`).
- [ ] **Step 2:** FAIL. **Step 3:** implémenter. **Step 4:** `pytest -q` : PASS. **Step 5:** commit.

### Task 7: Envoi, battement de coeur et point d'entrée

**Files:**
- Create: `src/vcc/envoi.py`, `src/vcc/__main__.py`, `tests/test_envoi.py`, `tests/test_main.py`

**Interfaces:**
- Consumes: tout ce qui précède.
- Produces:
  - `envoyer_whatsapp(client, telephone: str, cle: str, texte: str) -> bool` (GET `https://api.callmebot.com/whatsapp.php` avec `phone`, `text`, `apikey` en paramètres ; `True` si HTTP 200 ; jamais de log de l'URL ni du corps)
  - `ping(client, url: str | None, echec: bool) -> None` (ajoute `/fail` si `echec` ; ne lève jamais)
  - `main(argv: list[str] | None = None) -> int` : options `--config` (défaut `config/vcc.toml`), `--etat` (défaut `etat/etat.json`), `--dry-run` (affiche le message, n'envoie rien, ne sauve pas l'état), `--test-envoi` (envoie « VCC - test » puis sort).

Enchaînement de `main` : config, état, lectures (chaque source dans son `try`, une source en échec donne None ou une liste vide), analyse, `decider`, `composer`, envoi ; état sauvé seulement si aucun message n'était à envoyer ou si l'envoi a réussi ; ping healthchecks en fin (`echec=True` si l'envoi a échoué ou si toutes les sources sont tombées). Code retour 0, ou 1 si l'envoi a échoué.

- [ ] **Step 1: Tests qui échouent** (transport simulé) : `test_envoi_parametres` (les trois paramètres sont présents, URL correcte) ; `test_envoi_echec_renvoie_false` (HTTP 500) ; `test_ping_fail` (URL suivie de `/fail`) ; `test_ping_sans_url_ne_fait_rien` ; `test_echec_envoi_ne_sauve_pas_etat` (l'état sur disque est inchangé, code retour 1) ; `test_dry_run_n_envoie_rien` ; `test_aucun_secret_dans_les_logs` (`caplog` ne contient ni le numéro, ni sa forme encodée `%2B33`, ni la clé).
- [ ] **Step 2:** FAIL. **Step 3:** implémenter. **Step 4:** `pytest -q` : PASS, puis `python -m vcc --dry-run` avec les fixtures locales via un transport simulé dans `tests/test_main.py`. **Step 5:** commit.

### Task 8: Workflow de veille et mise à jour de la documentation

**Files:**
- Create: `.github/workflows/veille.yml`
- Modify: `README.md`, `docs/mise-en-service.md`, `TABLEAU_DE_BORD.md`, `docs/securite.md`

- [ ] **Step 1:** `veille.yml` :
  - `on:` `workflow_dispatch` (entrée booléenne `test_envoi`) et `schedule: - cron: "7,22,37,52 * * * *"` (filet de sécurité).
  - `concurrency: { group: veille, cancel-in-progress: false }`.
  - un job `veille`, `runs-on: ubuntu-24.04`, `environment: production`, `permissions: contents: write`, `timeout-minutes: 5`.
  - étapes : checkout épinglé de `main` ; récupérer la branche `etat` dans `./etat` (si absente : dossier vide, la branche orpheline sera créée au premier commit) ; masquer la forme encodée du numéro (`::add-mask::`) ; `pip install -e .` ; `python -m vcc` (ou `--test-envoi` si l'entrée est cochée) avec les 3 secrets en variables d'environnement ; si `etat/etat.json` a changé, le commiter sur `etat` en tant que `github-actions[bot]`.
- [ ] **Step 2:** vérifier : `ci.yml` vert sur `main` ; relire `veille.yml` contre `docs/securite.md` (hash, permissions, environment, aucun secret en clair, aucun `echo` de variable sensible).
- [ ] **Step 3:** documentation : `README.md` (état : fonctionnel, commande `--dry-run`) ; `docs/mise-en-service.md` (nom du workflow `veille.yml`, test par l'entrée `test_envoi`) ; `docs/securite.md` (cocher la ligne des workflows) ; `TABLEAU_DE_BORD.md` (phase 3 terminée, phase 4 : actions de Mathias).
- [ ] **Step 4:** `pytest -q` et recherche de tirets longs dans tout le dépôt : rien.
- [ ] **Step 5:** commit « Workflow de veille et documentation de mise en service ».
