# Station 7: Zwei Musikspuren auf einen Szenenwechsel abstimmen

**Phase 2: Das getrennte Steuern benannter Musikstücke ist abgenommen.**
Bestehende Raummusik, Absenkung, Schleifen und Positionsaktionen bleiben
unverändert. Die Arbeit bündelt 23 zuvor ungeprüfte iMUSE-Einträge im
[ScummC-Abgleich](../scumm-v6-reference/SCUMMC_ABGLEICH.md), zählt sie
nicht als erreicht und baut keine Befehlsliste oder Expertenoberfläche.

## Erster sichtbarer Ablauf

Auf der bestehenden Station-7-Evakuierung ein Grundthema laufen lassen
und am gewählten musikalischen Übergang eine zweite Spur einsetzen,
ohne das Thema neu zu starten. Im normalen Tonbereich dieselbe
Aktion für Start, gezielten Stopp und Sofortlautstärke auf ein
gewähltes Musikstück anwenden. Kein Zugang über eine numerische Sound-ID.
Der vorhandene musikalische Wartepunkt ist das Vergleichsverhalten;
eine echte Markerwarteschlange ist ein gesonderter Pfad und kein
heimlicher Ersatz für das Warten auf eine Position.

Zwei kurze MIDI-Spuren mit unterscheidbaren gehaltenen Tönen erlauben
einen objektiven Stereo-/PCM-Nachweis. Vor dem Auslöser nur Ton A;
danach A und B, wobei A ohne Phasenrücksetzung durchläuft. Gezielter
Stopp und Lautstärkewechsel von B verändern A nicht. Die Optionen
im normalen Studio speichern und bei 430 px wieder öffnen; denselben
Download in stock ScummVM spielen. Mit Escape kein verwaister Ton
und keine spätere ungewollte Auslösung. Beide Station-7-Endläufe
bleiben erreichbar.

## Nachweis im regulären Studio

[Chrome und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48209562115/artifacts/16240019007). Als zusätzliches Musikstück
importiert, in den normalen Aktionen für Start, Pegel und Stopp gewählt
und bei 430 px wieder geöffnet. Die Prüfsummen des gespeicherten Projekts und der gespielten Dateien
stimmen mit dem Chrome-Bericht überein.
Beim Start der Zusatzspur ist die erste weiterhin hörbar. Der Pegelwechsel
senkt nur die Zusatzspur auf etwa 18% der vorher gemessenen Amplitude;
nach dem gezielten Stopp bleibt weniger als 1 % übrig. Der nächste Ton des
ersten Stücks tritt zur ursprünglichen Spielzeit ein. Escape beendet
die Zusatzspur ohne Neustart des Hauptthemas; die Probe erreicht die
Abschlussaktion nach 0.84 s statt fünf Sekunden. Beide bisherigen
Endläufe und der Kontrollspielstand bleiben erhalten. Dies belegt die
bewusst ausgewählten Anweisungen, nicht alle globalen iMUSE-Befehle.

[Getrennter nativer Kurztest](https://github.com/nauen/adventure_studio/actions/runs/48208840277/artifacts/16238218861):
Ein ausdrücklich gewählter Stopp betrifft in diesem Fall dieselbe
Musik wie der spätere normale Raumstart. Nach der Ruhephase stellt
Escape diese Musik in rund 0,79 s wieder her; der vorherige Stopp
wird nicht erneut angewandt. Dieser Zusatzbeleg ist kein eigener
Browser- oder Vollregressionslauf.

## Abgrenzung für die übrigen Funktionen

- Globale und gruppenbezogene Lautstärke, aktiver Wiedergabepegel und
  MIDI-Spurpegel sind verschiedene Ziele. Kombinierte Schalter erst mit
  gezieltem Musik-/Spur-Picker und spielbarer Gegenprobe belegen.
- Panorama, Tempo und Tonhöhe gehören zusammen zur Musikbearbeitung,
  brauchen aber voneinander unabhängige messbare Zeugen.
- Ein MIDI-Marker, eine gebundene Folgeaktion, Abbruch und Zustandsanzeige
  können zusammen geprüft werden. Der DOTT-Warteschlangenpfad und
  Sam-&-Max-Trigger sind nicht bytegleich. Die ScummC-Signatur von
  imClearTrigger passt nicht offensichtlich zum gelesenen Interpreter-Slot;
  zuerst die tatsächliche Compiler-Argumentliste und das DOTT-Laufzeitverhalten
  klären. Keine ungetestete Rohbefehlsoberfläche und kein v7-Export.
- Der temporäre Studioexport nutzt die DOTT-Kennung. Sam-&-Max-Zweige
  sind Quellenkontrast, keine getestete alternative Exportkonfiguration.
