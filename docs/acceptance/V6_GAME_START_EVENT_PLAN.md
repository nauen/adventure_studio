# Station 7: Ein spielweiter Ablauf beginnt mit einem neuen Spiel

## Gewünschter Autorenablauf

Die Autorenfunktion „Beim Spielstart“ kann eine Alarmbereitschaft oder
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
## Nachweis im normalen Studio und in unverändertem ScummVM

- [Chrome auf Desktop und bei 390 px](https://github.com/nauen/adventure_studio/actions/runs/47828648969/artifacts/16062724331): Die
  Systembereitschaft wurde im normalen Hintergrundwerkzeug angelegt und
  gespeichert. Beim Wiederöffnen auf dem Telefon sind „Spielweit“ und
  „Beim Spielstart“ sichtbar. Projektdatei und reguläres Export-ZIP sind
  gegenüber der Desktop-Fassung bytegleich.
- [Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47829223976/artifacts/16064177044): Die identischen
  Spieldateien starten den Ablauf vor der ersten Bedienaktion, obwohl er
  im Technikgang angelegt ist. Dort erscheint „SYSTEM BEREIT“; nach
  Rückkehr und nach Laden des nativen Spielstands bleibt der Wert 1. Der
  aufgezeichnete Start des globalen Skripts kommt insgesamt einmal vor.
  Beide bisherigen Endläufe und der Kontrollspielstand bleiben erhalten.
- [Kompilierung und Linken](https://github.com/nauen/adventure_studio/actions/runs/47824145357):
  Der globale Ablauf ist im SCUMM-v6-Bootstrap hinter dem Start des
  ersten Raums verknüpft.

Der Nachweis gilt für den Spielstart, nicht für beliebige Ereignisse,
freie Skriptparameter oder die Fortsetzung eines noch laufenden Ablaufs
nach dem Laden.
