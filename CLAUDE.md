# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Projektstand

Vorproduktion abgeschlossen. Als Nächstes folgt die Modellierung.

- Vorschlag (Blockout): [konzept/vorschlag-v1.png](konzept/vorschlag-v1.png), vom User abgesegnet
- **Drehbuch:** [konzept/drehbuch.md](konzept/drehbuch.md), maßgeblich für Szenenfolge, Timing, Assets und Zeitplan
- Animatic: `konzept/animatic_v1.blend` mit 14 Kameras und Schnittmarken
- Storyboard: [konzept/storyboard-v1.png](konzept/storyboard-v1.png)
- **Alles wird selbst modelliert**, Sketchfab und andere Fremdmodelle sind ausgeschlossen. Texturen und HDRIs kommen nur von Poly Haven (CC0) oder entstehen prozedural.
- Bei visuellen Schritten zuerst einen gerenderten Zwischenstand zeigen und in Fragerunden planen, dann bauen.

Der User diktiert per Spracheingabe, deshalb können Begriffe verhört sein: „3GS“ bedeutet Three.js, „Superpower Skills“ meint das Superpowers-Plugin (Brainstorming und Planungs-Skills). Dieses Plugin ist in dieser Umgebung nicht installiert.

## Worum es geht

Beitrag zum Discord-Community-Contest **„Ship It Adventure“** (Advent 2026). Regeln, Termine, Punkte und Pflichtteile der Abgabe stehen in [abgabe/README.md](abgabe/README.md). Der Original-Fahrplan liegt dort als Bild. Die wichtigsten Termine: Woche 1 endet am **Mi 02.12.2026 um 23:59**, Woche 4 endet schon am Dienstag.

Pflicht in jedem Post: das Ergebnis (Bild, Video, Datei oder Link) **und** ein KI-Nachweis (Chat-Link oder Screenshot). Fehlt eins, zählt die Abgabe nicht.

## Abgabe-Unterlagen (`abgabe/`)

Jede Woche hat einen eigenen Ordner, zum Beispiel `abgabe/01-diorama/`:

- `prompts.md`: **Jeden neuen Prompt des Users im Wortlaut anhängen.** Er dient als Beleg zum KI-Nachweis.
- `ki-nachweis/`: Screenshots der Sitzung
- `ergebnis/`: finale Bilder, Video und Link
- `README.md`: Checkliste und Status

**Kostenaufstellung zur Abgabe:** Verbrauchte Tokens dieses Projekts, nach API-Preisen gerechnet und dem Abo des Users gegenübergestellt. Das Ergebnis kommt auf die GitHub-Pages-Projektseite. Das Projekt läuft vollständig in einer einzigen Claude-Code-Sitzung. Quelle sind die Sitzungsprotokolle unter `~/.claude/projects/e--Projekt-Ship-it-Adventure/*.jsonl`, die Felder stehen in `message.usage`: `input_tokens`, `output_tokens`, `cache_creation_input_tokens`, `cache_read_input_tokens`. Einträge per Message-ID deduplizieren, weil Streaming-Teile mehrfach protokolliert sein können. Subagent-Protokolle mitzählen. Die Preise vor der Rechnung über den Skill `claude-api` prüfen, nicht aus dem Gedächtnis nehmen. Kostenpflichtige Generatoren (z. B. Blender-MCP `generate_3d`) gesondert aufführen.

## Woche 1: Diorama „Bescherung mit Bruchlandung“

**Geschichte**, animiert:

1. Ein Weihnachtsmann-Gespann fliegt über ein verschneites Dorf mit Wald.
2. Ein grüner Muffel trifft es mit einer Schneeball-Flak, die ein Ringvisier mit Fadenkreuz hat.
3. Statt Feuer stiebt eine Schneeflocken-Wolke nach hinten weg.
4. Der Schlitten kracht auf ein Dach. Der Weihnachtsmann fällt kopfüber mit dem Sack durch den Schornstein in die geschmückte Stube und legt die Geschenke ab.
5. Er klettert durch den Kamin wieder hinaus.
6. Der Elfen-Pannendienst repariert den Schlitten.
7. Danach wird es interaktiv: Der Betrachter bedient die Flak selbst. Das ist ein Nice-to-have.

**Festgelegt:**

