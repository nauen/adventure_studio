# Station 7: vorhandene Animations-, Musik- und Endaktionen

**Nachweispaket für den ScummC-Abgleich, keine neue Studio-Funktion.**
Das [bereits regulär gespeicherte und verlinkte Projekt](https://github.com/nauen/adventure_studio/actions/runs/47315222918/artifacts/15831971024)
enthält den ursprünglichen Evakuierungsablauf. Der
[Nachweisprüfer](../../scripts/check_station_native_cue_evidence.py)
vergleicht den Chrome-Download und beide SCUMM-Spieldateien anhand der
Hashwerte. Zusätzlich vergleicht er das native Modell im ZIP mit dem
gespeicherten Projekt und die Szenenschritte mit dem beobachteten Spiel.

| ScummC v6 | Vorhandener Studiopfad | Beobachtung im verlinkten Spiel | Nicht automatisch belegt |
| --- | --- | --- | --- |
| `animateActor` | Native Interaktionsabläufe → Actor animieren; Figur und benannte Costume-Animation wählen. | Die Pilotin zeigt die Geste und kehrt zur Standpose zurück; normal und mit Escape. | Andere eingebaute Animationsnummern und unabhängige Kontextvarianten. |
| `startMusic` | Native Interaktionsabläufe → Musik starten; die Musik des Raums verwenden. | Im Evakuierungsablauf sind Hinweiston und anschließende MIDI-Phase getrennt hörbar. | Beliebige Ressourcen außerhalb der gewählten Raummusik. |
| `stopMusic` | Native Interaktionsabläufe → Musik stoppen. | Normal und mit Escape kehrt die Szene nach der hörbaren Musik zur Grundlautstärke zurück. | Einzelbeobachtung des Start-Stop-Übergangs in anderen Szenenkontexten. |
| `shutdown` | Native Interaktionsabläufe → Spiel beenden als letzter Schritt. | Der sichtbare Start der Rettungskapsel und der Abschlussbildschirm führen bei beiden geprüften Endläufen zu Exit 0. | Andere Aufrufkontexte und zusätzliche Endvarianten. |

Der **separate** Effektstopp `stopSound` steht zwar im exportierten
Ablauf, aber die Audioübergänge beweisen noch nicht isoliert, dass derselbe
laufende Effekt ohne Start einer Musik und vor seinem natürlichen Ende
gestoppt wird. Dafür passt als nächster kleiner Spieltest ein
startbarer Schleifen- oder langer Probeton mit eigener Stop-Aktion;
vorher/nachher dieselbe native Sound-ID prüfen.

Der [vorbereitete Stop-Vertrag](../../tests/station_native_sound_stop_contract.py)
verwendet den bereits vorhandenen Ton im Fensterpanel. Ziehen startet den
Ton, Schließen soll genau diese Sound-ID stoppen, Ziehen am Lukenpanel
zeigt weiterhin den gemessenen Status. Eine Kontrollwiedergabe ohne Stop
misst das natürliche Ende. Der reguläre Stop muss mindestens eine Sekunde
früher liegen; anschließend muss derselbe Ton wieder startbar sein.
Das Modell und die erwartete ScummC-Quelle sind schon am archivierten
Projekt geprüft, Chrome-Rundlauf und Spielbeobachtung sind als isolierte Treiber vorbereitet und noch nicht gelaufen.
