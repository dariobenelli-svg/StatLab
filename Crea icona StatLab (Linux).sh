#!/bin/bash
# Aggiunge StatLab al menu delle applicazioni, con la sua icona: poi si avvia con un clic, senza terminale.
# Va eseguito una sola volta (e di nuovo solo se sposti la cartella StatLab):
#     bash "Crea icona StatLab (Linux).sh"
cd "$(dirname "$0")" || exit 1
DIR="$(pwd)"
echo "Cartella di StatLab: $DIR"

if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3 non trovato. Installalo con il gestore dei pacchetti della tua distribuzione"
  echo "(per esempio: sudo apt install python3 python3-venv)."
  exit 1
fi

# 1) componenti Python (solo se mancano)
if [ ! -f ".venv/installato.txt" ]; then
  echo "Installo i componenti necessari (qualche minuto)..."
  if ! python3 -m venv .venv; then
    echo "Non riesco a creare l'ambiente Python. Su Debian e Ubuntu installa prima il pacchetto"
    echo "python3-venv (sudo apt install python3-venv) e riprova."
    rm -rf .venv; exit 1
  fi
  .venv/bin/python -m pip install --upgrade pip && .venv/bin/python -m pip install -r requirements.txt && \
  echo ok > .venv/installato.txt || { echo "Installazione non riuscita."; exit 1; }
fi
mkdir -p "$HOME/.streamlit"
[ -f "$HOME/.streamlit/credentials.toml" ] || printf '[general]\nemail = ""\n' > "$HOME/.streamlit/credentials.toml"
chmod +x "$DIR/linux/statlab-app.sh"

# 2) icona (convertita dall'icona del Mac)
APPS="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
ICONS="${XDG_DATA_HOME:-$HOME/.local/share}/icons"
mkdir -p "$APPS" "$ICONS"
ICON="$ICONS/statlab.png"
if ! .venv/bin/python - "$DIR/statlab.icns" "$ICON" <<'PY'
import sys
from PIL import Image
im = Image.open(sys.argv[1])          # Pillow sceglie da solo la versione più grande dell'icona
im.load()
im.convert("RGBA").resize((256, 256), Image.LANCZOS).save(sys.argv[2])
PY
then
  echo "Attenzione: non sono riuscito a convertire l'icona; uso un'icona generica."
  ICON="applications-science"
fi

# 3) voce del menu delle applicazioni (standard freedesktop: GNOME, KDE, Xfce, Cinnamon...)
q() { printf '"%s"' "$(printf '%s' "$1" | sed -e 's/\\/\\\\\\\\/g' -e 's/"/\\"/g' -e 's/`/\\`/g' -e 's/\$/\\$/g')"; }
EXEC="$(q "$DIR/linux/statlab-app.sh")"
cat > "$APPS/statlab.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Version=1.0
Name=StatLab
GenericName=Statistics and graphs for the lab
Comment=Free, open-source statistics and graphing for the biology lab
Exec=$EXEC
Icon=$ICON
Terminal=false
Categories=Science;Education;
Keywords=statistics;ANOVA;graphs;biology;
StartupNotify=true
Actions=stop;

[Desktop Action stop]
Name=Chiudi StatLab · Quit StatLab
Exec=$EXEC stop
DESKTOP
chmod +x "$APPS/statlab.desktop"
command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database "$APPS" >/dev/null 2>&1

echo
echo "Fatto. StatLab è nel menu delle applicazioni (cerca «StatLab»)."
echo "Un clic lo avvia e apre il browser. Per chiuderlo: clic destro sull'icona > Chiudi StatLab."
echo "Se non compare subito, esci e rientra nella sessione."
echo "Nota: se sposti la cartella StatLab, esegui di nuovo questo file."
