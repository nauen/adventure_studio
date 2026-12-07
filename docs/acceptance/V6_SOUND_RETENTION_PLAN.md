# Station 7: Einen vorbereiteten Ton bis zum Einsatz im Speicher halten

Beim Inszenieren kann ein Autor einen zugewiesenen Sampler für eine
bevorstehende Szene vorladen und im Speicher halten. Ein anderer
Ablauf darf den Speicher später wieder für anderes freigeben. Die
Bedienung gehört zu denselben Soundaktionen wie Start, Stopp und Vorladen.

| Gewählte Aktion | Native Bedeutung |
| --- | --- |
| Sound im Speicher halten | `lockSound` schützt die Ressource vor Verdrängung, spielt sie aber nicht ab. |
| Sound-Speicherschutz aufheben | `unlockSound` hebt den Schutz auf, beendet aber keine Wiedergabe. |
| Sound für Speicherfreigabe vormerken | `nukeSound` setzt den höchsten Verdrängungszähler, löscht aber noch nichts. |

Kein Expertenbereich und keine Art, manuell Ressourcennummern zu
schreiben. Der normale Raumton ist der Bezugspunkt. Die Optionen
sind keine Lautstärke- oder Wiedergabesteuerung.

## Gezielte Abnahme

1. Im normalen Studio ein hörbares Prüfsignal und zwei stumme
   Testressourcen im Technikgang zuweisen. Die stummen Quellen werden
   nur vorgeladen; sie sind zwei getrennte Speicherschübe. Die
   Testressourcen für die Abnahme sind je 600.000 PCM-Bytes groß,
   innerhalb des vorhandenen VOC-Projektlimits, keine künstliche
   Produktgrenze. Compiler-Zuordnung und tatsächliche native
   Ressourcengröße vor dem Lauf prüfen.
2. Das Prüfsignal vorladen, im Speicher halten und zur Verdrängung
   vormerken, dabei nicht abspielen. Beim ersten Speicherschub muss
   die unveränderte ScummVM-Ressourcenspur eine Verdrängung belegen,
   jedoch nicht für das geschützte Signal. Denselben Lauf ohne
   Speicherschutz als Gegenprobe nutzen.
3. Den Schutz aufheben. Das Signal darf dadurch noch nicht entladen
   werden. Beim zweiten Speicherschub (dieselbe bestehende
   Stock-Konfiguration, keine erzwungene Debugger-Löschung) darf
   das vorgemerkte Signal verdrängt werden. Ein späterer normaler
   Start muss es erneut laden und hörbar wiedergeben.
4. Normale Speicherung und erneutes Öffnen am Telefon, denselben
   Export in ScummVM, Original-Endläufe unverändert. Laufende Töne
   nicht als Gegenprobe heranziehen: Die Laufzeit schützt sie auch
   ohne explizite Sperre.

[Stock v6 schaltet die Sperrflags oder setzt den Zähler](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L1800-L1857).
[Die Verdrängung schließt gesperrte oder verwendete Ressourcen aus](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/resource.cpp#L1079-L1123).
[Die unveränderte Standardvariante ohne neue Costumes und 16-Bit-Farben verwendet 550.000 Bytes als obere Schwelle](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/scumm.cpp#L1512-L1526).
Die Schwelle ist eine Eigenschaft des geprüften Interpreters, kein
Editorlimit. Falls dieser konkrete Renderer andere Schwellen benutzt,
erst den tatsächlichen Pfad prüfen und nicht ersatzweise „erfolgreich“
aus einer Tonwiedergabe ableiten.

[Kompilierprobe](https://github.com/nauen/adventure_studio/actions/runs/47852906394/artifacts/16074052312):
Die beiden unterschiedlichen PCM-Quellen mit je 600.000 Bytes kommen
vollständig und jeweils einmal im verlinkten SCUMM-v6-Export vor. Damit
steht die Testgrundlage, aber eine tatsächliche Verdrängung, die
Autorenaktionen und ihre Effekte in ScummVM sind noch nicht abgenommen.

[Stock-Allocator-Probe](https://github.com/nauen/adventure_studio/actions/runs/47859257339/artifacts/16078000970)
mit Exporten aus den regulären Editorfunktionen: Beide Druckwellen
belegen je 600.042 native Bytes. Ohne Sperre wird Signal 3 in der
ersten Welle verdrängt. Mit Sperre bleibt es erhalten, wird beim
Aufheben nicht sofort entladen und wird erst in der zweiten Welle
verdrängt. Beide bleiben bis zum späteren Start stumm; dann wird
das Signal neu geladen und ist hörbar. Die exportierten Spiel-JSONs
unterscheiden sich genau um eine Sperraktion. Diese Probe ist kein
Browser- oder Gesamtspielnachweis. Diese erste Probe isoliert die
Verdrängungsreihenfolge durch Vormerken nicht.

## Nachweis im regulären Studio

[Chrome Desktop und Handy](https://github.com/nauen/adventure_studio/actions/runs/47859795310/artifacts/16079106158) speichern und exportieren das
geschützte Projekt bytegleich. Die Desktop-Kontrolle unterscheidet
sich ausschließlich durch das Fehlen der Sperre.
[Stock ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47863699139/artifacts/16078459489) spielt genau diese Exporte, bestätigt
beide Speicherschübe und beide bisherigen Endläufe. Der
Kontrollspielstand blieb unverändert.

[Separate Stock-Gegenprobe fürs Vormerken](https://github.com/nauen/adventure_studio/actions/runs/47864808720/artifacts/16080302720): Bei derselben
600.042-Byte-Druckwelle ändert nur die Vormerkaktion die Reihenfolge.
Ohne sie wird Ton 1 vor Ton 4 verdrängt, mit ihr Ton 4 vor Ton 1.
Kein Ton wird schon beim Vormerken entladen oder abgespielt.
