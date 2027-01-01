@echo off
rem Vigie Crue Coulommiers - tableau de bord local
rem Double-cliquer pour lancer. Fermer cette fenetre (ou Ctrl+C) pour arreter.
setlocal
cd /d "%~dp0"
title Vigie Crue Coulommiers

set "PY="
call :essayer py -3
if not defined PY call :essayer python
if not defined PY call :essayer "%USERPROFILE%\miniconda3\python.exe"
if not defined PY (
  echo Python 3.12 ou plus est introuvable sur ce PC.
  echo Installez-le avec la commande : winget install Python.Python.3.12
  echo puis relancez lancer.bat.
  pause
  exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
  echo Premiere installation : creation de l environnement Python...
  %PY% -m venv .venv || goto erreur
  ".venv\Scripts\python.exe" -m pip install -q --upgrade pip || goto erreur
  ".venv\Scripts\python.exe" -m pip install -q -e . || goto erreur
)

rem Complete l installation si une dependance manque (mise a jour du projet)
".venv\Scripts\python.exe" -c "import httpx, tzdata" >nul 2>&1 || (
  echo Mise a jour des dependances...
  ".venv\Scripts\python.exe" -m pip install -q -e . || goto erreur
)

echo Demarrage du tableau de bord sur http://127.0.0.1:8000/ ...
".venv\Scripts\python.exe" -m vcc.tableau
pause
exit /b 0

:essayer
%* -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 12) else 1)" >nul 2>&1 && set "PY=%*"
exit /b 0

:erreur
echo Installation impossible : verifiez la connexion internet puis relancez.
echo Pour repartir de zero, supprimez le dossier .venv.
pause
exit /b 1
