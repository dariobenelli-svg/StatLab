@echo off
title StatLab
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
  echo.
  echo Python non trovato.
  echo Installa Python 3.11 o successivo da https://www.python.org/downloads/
  echo e durante l'installazione spunta "Add python.exe to PATH".
  echo.
  pause
  exit /b 1
)
if not exist "%USERPROFILE%\.streamlit\credentials.toml" (
  mkdir "%USERPROFILE%\.streamlit" 2>nul
  > "%USERPROFILE%\.streamlit\credentials.toml" echo [general]
  >> "%USERPROFILE%\.streamlit\credentials.toml" echo email = ""
)
if not exist ".venv\installato.txt" (
  echo.
  echo Prima installazione: scarico i componenti necessari, servono alcuni minuti...
  echo.
  python -m venv .venv
  call ".venv\Scripts\activate.bat"
  python -m pip install --upgrade pip
  python -m pip install -r requirements.txt
  if errorlevel 1 (
    echo.
    echo Installazione non riuscita. Controlla la connessione e riprova.
    pause
    exit /b 1
  )
  echo ok > ".venv\installato.txt"
) else (
  call ".venv\Scripts\activate.bat"
)
echo.
echo StatLab si apre nel browser. Per chiuderlo chiudi questa finestra.
echo.
python -m streamlit run app.py
pause
