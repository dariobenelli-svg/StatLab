#!/bin/bash
# Avvia StatLab in background e apre il browser (usato dall'icona creata da «Crea icona StatLab (Linux).sh»).
#   statlab-app.sh        avvia StatLab (o apre solo il browser se è già avviato)
#   statlab-app.sh stop   chiude StatLab
DIR="$(cd "$(dirname "$0")/.." && pwd)"
URL="http://localhost:8501"
PIDFILE="${XDG_RUNTIME_DIR:-/tmp}/statlab-$(id -u).pid"
LOG="${XDG_RUNTIME_DIR:-/tmp}/statlab-$(id -u).log"
PY="$DIR/.venv/bin/python"

message() {   # finestra di messaggio se disponibile, altrimenti testo nel terminale
  if command -v zenity >/dev/null 2>&1; then zenity --info --title=StatLab --text="$1" 2>/dev/null
  elif command -v kdialog >/dev/null 2>&1; then kdialog --title StatLab --msgbox "$1" 2>/dev/null
  elif command -v notify-send >/dev/null 2>&1; then notify-send StatLab "$1"
  else echo "$1"; fi
}

server_up() {
  "$PY" -c "import urllib.request,sys; urllib.request.urlopen('$URL/_stcore/health', timeout=2); sys.exit(0)" \
    >/dev/null 2>&1
}

open_browser() {
  if command -v xdg-open >/dev/null 2>&1; then xdg-open "$URL" >/dev/null 2>&1 &
  else echo "Apri nel browser: $URL"; fi
}

if [ "$1" = "stop" ]; then
  if [ -f "$PIDFILE" ] && kill "$(cat "$PIDFILE")" 2>/dev/null; then
    rm -f "$PIDFILE"; message "StatLab è stato chiuso."
  else
    message "StatLab non era in esecuzione."
  fi
  exit 0
fi

if [ ! -x "$PY" ]; then
  message "StatLab non è ancora installato: esegui prima «Crea icona StatLab (Linux).sh» nella cartella $DIR."
  exit 1
fi

if ! server_up; then
  cd "$DIR" || exit 1
  nohup "$PY" -m streamlit run app.py --server.headless true --server.port 8501 > "$LOG" 2>&1 < /dev/null &
  echo $! > "$PIDFILE"
  for _ in $(seq 120); do
    sleep 0.5
    server_up && break
  done
  if ! server_up; then
    message "StatLab non è partito. I dettagli sono nel file $LOG"
    exit 1
  fi
fi
open_browser
