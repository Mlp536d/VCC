"""Tests du script de mise à jour automatique du VPS (deploy/vps/vcc-maj.sh), avec un faux dépôt et des commandes simulées."""

import os
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path("deploy/vps/vcc-maj.sh").resolve()


def sh(*args, cwd=None):
    subprocess.run(args, cwd=cwd, check=True, capture_output=True)


@pytest.fixture
def banc(tmp_path):
    origine = tmp_path / "origine.git"
    sh("git", "init", "-q", "--bare", "-b", "main", str(origine))
    dev = tmp_path / "dev"
    sh("git", "clone", "-q", str(origine), str(dev))
    for k, v in (("user.name", "t"), ("user.email", "t@t")):
        sh("git", "config", k, v, cwd=dev)
    (dev / "a.txt").write_text("v1")
    sh("git", "add", ".", cwd=dev)
    sh("git", "commit", "-qm", "v1", cwd=dev)
    sh("git", "push", "-q", "origin", "HEAD:main", cwd=dev)
    code = tmp_path / "code"
    sh("git", "clone", "-q", "--branch", "main", str(origine), str(code))
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    journal = tmp_path / "appels.log"
    # systemctl simulé : note les appels
    (bin_ / "systemctl").write_text(f'#!/bin/sh\necho "systemctl $*" >> "{journal}"\n')
    # curl simulé : CI selon $FAUX_CI, santé selon le contenu de a.txt (v3 = version cassée)
    (bin_ / "curl").write_text(f'''#!/bin/sh
case "$*" in
  *check-runs*) printf '{{"check_runs":[{{"name":"tests","status":"completed","conclusion":"%s"}}]}}' "$FAUX_CI" ;;
  *api/donnees*) if grep -q v3 "{code}/a.txt"; then printf 503; else printf 200; fi ;;
esac
''')
    for f in bin_.iterdir():
        f.chmod(0o755)
    env = dict(os.environ, PATH=f"{bin_}:{os.environ['PATH']}", VCC_CODE=str(code), VCC_EN_TAB="",
               VCC_SANTE_ESSAIS="2", VCC_SANTE_PAUSE="0", VCC_PIP=str(bin_ / "pip-absent"), FAUX_CI="success",
               VCC_ETAT=str(tmp_path / "etat"))

    def publier(contenu):
        (dev / "a.txt").write_text(contenu)
        sh("git", "commit", "-qam", contenu, cwd=dev)
        sh("git", "push", "-q", "origin", "HEAD:main", cwd=dev)

    def lancer(**kw):
        return subprocess.run(["bash", str(SCRIPT)], env=dict(env, **kw), capture_output=True, text=True)

    def version():
        return (code / "a.txt").read_text()

    def appels():
        return journal.read_text() if journal.exists() else ""

    return publier, lancer, version, appels


def test_rien_de_nouveau_rien_ne_bouge(banc):
    publier, lancer, version, appels = banc
    r = lancer()
    assert r.returncode == 0, r.stderr
    assert version() == "v1" and appels() == ""


def test_nouvelle_version_ci_verte_deployee(banc):
    publier, lancer, version, appels = banc
    publier("v2")
    r = lancer()
    assert r.returncode == 0, r.stderr
    assert version() == "v2" and "restart vcc-tableau.service" in appels()


@pytest.mark.parametrize("ci", ["failure", "neutral", ""])
def test_ci_pas_verte_rien_n_est_deploye(banc, ci):
    publier, lancer, version, appels = banc
    publier("v2")
    r = lancer(FAUX_CI=ci)
    assert r.returncode == 0, r.stderr
    assert version() == "v1" and appels() == ""


def test_version_qui_ne_demarre_pas_retour_arriere(banc):
    publier, lancer, version, appels = banc
    publier("v3")  # le faux contrôle de santé échoue en v3
    r = lancer()
    assert r.returncode == 1
    assert version() == "v1"
    assert appels().count("restart vcc-tableau.service") == 2
    assert "retour" in r.stderr.lower()


def test_version_refusee_pas_reessayee_puis_correctif_deploye(banc):
    publier, lancer, version, appels = banc
    publier("v3")
    assert lancer().returncode == 1
    nb = appels().count("restart")
    r = lancer()  # même version cassée : ignorée, pas de nouveau redémarrage
    assert r.returncode == 0 and appels().count("restart") == nb and version() == "v1"
    publier("v4")  # correctif publié ensuite : déployé
    assert lancer().returncode == 0 and version() == "v4"
