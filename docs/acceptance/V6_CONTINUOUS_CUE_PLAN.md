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
