# Phase 5: Studio ohne ausgecheckte Beispieldateien starten

**Vorbereitung für 5-SETUP; keine Abnahme oder Veröffentlichung.**
Beim geprüften Stand nach #854 findet ein gebautes Python-Wheel
beim App-Start die Datei `examples/mini_story_chain.json` nicht.
Die reproduzierbare Probe entpackt das Wheel, wechselt in einen leeren
Arbeitsordner und ruft dort den normalen Studio-App-Einstieg auf. Der
Import kommt nachweislich aus dem entpackten Wheel und bricht am
fehlenden Beispiel ab. Der weiterhin dokumentierte Entwicklungsstart
mit Checkout ist davon zu unterscheiden.

Der kleinste Kandidat legt das unveränderte Anfangsbeispiel als
Paketdaten ab und öffnet es aus dem App-Paket. Eine Entwicklerprüfung
vergleicht die weiterhin separat zugängliche Beispieldatei bytegenau,
damit sie nicht vom gebündelten Anfangsprojekt abweicht. Die gleiche
isolierte Probe initialisiert die normale Gradio-App danach erfolgreich,
einschließlich der Bedienung zum Öffnen eines Studio-Projekts.
Eine Kopie der Beispieldatei in einen globalen Installationsordner oder
ein zufälliger Zugriff auf das Arbeitsverzeichnis sind nicht nötig.

## Was bis 5-SETUP und 5-BUILD weiterhin fehlt

- Vereinbartes Distributionsziel verwenden, nicht allein aus dem
  Vorhandensein des Wheels ein neues offizielles Ziel ableiten.
- In einer frischen Umgebung den normalen Installations- und Startpfad
  einschließlich festgelegter ScummC-Toolchain durchlaufen. Ein echtes
  Referenzprojekt als normale Datei öffnen und exportieren.
- Unabhängig vom Entwickler-Checkout dasselbe Projekt und Profil
  zweimal exportieren, Pakete bytegenau vergleichen und außerhalb des
  Studios in unverändertem ScummVM spielen. Bekannte Fehler verständlich
  anzeigen. Kein Release auslösen.
- Bestehende Diagnosewerkzeuge unter Paketinstallation gesondert prüfen:
  einige interne Testhelfer lesen ihre Quelldaten bewusst aus dem
  Checkout. Die Startup-Probe belegt nur den Produkt-App-Einstieg,
  nicht jede dieser Entwicklerproben.

Die Produktabnahmereihenfolge bleibt 2-V6, Phase 3, Phase 4, Phase 5.
