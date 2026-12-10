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

## Ein vorhandenes Projekt mit installierter App öffnen und speichern

Die isoliert installierte App öffnet über den tatsächlich registrierten
Datei-Öffnen-Callback die bereits gespeicherte
[Professor-Projektdatei](https://github.com/nauen/adventure_studio/actions/runs/47278414053/artifacts/15814967904)
und gibt über ihren normalen Speichern-Callback exakt dieselben Bytes zurück.
Die Eingabe enthält Figuren, Rätsel und markierte Sprache. Der Test läuft
mit leerem Arbeitsverzeichnis; Eingabe-SHA-256
`c86abf4e0e96e42264aa39bbb6089ce4b2ab9eaf4684d6194a6198d9ceff490a`.
Wiederholung: `python tests/check_installed_studio_startup.py <Wheel> <Studio-Projekt>`.
Das prüft die tatsächlichen App-Callbacks, nicht Klicks im Browser oder
einen verlinkten SCUMM-Export.

## Paket-App über HTTP starten

Mit `--serve` startet dieselbe Probe den unveränderten App-Moduleinstieg
aus dem Wheel in einem leeren Arbeitsordner. Die App lauscht nur lokal;
die tatsächliche HTTP-Konfiguration bietet Projekt öffnen, speichern und
Spiel exportieren an. Ein bereits laufendes Studio wird nicht als
Nachweis akzeptiert und nicht verändert. Der Zusatz prüft den Startpfad
über HTTP, aber noch keinen gestarteten Browser und keinen nativen Export.

## Installierte Paket-App bis zum nativen Spiel geprüft

[Isolierte Installation, echtes Studio und ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48615266996/artifacts/16438437061):
Ein lokal gebautes Wheel wurde in eine frische virtuelle Umgebung
installiert. App-Modul und Anfangsbeispiel lagen dort, nicht im
Checkout. Der unveränderte Moduleinstieg startete im leeren
Arbeitsverzeichnis. Im normalen Studio wurde Station 7 geöffnet,
bytegleich gespeichert und bei 430 px neu geöffnet. Beide Exporte
waren bytegleich. Stock ScummVM spielte genau dieses Paket über
beide bisherigen Endläufe; der Kontrollspielstand blieb unverändert.

Der Lauf belegt diesen Kandidaten, nicht ein vereinbartes allgemeines
Distributionsziel. Er baut und installiert lokal, veröffentlicht
aber nichts. Die Pflichtabnahmen bleiben offen.

## Was bis 5-SETUP und 5-BUILD weiterhin fehlt

- Vereinbartes Distributionsziel verwenden, nicht allein aus dem
  Vorhandensein des Wheels ein neues offizielles Ziel ableiten.
- Den normalen Installations- und Startpfad auf dem späteren
  Freigabestand und im vereinbarten Distributionsprofil wiederholen.
- Unabhängig vom Entwickler-Checkout dasselbe Projekt und Profil
  zweimal exportieren, Pakete bytegenau vergleichen und außerhalb des
  Studios in unverändertem ScummVM spielen. Bekannte Fehler verständlich
  anzeigen. Kein Release auslösen.
- Bestehende Diagnosewerkzeuge unter Paketinstallation gesondert prüfen:
  einige interne Testhelfer lesen ihre Quelldaten bewusst aus dem
  Checkout. Die Startup-Probe belegt nur den Produkt-App-Einstieg,
  nicht jede dieser Entwicklerproben.

Die Produktabnahmereihenfolge bleibt 2-V6, Phase 3, Phase 4, Phase 5.

## Vorbereitet: konkreten ScummC-Fehler im normalen Export zeigen

Beim Beispiel einer nicht deklarierten Kostümressource zeigte das
Studio bisher nur den fehlgeschlagenen Compileraufruf. Der getrennte
Entwicklungsvorschlag reicht den tatsächlichen ScummC-Fehler mitsamt
Raumdatei und Zeile weiter, ohne temporäre Installationspfade in den
Hinweis aufzunehmen. Der wiederholbare Test lässt die normale
Studio-Exportfunktion einen Compiler mit echter Fehlerausgabe ausführen,
prüft den Hinweis und bestätigt, dass kein unvollständiges Spielpaket
entsteht. Bestehende Erfolgs-, Reproduzierbarkeits- und
Datei-Bestandsschutztests bleiben grün. Noch nicht in `main` und keine
Distribution oder vollständige Browser-Abnahme daraus ableiten.
