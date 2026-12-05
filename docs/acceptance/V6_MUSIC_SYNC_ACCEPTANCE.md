# Station 7: Ein sichtbares Ereignis auf die laufende Musik abstimmen

**Abgenommen für den laufenden Vorwärtsdurchlauf in Station 7.** Im normalen
Interaktionseditor „Auf Musikschlag warten“ zwischen zwei Lichtaktionen
einfügen. Der fertige Ablauf reagiert auf die tatsächliche Musikposition,
nicht auf eine feste Sekundenpause.

## Kleinste vollständige Variante

- Im vorhandenen Interaktionsablauf zwischen einem Musikstart und der
  sichtbaren Aktion „Auf Musikschlag warten“ mit ganzem Zielschlag und
  zugewiesener Raummusik wählen. Keine rohe Abfragenummer und kein Expertenweg.
- Für den ersten durchgehenden Nachweis einen laufenden, eindeutig
  zugewiesenen MIDI-Spieler in Partiturspur 0 verwenden. Den Zielschlag
  gegen die aufgezeichnete Partitur prüfen und nach Speichern/Öffnen in
  derselben Aktionskarte anzeigen.
- Ab dem bereits erreichten Schlag nicht erneut warten. Wenn die Musik
  endet, gestoppt wird oder der Raum verlassen wird, darf der Ablauf nicht
  hängen. Beim Escape die Wartezeit überspringen, aber denselben notwendigen
  Szenen-Endzustand erreichen; weder Musik noch Ereignis doppelt starten.
- Eine absichtlich endlose oder nie freigegebene Wiederholung, die den
  Zielschlag ausschließt, gesondert nachweisen: Kein stiller Fallback auf
  Sekunden, keine willkürliche Timeout-Zahl und kein endlos gebundener
  Szenenablauf. Erst den beobachteten Native-Pfad bewerten, dann über eine
  nötige Autorenregel entscheiden.

## Beobachtbarer RED/GREEN-Vertrag

Im bestehenden Station-Projekt eine regulär authorierte Lichtaktion in
Control kurz nach Start des Interaktionsablaufs auslösen. Zwei MIDI-Fassungen
mit gleichem Schlag und unterschiedlichen Tempoangaben importieren. Beide
Projekte normal speichern und neu öffnen. Der normale Browserexport jedes
Projekts muss ohne Handänderung in unverändertem ScummVM laufen.

1. Ohne Synchronisierung richtet sich ein Sekundenablauf nach der Uhr,
   sodass bei einer Fassung Lichtwechsel und Zielmarker auseinanderfallen.
2. Mit derselben gespeicherten Schlageinstellung liegt der sichtbare
   Lichtwechsel bei beiden Fassungen auf dem passenden hörbaren Marker.
   Dieselbe Messung muss eine absichtliche Abweichung um einen Schlag
   erkennen. Native Audio- und RGB-Zeit aus demselben Lauf erfassen.
3. Bei bereits passierter Position wird die Aktion sofort erreicht; bei
   vorzeitig beendetem Ton und bei Escape bleibt die Bedienung frei.
   Beide bestehenden Station-Endläufe bleiben erreichbar.

## Quellenbefund, noch kein Wirkungsnachweis

[ScummC, festes Ziel-Commit](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L679-L686)
ordnet die zuerst auflösbare Schreibweise `imPlayerGetParam` dem
Kommando `0x0100` zu. Die spätere gleichnamige Tabellenzeile (0x0113)
zählt nicht als zweite bestätigte Autorenfunktion. [ScummVM 2.9.0,
iMUSE-Dispatch](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/imuse/imuse.cpp)
liefert bei einem fehlenden aktiven Spieler -1 und ruft im Tentacle-Profil
`Player::getParam` auf. [Player im selben Tag](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/imuse/imuse_player.cpp)
führt 7 als Schlagindex und 8 als Tick auf. Das spezielle Verhalten des
Sam-&-Max-Profils nicht als Nachweis verwenden. Die spätere UI- und
Laufzeitprüfung entscheidet, welche Varianten tatsächlich abgedeckt sind.

## Kandidat: nativer Abfragepfad

Der Testweg bindet den Lichtwechsel bei Schlag 15. Die zwei Klangdateien
unterscheiden sich nur in der Tempoangabe; dieselbe Szene wird dafür
normal geöffnet und mit einer anderen Raummusik gespeichert. Der
Kandidat wartet ausschließlich während des aktuellen Vorwärtsdurchlaufs.
Bei erreichter oder überschrittener Position, nicht mehr aktiver Musik
oder Rücksprung wird der Wartepunkt freigegeben. Es gibt keine feste
Sekundenobergrenze und kein Busy-Wait. Ein skippbarer Ablauf führt seinen
normalen notwendigen Endzustand aus, aber überspringt die Abfrage.

Das Ergebnis von `imPlayerGetParam` liegt nicht auf dem SCUMM-Stack.
[Die v6-Opcode-Funktion](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp)
übergibt an die [native Sound-Warteschlange](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/sound.cpp).
Der Export verarbeitet diese vor dem Zugriff auf `VAR_SOUNDRESULT`
ausdrücklich mit `soundKludge([-1])`. Jede noch ausstehende Abfrage gibt
mit `breakScript()` einen Spieltick frei. Das ist zunächst ein
Quell-/Modellbeleg, keine native Abnahme.

## Abnahme auf identischem Browser- und Spielstand

[Chrome](https://github.com/nauen/adventure_studio/actions/runs/47532333842/artifacts/15938860526) hat zwei aus dem bestehenden Station-7-Projekt
erstellte Fassungen gespeichert, frisch geöffnet, Schlag 15 im zweiten
Schritt geprüft und jeweils ohne Handarbeit verlinkt.
[Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47532333842/artifacts/15938334786) spielte genau diese Dateien.

| Tempo | Hörbarer Zielschlag nach Musikbeginn | Lichtwechsel nach dem Ton |
| --- | ---: | ---: |
| 120 BPM | 6,85 s | 0,093 s |
| rund 86 BPM | 9,65 s | 0,101 s |

Der Zielschlag verschob sich um 2,80 s; der Lichtwechsel blieb am Ton.
Escape führte den Zielzustand innerhalb von 0,047 s aus, ohne den
Schlag abzuwarten. Wenn der Schlag schon vorbei oder die Raummusik
bereits beendet war, erschien die Zielaktion nach normaler Eingabelatenz.
Beide bisherigen Spielenden wurden im gleichen schnellen Export erreicht,
eins nach nativem Laden. 24 gezielte Modell-/Exporttests sind grün.

Nicht getrennt in ScummVM provoziert: Stopp oder Rücksprung während
einer gerade aktiven Warteaktion sowie andere MIDI-Player/Abfrageparameter.
Diese Fälle bleiben im Abgleich offen. Kein Nachweis aller iMUSE-Kommandos.
