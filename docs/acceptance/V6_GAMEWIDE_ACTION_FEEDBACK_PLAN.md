# Spielweite Reaktion auf nicht belegte Spielaktionen

**Umgesetzt und geprüft (Teilnachweis für 2-V6).** Unter Hintergrundabläufe → Spielweit →
Starten → „Wenn eine Spielaktion keine eigene Reaktion hat“ lässt sich
die Standardantwort für das eigene Spiel gestalten. Beispielsweise kann
ein Spiel einen passenden Hinweis zeigen, statt beim Ziehen an einem
nicht dafür belegten Gegenstand den eingebauten Text zu sprechen.

[ScummC Road][dispatch] wertet erst den konkreten Ablauf der Aktion aus.
Die Studio-Reaktion pro Gegenstand hat im Studio weiterhin Vorrang.
Erst in der [nativen Ersatzbehandlung][default] startet ein ausgewählter
spielweiter Ablauf. Laufen, Aufheben und die eingebaute Behandlung von
Öffnen/Schließen eines tatsächlich öffnungsfähigen Objekts bleiben
bestehen. Der Auslöser unterscheidet zunächst keine einzelnen Verben
oder Zielobjekte. Ohne Auswahl bleibt der bisherige Export unverändert.

## Nachweis im regulären Studio

[Der Browserlauf][browser] belegt Auswahl und Speichern am Desktop sowie
das erneute Öffnen bei 430 px. Beide Spielarchive sind bytegleich:
`ed00283e8847a5bcd0e34e8ff7b16c79b6bba7a96dcee2e837e21aa7af392ab0`.

[Der native Lauf][replay] lädt genau diese Archive. In unverändertem
ScummVM bleibt der Zähler nach der speziellen Objektreaktion bei 0.
Eine unbelegte Aktion im Technikgang erhöht ihn auf 1. Normales
Aufheben, Laufen und die eigene Ansehen-Reaktion im Kontrollraum
lassen ihn unverändert. Erst die unbelegte Aktion im Kontrollraum
erhöht ihn auf 2. Beide bisherigen Station-7-Enden und der
Kontrollspielstand bleiben erhalten. Die eingebaute Behandlung
öffnungsfähiger Objekte bleibt im Code auf demselben Pfad; dafür
enthält dieser Lauf keine separate Spielszene.

[browser]: https://github.com/nauen/adventure_studio/actions/runs/49008715131/artifacts/16631746341
[replay]: https://github.com/nauen/adventure_studio/actions/runs/49011860768/artifacts/16633336725
[dispatch]: https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/examples/road/common.scc#L548-L575
[default]: https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/examples/road/common.scc#L408-L487