- **Blender** für Modelle, Licht und Rendering. Look **realistisch, kein Comic-Stil**. „Low-Poly“ heißt hier sparsame, browsertaugliche Meshes mit realistischen PBR-Texturen, kein stilisierter Low-Poly-Look.
- Alle Modelle werden selbst gebaut. Texturen und HDRIs kommen nur von Poly Haven (CC0). Die Meshes sollen sich später als glTF in einer **Three.js**-Browserversion wiederverwenden lassen.
- **Nachtszene** mit Sternen, dezentem Polarlicht im Norden und Mond passend zur Abgabenacht (siehe unten).
- Diorama-Darstellung wie im Vorschlag [konzept/vorschlag-v1.png](konzept/vorschlag-v1.png): **Museumsvitrine mit Glashaube** und Messingprofilen (seit der Überarbeitung vom 30.11., vorher ohne Haube), Nussbaum-Unterschrank mit gut lesbarem Messingschild (Garamond, schwarze Gravur auf hellem Messing), Ausstellungsraum mit Parkett und Wand drumherum, hufeisenförmige Himmelskulisse (±105°), Stubenhaus im Puppenhaus-Schnitt, damit die Kamin-Szene im selben Rahmen sichtbar ist.
- Mond vergrößert, etwa viermal die echte Winkelgröße („Fotografen-Mond“). Phase, Sichellage und Richtung bleiben exakt.
- **Eigene Figuren:** ein grüner, zotteliger Weihnachtsmuffel in eigener Gestalt, keine Nachbildung des Film-Grinchs, und eine gelbe „Elfen-Pannenhilfe“ ohne ADAC-Name und -Logo.
- **Priorität:** zuerst die Blender-Animation (etwa 45 bis 60 s) als sichere Abgabe. Danach, wenn Zeit bleibt, der Flak-Spielmodus in Three.js.
- **Easter Eggs**, alle eingeplant:
  1. Papierschiffchen mit rot-weißer Boje im zugefrorenen Teich, eine Anspielung auf die Contest-Grafik
  2. Wandkalender in der Stube, der 02.12. ist rot eingekreist
  3. Kennzeichen „LOTSE 1“ an der Elfen-Pannenhilfe, eine Anspielung auf den Zähl-Bot des Contests
  4. Browser: Wer den Mond trifft, macht ihn kurz zum Vollmond, danach springt er auf die berechnete Sichel zurück
  5. Browser: Der Konami-Code (↑↑↓↓←→←→BA) lässt die Flak Geschenkpakete statt Schneebälle verschießen
