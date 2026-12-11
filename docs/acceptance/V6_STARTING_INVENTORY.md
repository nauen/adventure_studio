# Gegenstände für ein neues Spiel ins Startinventar legen

Unter **Gegenstände → Startinventar** bestehende Inventargegenstände
wählen und übernehmen. Beim nächsten neu gestarteten Spiel besitzt die
Spielfigur diese Gegenstände bereits. Sie liegen dann nicht zugleich
in ihren Herkunftsräumen. Ohne Auswahl bleibt der bisherige Spielstart
unverändert.

[Im normalen Studio](https://github.com/nauen/adventure_studio/actions/runs/48892711733/artifacts/16577828382)
wurden das Ersatzrelais aus dem Technikgang und das Werkzeug aus dem
Kontrollraum ausgewählt, gespeichert und bei 430 px wieder geöffnet.
Beide Browser exportieren dieselben Bytes. Nach dem Leeren der Auswahl
entstand exakt wieder das bisherige Export-ZIP.

[Unverändertes ScummVM mit genau diesem Export](https://github.com/nauen/adventure_studio/actions/runs/48896125875/artifacts/16580445782)
zeigt beide Gegenstände schon vor der ersten Eingabe und nach dem
Wechsel in den Technikgang im Inventar. Beide ursprünglichen
Raumgrafiken fehlen; das nicht ausgewählte Kühlmittel wird nicht
vergeben. Kein neuer Lauf der Referenz-Enden für den geänderten
Inventarablauf, keine Änderung an vorhandenen Spielständen behauptet.
