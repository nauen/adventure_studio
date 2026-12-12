# Spielweite Reaktion auf nicht belegte Spielaktionen

**Vorbereitung (2-V6).** Unter Hintergrundabläufe → Spielweit →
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

Der Nachweis stellt die Auswahl am Desktop an und öffnet sie bei 430 px
wieder. Aus dem bytegleichen Export muss ScummVM am Statuspult 0, nach
einer Objektreaktion weiterhin 0, nach einer unbelegten Aktion 1,
nach Raumwechsel und normalem Aufheben weiterhin 1 und nach einer
unbelegten Aktion im anderen Raum 2 anzeigen. Beide bisherigen
Stationsenden und der Kontrollspielstand bleiben Regression.

[dispatch]: https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/examples/road/common.scc#L548-L575
[default]: https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/examples/road/common.scc#L408-L487
