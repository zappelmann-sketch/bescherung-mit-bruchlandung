# Drehbuch: Bescherung mit Bruchlandung

Weihnachts-Diorama für den Contest „Ship It Adventure“, Woche 1. Stand: So 29.11.2026, Version 1.

## Idee

**Ein Museums-Diorama erwacht zum Leben.** Der Film beginnt und endet vor dem Schaukasten in einem dunklen Ausstellungsraum. Dazwischen fährt die Kamera in die Miniaturwelt hinein und erzählt die Geschichte auf Augenhöhe der Figuren. Der Rahmen bleibt so immer erkennbar, die Aufgabe ist erfüllt, und der Übergang von „Modell“ zu „lebendig“ ist der Wow-Moment.

**Bewegungsstil:** Umgebung, Licht, Schnee und Materialien sind realistisch. Die Figuren bewegen sich wie fein gearbeitete, bewegliche Modellfiguren mit Gelenken, ungefähr im Stil eines hochwertigen Stop-Motion-Films. Das passt zum Diorama und ist in drei Tagen sauber machbar. Weich animierte Menschen mit Fell- und Stoffsimulation wären es nicht.

## Eckdaten

| | |
|---|---|
| Länge | etwa 62 s, 1488 Frames bei 24 fps |
| Format | 1920 × 1080, H.264 MP4 für Discord |
| Engine | Bewegtbild in EEVEE oder Cycles mit wenigen Samples, je nach Messung, Ziel unter 20 s pro Frame. Standbilder in Cycles. |
| Ton | nur Geräusche (CC0 oder CC-BY, Quellen werden notiert), gemischt mit ffmpeg |
| Mond | 03.12.2026, 04:00 MEZ: 30,7 % beleuchtet, heller Rand unten links, Richtung OSO |

## Szenenfolge

| # | Zeit | Frames | Einstellung | Handlung | Ton |
|---|------|--------|-------------|----------|-----|
| 1 | 0:00–0:05 | 1–120 | **Vitrine, Totale.** Langsame Fahrt vom Messingschild über die Sockelkante ins Diorama. | Stiller Ausstellungsraum, im Schaukasten fällt leise Schnee. | Raumstille, leises Uhrticken, das in Winterwind übergeht |
| 2 | 0:05–0:11 | 121–264 | **Über den Dächern.** Tiefe Kamera zwischen den Schornsteinen, Blick nach oben. | Das Gespann zieht vor Polarlicht und Mond vorbei. | Schlittenglöckchen, Wind |
| 3 | 0:11–0:15 | 265–360 | **Der Muffel.** Halbnah von der Seite der Flak. | Der grüne Muffel kurbelt die Flak herum und grinst. | Kurbelratschen, Grummeln |
| 3b | 0:15–0:17 | 361–420 | **Durchs Ringvisier.** Blick durch das Fadenkreuz. | Das Gespann wandert ins Fadenkreuz. | Herzschlag-Tick |
| 4 | 0:17–0:19 | 421–468 | **Schuss.** Die Kamera folgt dem Schneeball. | Doppel-Plopp, zwei Schneebälle steigen auf. | Plopp-Plopp, Pfeifen |
| 5 | 0:19–0:23 | 469–552 | **Treffer, Zeitlupe.** Nah am Schlitten. | Schneeflocken-Explosion statt Feuer, die Mütze fliegt, der Schlitten trudelt. | dumpfer Puff, Glöckchen klirren |
| 6 | 0:23–0:27 | 553–648 | **Absturz.** Weit von schräg vorne. | Der Schlitten kracht aufs Dach der Stube, Schnee rutscht ab. Der Weihnachtsmann wird herauskatapultiert und taucht kopfüber mit dem Sack in den Schornstein. | Krachen, Schneerutsch, „Hoppla“-Glöckchen |
| 7 | 0:27–0:31 | 649–744 | **Kaminschacht im Schnitt.** Puppenhaus-Ansicht. | Er rumpelt den Schacht hinunter, eine Rußwolke, dann plumpst er in die Stube. | Rumpeln, Plumps |
| 8 | 0:31–0:39 | 745–936 | **Die Stube.** Frontal in den Puppenhaus-Schnitt. | Er rappelt sich auf, klopft den Ruß ab und legt die Geschenke unter den Baum. An der Wand hängt der Kalender mit dem roten Kreis um den 02.12. | Knistern im Kamin, Papierrascheln |
| 9 | 0:39–0:43 | 937–1032 | **Zurück in den Kamin.** Nah am Kamin. | Er steigt hinein, die Stiefel strampeln und verschwinden nach oben. | Schaben, Ächzen |
| 10 | 0:43–0:51 | 1033–1224 | **Pannenhilfe.** Straßenhöhe vor dem Haus. | Die gelbe Elfen-Pannenhilfe (Kennzeichen LOTSE 1) fährt mit Rundumleuchte vor. Elfen in Warnwesten reparieren den Schlitten auf dem Dach, der Weihnachtsmann steigt aus dem Schornstein zu. | Schlittenkufen, Hämmern, Ratsche |
| 11 | 0:51–0:55 | 1225–1320 | **Abflug.** Weit, mit dem Mond im Bild. | Das Gespann hebt ab und fliegt am Mond vorbei. | Glöckchen, die anschwellen |
| 11b | 0:55–0:57 | 1321–1368 | **Karma.** Nah am Muffel. | Ein Schneebrett rutscht vom Baum und landet auf dem Muffel. | Flump |
| 12 | 0:57–1:02 | 1369–1488 | **Zurück zur Vitrine.** Rückfahrt aus dem Diorama zur Totale mit Schild. | Alles steht wieder still wie ein Modell. Einblendung: „Jetzt bist du dran: Flak im Browser“ | Wind geht in Raumstille über |

