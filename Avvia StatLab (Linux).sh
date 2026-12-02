#!/bin/bash
# Avvia StatLab da una finestra di terminale (per chiuderlo: chiudi la finestra o premi Ctrl+C).
# Per avviarlo invece con un'icona dal menu delle applicazioni usa «Crea icona StatLab (Linux).sh».
cd "$(dirname "$0")" || exit 1
if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3 non trovato. Installalo con il gestore dei pacchetti della tua distribuzione"
  echo "(per esempio: sudo apt install python3 python3-venv)."
  read -r -p "Premi Invio per chiudere"; exit 1
fi
mkdir -p "$HOME/.streamlit"
[ -f "$HOME/.streamlit/credentials.toml" ] || printf '[general]\nemail = ""\n' > "$HOME/.streamlit/credentials.toml"
if [ ! -f ".venv/installato.txt" ]; then
  echo "Prima installazione: servono alcuni minuti..."
  if ! python3 -m venv .venv; then
    echo "Non riesco a creare l'ambiente Python. Su Debian e Ubuntu installa prima il pacchetto"
    echo "python3-venv (sudo apt install python3-venv) e riprova."
    rm -rf .venv; read -r -p "Premi Invio per chiudere"; exit 1
  fi
  .venv/bin/python -m pip install --upgrade pip && .venv/bin/python -m pip install -r requirements.txt && \
  echo ok > .venv/installato.txt || { echo "Installazione non riuscita."; read -r -p "Premi Invio per chiudere"; exit 1; }
fi
echo "StatLab si apre nel browser. Per chiuderlo chiudi questa finestra."
exec .venv/bin/python -m streamlit run app.py
