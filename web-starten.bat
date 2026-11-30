@echo off
rem Startet die Projektseite lokal. Die 3D-Version braucht einen Webserver, per Doppelklick auf die HTML-Datei laedt sie nicht.
cd /d "%~dp0docs"
start "" http://127.0.0.1:8765/index.html
python -m http.server 8765 --bind 127.0.0.1