## Animatic und Storyboard

- **Animatic** [animatic_v1.blend](animatic_v1.blend): 14 Kameras mit Schnittmarken in der Timeline (`CAM_01_Vitrine` bis `CAM_12_Rueckfahrt`) und die erste Flugbahn des Gespanns bis zum Dach und zurück in die Luft. In Blender mit Numpad 0 durch die Kamera schauen und die Timeline abspielen, dann springen die Schnitte automatisch.
- **Storyboard** [storyboard-v1.png](storyboard-v1.png): ein Bild pro Einstellung. Neu erzeugen mit `konzept/storyboard_render.py`.
- **Kniff Kulisse → Welt:** In den Vitrinen-Einstellungen 1 und 12 sieht man die gebogene Himmelskulisse. Sobald die Kamera ins Diorama taucht (ab Frame 121), werden Kulisse und Rahmen ausgeblendet. Dann liegt derselbe Nachthimmel als Rundum-Himmel um die Szene, nur für Kamerastrahlen sichtbar, sodass sich die Beleuchtung nicht ändert. Die Miniatur wird so zur echten Welt, und beim Rückflug ist wieder der Schaukasten da.
- **Renderzeit-Messung:** Cycles mit 24 Samples bei 40 % Auflösung braucht etwa 6 s pro Frame. Full HD in Cycles wäre für 1488 Frames zu langsam, deshalb wird vor dem finalen Render EEVEE getestet.

## Easter Eggs

| Easter Egg | Wo |
|---|---|
| Papierschiffchen mit rot-weißer Boje im zugefrorenen Teich | Film und Browser |
| Wandkalender, 02.12. rot eingekreist | Film (Szene 8) und Browser |
| Kennzeichen „LOTSE 1“ an der Pannenhilfe | Film (Szene 10) und Browser |
| Mond treffen → kurz Vollmond, dann zurück zur echten Sichel | nur Browser |
| Konami-Code ↑↑↓↓←→←→BA → die Flak verschießt Geschenke | nur Browser |

## Was gebaut wird

Alles wird selbst modelliert. Realistische Texturen kommen von Poly Haven (CC0) oder entstehen prozedural. Die Meshes bleiben browsertauglich und lassen sich als glTF exportieren.

1. **Umgebung:** Gelände mit Schneetextur, Wald (mehrere Tannentypen), acht Häuser mit Varianten, Laternen, Dorfbaum, Teich
2. **Stubenhaus im Schnitt:** begehbarer Schornsteinschacht, Kamin mit Glut, Baum mit Schmuck, Geschenke, Sessel, Teppich, Wandkalender
3. **Gespann:** Schlitten mit Kufen und Schnitzwerk, vier Rentiere mit Gelenken für einen Galopp-Zyklus, Geschenkesack
4. **Figuren mit einfachen Rigs:** Weihnachtsmann, grüner Muffel, zwei bis drei Elfen in Warnwesten
5. **Flak:** Lafette, drehbarer Turm, Doppelrohr, Ringvisier mit Fadenkreuz, Sandsäcke
6. **Elfen-Pannenhilfe:** gelbes Kufenfahrzeug mit Kran, Rundumleuchte und Kennzeichen LOTSE 1
7. **Effekte:** Schneeflocken-Explosion, Schneeballspur, Rußwolke, Schneefall, Dachlawine
8. **Vitrine:** Sockel, Schild, Himmelskulisse, Museumsraum

## Zeitplan bis zur Abgabe

| Tag | Ziel |
|---|---|
| So 29.11. | Drehbuch, Animatic mit Kameras und Schnitten, Modellieren starten |
| Mo 30.11. | Modelle und Texturen: Umgebung, Häuser, Stube, Flak, Gespann, Figuren |
| Di 01.12. | Animation, Effekte, Testrenders. Nachts der finale Render. |
| Mi 02.12. | Schnitt und Ton. Browser-Version mit Flak-Spiel. Kostenaufstellung, GitHub Pages, Discord-Post. **Abgabe bis 23:59.** |
