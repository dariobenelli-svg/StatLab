#!/bin/bash
# Crea StatLab.app: un'app per Mac che avvia StatLab senza finestra del Terminale.
# Va eseguito una sola volta (e di nuovo solo se sposti la cartella StatLab).
cd "$(dirname "$0")"
DIR="$(pwd)"
echo "Cartella di StatLab: $DIR"

if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3 non trovato. Installalo da https://www.python.org/downloads/"
  read -p "Premi Invio per chiudere"; exit 1
fi

# 1) componenti Python (solo se mancano)
if [ ! -f ".venv/installato.txt" ]; then
  echo "Installo i componenti necessari (qualche minuto)..."
  python3 -m venv .venv && .venv/bin/python -m pip install --upgrade pip && \
  .venv/bin/python -m pip install -r requirements.txt && echo ok > .venv/installato.txt || {
    echo "Installazione non riuscita."; read -p "Premi Invio per chiudere"; exit 1; }
fi
mkdir -p "$HOME/.streamlit"
[ -f "$HOME/.streamlit/credentials.toml" ] || printf '[general]\nemail = ""\n' > "$HOME/.streamlit/credentials.toml"

# 2) script dell'app (AppleScript "stay open": resta nel Dock finché non esci con Cmd+Q)
SCRIPT="$(mktemp -t statlab).applescript"
cat > "$SCRIPT" <<APPLESCRIPT
property statlabDir : "$DIR"
property statlabURL : "http://localhost:8501"

on serverUp()
	try
		do shell script "curl -sf -m 2 http://localhost:8501/_stcore/health"
		return true
	on error
		return false
	end try
end serverUp

on run
	if not serverUp() then
		do shell script "cd " & quoted form of statlabDir & " && (nohup .venv/bin/python -m streamlit run app.py --server.headless true --server.port 8501 > /tmp/statlab.log 2>&1 < /dev/null &)"
		set ready to false
		repeat 120 times
			delay 0.5
			if serverUp() then
				set ready to true
				exit repeat
			end if
		end repeat
		if not ready then
			display dialog "StatLab non è partito. Dettagli nel file /tmp/statlab.log" buttons {"OK"} default button 1 with icon caution
			quit
			return
		end if
	end if
	do shell script "open " & quoted form of statlabURL
end run

on reopen
	if serverUp() then
		do shell script "open " & quoted form of statlabURL
	else
		run
	end if
end reopen

on quit
	try
		do shell script "lsof -ti tcp:8501 -sTCP:LISTEN | xargs kill"
	end try
	continue quit
end quit
APPLESCRIPT

# 3) compilazione dell'app e icona
rm -rf "$DIR/StatLab.app"
if ! osacompile -s -o "$DIR/StatLab.app" "$SCRIPT"; then
  echo "Creazione dell'app non riuscita."; read -p "Premi Invio per chiudere"; exit 1
fi
cp "$DIR/statlab.icns" "$DIR/StatLab.app/Contents/Resources/applet.icns"
touch "$DIR/StatLab.app"
rm -f "$SCRIPT"

echo
echo "Fatto. Ho creato StatLab.app nella cartella di StatLab."
echo "Trascinala nel Dock (o in Applicazioni) e avvia StatLab con un clic."
echo "Per chiudere StatLab: Cmd+Q, oppure clic destro sull'icona nel Dock > Esci."
echo "Nota: se sposti la cartella StatLab, esegui di nuovo questo file."
open -R "$DIR/StatLab.app"
read -p "Premi Invio per chiudere questa finestra"
