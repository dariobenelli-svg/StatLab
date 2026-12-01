#!/bin/bash
cd "$(dirname "$0")"
if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3 non trovato. Installalo da https://www.python.org/downloads/"
  read -p "Premi Invio per chiudere"; exit 1
fi
mkdir -p "$HOME/.streamlit"
[ -f "$HOME/.streamlit/credentials.toml" ] || printf '[general]\nemail = ""\n' > "$HOME/.streamlit/credentials.toml"
if [ ! -f ".venv/installato.txt" ]; then
  echo "Prima installazione: servono alcuni minuti..."
  python3 -m venv .venv && source .venv/bin/activate && \
  python -m pip install --upgrade pip && python -m pip install -r requirements.txt && \
  echo ok > .venv/installato.txt || { echo "Installazione non riuscita."; read -p "Invio per chiudere"; exit 1; }
else
  source .venv/bin/activate
fi
echo "StatLab si apre nel browser. Per chiuderlo chiudi questa finestra."
python -m streamlit run app.py
