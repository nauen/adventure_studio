# Station 7: Ein spielweiter Ablauf beginnt mit einem neuen Spiel

## Gewünschter Autorenablauf

Die Autorenfunktion „Beim Spielstart“ soll eine Alarmbereitschaft oder
einen Spieltimer auslösen, ohne dass Spieler zuerst einen bestimmten
Gegenstand anklicken. Im normalen Hintergrundwerkzeug einen bestehenden
spielweiten Ablauf wählen und „Beim Spielstart“ als Startart einstellen.
Er beginnt einmal im neuen Spiel, auch wenn er einem anderen Raum als
dem Startbildschirm zugeordnet ist. Ein Raumwechsel löst ihn nicht
nochmals aus. Eine andere Umgebung oder ein Expertenmodus ist nicht nötig.

Die vorhandene Form für „Durch eine Interaktion“ und „Beim Betreten“
bleibt nutzbar und das alte Projektformat ohne Startoption unverändert.
Raumlokale Skripte besitzen beim allgemeinen Spielstart keinen gültigen
raumübergreifenden Empfänger. Ein Ablauf kann nicht zugleich automatisch
beim Spielstart und beim Betreten ausgelöst werden. Ein regulärer
manueller Start bleibt bewusst als eigene Interaktion möglich.

## Kleine, getrennte Nachweise

- Station 7 im vorhandenen Studio öffnen. Von Control aus startet der in
  Service gespeicherte Ablauf bereits vor einer Bedienaktion. Auf dem
  ersten Eintritt in Service muss der Befund nach der Wartezeit verfügbar
  sein. Zurück und erneut hinein darf die Zählung nicht erneut erhöhen.
- Spielstand aus dem normalen Export laden und nachsehen, ob der
  erreichte Befund erhalten bleibt; ein neues Spiel ist die positive
  Gegenprobe. Ursprüngliche Endläufe und Kontrollspielstand bewahren.
- Unveränderte Studio-Datei im Browser bei Desktop- und Telefonbreite
  öffnen. Regulären Export direkt in Stock ScummVM spielen. Einen kurzen
  Linktest separat nutzen, um Startcode und native globale Ressource zu
  prüfen, nicht als Ersatz für den Spielpfad.

Der vorhandene native Einstieg ist
[ScummC-Beispiel common.scc nach Start des ersten Raums](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/examples/road/common.scc#L1004-L1014).
Diesen bestehenden Einstieg mit dem bereits vorhandenen globalen
Ablauf verknüpfen, nicht die Raum-ENCD erneut verwenden. Das Spiel muss
ohne experimentelle Engine oder raw Scripts startbar bleiben.
Plan und fehlender Service-/Bootstrap-Vertrag, keine Abnahme.
