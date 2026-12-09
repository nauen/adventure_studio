# Station 7: Abstand eines gemerkten Raumpunkts als Spielwert

**Phase 2, regulärer Browser-/Spielnachweis offen.** Eine Messung vergleicht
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
