# Eigene Textaktion ausrichten

Unter **Projektübersicht → Eigene Spielaktionen** legt **Linke Kante**
oder **Mitte** fest, welcher Teil des Texts an der gewählten X-Position
liegt. Die normale Vorschau zeigt dieselbe Ausrichtung; alte Projekte
bleiben linksbündig. Wechselt die Aktion im Spiel vorübergehend zu einem
Raumbild, gilt dessen sichtbare Klickfläche. Bei der Rückkehr zur
Textbeschriftung erscheint sie wieder zentriert.

[Nachweis im regulären Studio und in unverändertem ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48862964884/artifacts/16564702185):
Station 7 am Desktop gespeichert und bei 430 px neu geöffnet. Beide Exporte
sind bytegleich (`a1c3dac7fff26860d7732dccf61a770fd98d8cd5d4d2102b587738bab21a6eb3`).
Der Interpreter ignoriert den Klick links neben dem Symbol und akzeptiert
den Klick darin. Das im Spiel geänderte Kürzel x funktioniert mit Text und
Symbol und nach der Rückkehr zum Text; das alte z bleibt inaktiv. Eine
vorübergehend gespeicherte Menüaktion wird nicht versehentlich neu
angelegt, und nach ihrer Rückkehr nutzt der nächste Bildwechsel wieder das
gespeicherte Kürzel. Beide Spielenden und der Kontrollspielstand bleiben
erhalten. Nicht separat nachgewiesen sind eine im Spiel umschaltbare
Textausrichtung oder deren Wiederherstellung aus einem Spielstand.
