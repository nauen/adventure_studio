# Hintergrundabläufe ohne feste Anzahl wiederholen

„Bis zum Stopp wiederholen“ steht bei den normalen Einstellungen für
Hintergrundabläufe. Bestehende Projekte behalten ihre festen Durchläufe.
Der nächste Durchlauf beginnt erst in einem weiteren Skript-Update;
andere native Skripte und Eingaben bleiben deshalb bedienbar, auch
wenn ein Durchlauf keine Warteaktion enthält. Es gibt keinen
künstlichen maximalen Zähler für diese Betriebsart.

Vorhandene „Ablauf nur fortsetzen, wenn“-Schritte beenden den laufenden
Aufruf regulär, wenn die Bedingung nicht mehr stimmt. Expliziter Stopp
führt wie bisher die Aktionen „Beim Stoppen“ aus; der bedingte Abschluss
führt sie nicht aus. Weil kein letzter fester Durchlauf existiert, wird
„Danach an einen Ablauf übergeben“ nur mit fester Durchlaufzahl
unterstützt. Die echten Sprungweiten im
kompilierten nativen Skript werden wie bei festen Schleifen geprüft.

## Abnahmeplan

- Das neue Feld im regulären Studio an einem Station-7-Ablauf wählen,
  speichern und bei 430 px wieder öffnen. Die vorläufige feste Anzahl
  wird nicht benutzt. Desktop/Handy exportieren bytegleich.
- Unverändertes ScummVM: mindestens vier Durchläufe, während weitere
  Spielaktionen reagieren. Eine normale Interaktion ändert die
  Ablaufbedingung, die Wiederholung endet ohne Stoppaktion. Bei einem
  neuen Start beendet der ausdrückliche Stopp den Ablauf; die
  Aufräumaktion läuft einmal. Nach beiden Endarten bleibt der gemerkte
  letzte Spielwert unverändert.
- Derselbe Spiel-Export besteht beide bestehenden Enden und den
  Kontrollspielstand. Der Pinned-Compiler muss die tatsächlichen
  Vor-/Rücksprünge in den darstellbaren 16-Bit-Bereich schreiben.

## Nachweis im regulären Studio

[Der Browser- und ScummVM-Lauf](https://github.com/nauen/adventure_studio/actions/runs/48644243196/artifacts/16454618487) bestätigt
„Bis zum Stopp wiederholen“ nach Speichern und frischer Wiederöffnung bei
430 px. Beide normalen Exporte sind bytegleich (SHA-256
`89a4df8cd79c0289ebef8740e6b42af7c3aa162f84a7afd307314c360fe3de8f`).
In Station 7 laufen mindestens vier Durchläufe, während das Statuspult
bedienbar bleibt. Die geänderte Spielbedingung beendet den ersten Lauf
ohne Aufräumaktion; beim Neustart beendet der ausdrückliche Stopp den
zweiten Lauf und räumt genau einmal auf. Beide gemerkten Endwerte,
beide Spielenden und der Kontrollspielstand bleiben erhalten. Die
formale Pflichtabnahme 2-V6 bleibt offen.