- **Ton:** nur Geräusche (Schuss, Treffer, Aufprall, Kamin-Rumpeln, Winterwind) aus freien Quellen, keine Musik. Lizenz jedes Sounds notieren.
- **Repo:** `zappelmann-sketch/bescherung-mit-bruchlandung` auf GitHub, seit 30.11.2026 **öffentlich**, GitHub Pages läuft aus `main:/docs` (https://zappelmann-sketch.github.io/bescherung-mit-bruchlandung/). Jeder Push auf `main` ist damit sofort öffentlich. Commits nur mit der anonymen Adresse `235797375+zappelmann-sketch@users.noreply.github.com` (lokal in der Git-Konfiguration gesetzt), nie mit der privaten E-Mail. `gh` ist angemeldet.

**Mond zur Abgabenacht** (berechnet mit PyEphem, Standort Mitte Deutschlands 51.16 N / 10.45 E):

- Um 02.12., 23:59 MEZ steht der Mond 18° unter dem Horizont. Er geht am 03.12. gegen 02:00 MEZ auf.
- In der Szene gilt deshalb der 03.12., 04:00 MEZ: abnehmender Mond, 30,7 % beleuchtet, Azimut 121° (OSO), Höhe 16,6°.
- Der helle Rand liegt 144° gegen den Uhrzeigersinn von „oben“ (Zenit), also **unten links**.
- Letztes Viertel war am 01.12. um 06:09 UTC, Neumond ist am 09.12.
- Die Höhe ist im Diorama künstlerisch angehoben, damit der Mond über der Baumgrenze steht. Phase, Sichellage und Himmelsrichtung stimmen.

## Produktion (Woche 1)

Alles ist reproduzierbar per Skript. `B` steht für `"C:/Program Files/Blender Foundation/Blender 5.2/blender.exe"`, `BPY` für `"C:/Program Files/Blender Foundation/Blender 5.2/5.2/python/bin/python.exe"` (Blenders Python mit numpy).

| Schritt | Befehl |
|---|---|
| Szene bauen | `B -b --factory-startup --python-exit-code 1 -P produktion/build.py -- --root E:/Projekt-Ship-it-Adventure` → `produktion/diorama.blend` |
| Testbild | wie oben plus `--render produktion/test/x.png --samples 48 --res 50 [--view x,y,z,zx,zy,zz,lens] [--nosave]` |
| Standbilder | `B -b produktion/diorama.blend -P produktion/standbild.py -- --out produktion/test --res 50 name:frame [name:frame:x,y,z,tx,ty,tz,lens]` (setzt EEVEE selbst; die .blend ist mit Cycles gespeichert) |
| Storyboard | `B -b produktion/diorama.blend -P konzept/storyboard_render.py -- --outdir produktion/storyboard` |
| Film rendern | `B -b produktion/diorama.blend -P produktion/render_film.py -- --out produktion/frames_final --res 100 --samples 64` (EEVEE, 40 Samples, ca. 5 s pro Frame auf der GTX 1080; das Skript schaltet Museumslampen außerhalb der Vitrinen-Einstellungen ab und rechnet Nadelschatten ohne Transparenz, sonst 50 s pro Frame) |
| Geräusche | `BPY -I produktion/ton/sounddesign.py` → `produktion/ton/geraeusche.wav` (alles synthetisiert) |
| Film + Ton | `ffmpeg -framerate 24 -i produktion/frames_final/f_%04d.png -i produktion/ton/geraeusche.wav -map 0:v -map 1:a -c:v libx264 -preset slow -crf 18 -pix_fmt yuv420p -c:a aac -b:a 192k -t 62 -movflags +faststart abgabe/01-diorama/ergebnis/bescherung-mit-bruchlandung.mp4`; Web-Fassung daraus mit CRF 23 nach `docs/video/`, Discord-Fassung 720p zweipassig mit `-b:v 1080k` (unter 10 MB) |
| Web-Export | `B -b produktion/diorama.blend -P produktion/export_web.py` → `docs/modelle/diorama.glb`, `docs/modelle/story.bin` + `story.json` (abgetastete Bewegung aller Objekte, Frames 121 bis 1368), `docs/textur/` |
| Kosten | `python produktion/kosten.py [--abo-name ... --abo-preis ...]` → `docs/kosten.json`, `abgabe/01-diorama/kosten.md` |
| Browsertest | `python produktion/webtest.py <ordner> "http://127.0.0.1:8765/diorama.html?test"` (Flak, Easter Eggs) und `produktion/webtest_story.py` (Geschichte, Ehrenrunde, Ausstieg); Edge headless, `?test` gibt `window.__dio` frei, braucht das Paket `websocket-client` |
| Chat-Protokoll | `python produktion/protokoll.py` → `docs/protokoll.html` |

Aufbau von `produktion/lib/`:

- `layout.py`: Positionen und Höhenfunktion `H(x, y)`. Muss zu den Kameras passen.
- `werkzeug.py`: bmesh-Bausteine, Box-UVs, Fasen, PBR-Materialien, Metaballs, Gelenke, Text als Mesh.
- `materialien.py`: alle Materialien, auch Tarnfleck, Fell, Schnee und den Mond-Shader.
- Modelle: `welt.py`, `dorf.py`, `wald.py`, `stube.py`, `flak.py`, `pannenhilfe.py`, `gespann.py`, `figuren.py`.
- `animation.py`: Timeline mit 1488 Frames, die Schnitte stehen in `CUTS`. Die Figuren werden pro Frame gebacken, dazu kommen Partikel und Kameras.

Web: `docs/` wird als GitHub-Pages-Quelle genutzt, mit `index.html` (Projektseite), `diorama.html` + `js/diorama.js` (Three.js 0.170 über das CDN jsdelivr) und `protokoll.html`. Lokal testen mit `web-starten.bat` (startet `python -m http.server 8765` in `docs/` und öffnet den Browser). Per Doppelklick als Datei geöffnet lädt die 3D-Version nicht, die Seiten zeigen dann einen Hinweis. Ein headless Edge mit DevTools-Protokoll wartet nicht zuverlässig auf das Laden, `--virtual-time-budget` reicht dafür nicht.

## Blender-Pipeline

- Blender 5.2.3 LTS: `C:/Program Files/Blender Foundation/Blender 5.2/blender.exe`. Gerendert wird mit Cycles auf CUDA mit der GTX 1080; die Quadro K620 ist nur für die Anzeige.
- Headless rendern, ohne MCP:
  ```
  "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup --python-exit-code 1 -P konzept/vorschlag_v1.py -- --root "E:/Projekt-Ship-it-Adventure" --out konzept/entwurf/test.png --samples 24 --res 40 --blend 0 --exposure 0.6
  ```
  Weitere Optionen: `--cam mond` für eine Teleaufnahme des Mondes zur Phasenkontrolle, `--blend 1` speichert `konzept/vorschlag_v1.blend`.
- **Blender-MCP, live:** Gearbeitet wird live, der User schaut im Viewport zu.
  - Das Addon `blender_mcp` ist im Benutzerordner von Blender 5.2 installiert und dauerhaft aktiviert. Dafür lief `uvx mcp-for-blender install-addon --addons-dir "%APPDATA%/Blender Foundation/Blender/5.2/scripts/addons"`. Der Befehl bricht am Ende mit einem `UnicodeEncodeError` ab, die Installation ist trotzdem durch.
  - `uvx` liegt unter `%LOCALAPPDATA%/Packages/PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0/LocalCache/local-packages/Python313/Scripts/uvx.exe` und steht nicht im PATH.
  - Zum Verbinden klickt der User in Blender in der Seitenleiste „MCP for Blender“ auf „Connect to MCP server“.
  - Große Builds weiterhin per Headless-Skript, damit sie reproduzierbar bleiben.
  - Poly Haven ist über die Szenen-Eigenschaft `scene.blendermcp_use_polyhaven = True` eingeschaltet. Die Einstellung gilt pro Datei und muss in neuen .blend-Dateien erneut gesetzt werden. Sketchfab bleibt aus, der User hat keinen Account.
- Erkenntnisse aus Blender 5.2:
  - `Material.use_nodes` und `World.use_nodes` sind veraltet, funktionieren aber noch.
  - Bei Solidify vertauschen sich Innen- und Außenmaterial unerwartet. Für Kulissen deshalb getrennte Meshes bauen.
  - Der Mond bekommt eine eigene Sonnenlampe mit Light Linking. Als Receiver und als **Blocker** ist dafür nur der Mond eingetragen, sonst verschattet das Gelände die unter dem Horizont stehende Sonne. Alle anderen Lampen schließen den Mond per `link_state = "EXCLUDE"` aus.

## Stand nach der Überarbeitung (30.11.2026)

Der User fand die erste Fassung schwach. Seine Kritik im Wortlaut steht in `abgabe/01-diorama/prompts.md` (Nr. 10 bis 17). Daraus folgt für alle weiteren Arbeiten:

- Der Treffer muss sichtbar sein, das Gespann ganz im Bild (`CAM_05_Treffer` steht weit weg, Schnitt bei Frame 453).
- Nichts darf durch Wände ragen: Der Kaminschacht ist 0,94 m breit, der Weihnachtsmann wird im Schacht leicht gestaucht, das Gespann liegt waagerecht über dem First.
- Figuren brauchen Volumen statt dünner Glieder. Der Muffel hat echtes Haar-Fell (`figuren.add_fur`), ein Grinsen mit Zähnen und Hörnchen.
- Tannen: Äste als Streifen mit ausgestanzten Nadeln (`materialien.needles`, UV u quer, v in Nadelreihen) und Schneepolster als flache Ikosphären. Zwei Detailstufen, volle nur im Vordergrund.
- Feuer ist orangerot (Emission niedrig halten, sonst macht AgX es weiß).
- Kamerasichtachsen von Tannen freihalten (Hindernisliste in `build.py`).
- Karma-Schnee: Klumpen fallen, zerplatzen in Partikel, ein Haufen wächst, der Muffel sackt zusammen.
- `taskkill` auf `blender.exe` trifft auch ein offenes Blender des Users. Hintergrund-Render gezielt beenden.

## Stand nach der zweiten Überarbeitung (30.11.2026, Prompt Nr. 18)

Der User hat klargestellt: **Ziel ist das Diorama im Browser, der Film ist Nebensache.** Die ganze Geschichte muss in der Web-Vitrine ablaufen.

- **Flugschleife:** `layout.FLIGHT_LOOP` ist eine geschlossene Bahn gegen den Uhrzeigersinn, vollständig vor der Kulisse. Film und Browser nutzen dieselbe Bahn (`loop_pose`, Ausrichtung entlang der Sehne, höchstens 10° Schräglage). Der Film fliegt A → H (Treffer), der Abflug mündet bei `S_E = 27` wieder ein. Nichts darf die Himmelskulisse durchstoßen.
- **Browser:** `diorama.js` spielt `story.bin` ab (`applyStory`), danach fliegt das Gespann eine Ehrenrunde zurück zum Anfang. Im Flak-Modus kreist es, ein Treffer blendet in die Absturzbahn der Geschichte über (`applyTeamPose` nimmt Weihnachtsmann und Sack mit). Esc oder Rechtsklick führt aus dem Flak-Modus zurück, die Steuerung steht unten links.
- **Sechs Rentiere** (`gespann.REINDEER_POS`).
- **Figuren:** Metaball-Radien sind Einflussradien, die sichtbare Fläche liegt bei etwa 60 %. Gürtel und Besätze deshalb per `figuren._girth` am fertigen Mesh ausmessen.
- **Polarlicht** ist eine eigene Textur (`konzept/tex/polarlicht_v1.exr`, `docs/textur/polarlicht.jpg`) und bewegt sich im Shader. Die Wellenzahlen stehen in `welt.AURORA_WAVES` und identisch in `diorama.js`.
- Punktlampen dicht an glatten Flächen spiegeln sich in EEVEE als heller Kreis: `specular_factor = 0` setzen.
- Die Browsertests beenden Edge mit `taskkill /F /T /PID`. Ein bloßes `terminate()` lässt die Kindprozesse weiterlaufen, dann spielt die Seite unsichtbar weiter Ton ab und bremst den Render. Nach Tests prüfen, dass kein `msedge.exe` mit `--headless` übrig ist.
