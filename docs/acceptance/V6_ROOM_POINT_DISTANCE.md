# Station 7: Abstand eines gemerkten Raumpunkts als Spielwert

**Phase 2, dieser Autorenablauf ist abgenommen.** Eine Messung vergleicht
X und Y eines zuvor gemerkten Punkts mit einem festen Ort im aktuellen Raum.
Der Autor wählt die gespeicherten X-/Y-Spielwerte und das Ziel für den
Abstand im normalen Interaktionseditor. ScummVM v6 misst die größere
Abweichung der beiden Achsen, nicht die diagonale Luftlinie. Liegt der
gemerkte Punkt außerhalb des Raums, bleibt der letzte Abstand erhalten.

Ein einzelner im Browser angelegter und bei 430 px wieder geöffneter
Messschritt soll dieselbe Statusanzeige zunächst exakt bei Abstand 40,
dann bei 55 umschalten. Ein negatives X muss 55 stehen lassen. Escape
während des Wartepunkts soll die abschließende neue Messung 40 ausführen.
Beide bestehenden Station-7-Enden und den Kontrollspielstand bewahren.

## Nachweis im regulären Studio

[Browserexport und ScummVM-Berichte](https://github.com/nauen/adventure_studio/actions/runs/48198760406/artifacts/16236910074).
Der einzige Unterschied zur Ausgangsdatei ist der im Interaktionseditor
angehängte Messschritt am Statuspult. Der bei 430 px wieder geöffnete
Export und die in ScummVM gespielten Dateien haben dieselben Prüfsummen.
Je eine Messung mit größerer horizontaler bzw. vertikaler Differenz ergibt
40 bzw. 55. Negatives X erhält 55; Escape während der Vier-Sekunden-Pause
führt nach 0,781 s zur Abschlussmessung 40. Beide bisherigen Endläufe und
der Kontrollspielstand sind unverändert.
