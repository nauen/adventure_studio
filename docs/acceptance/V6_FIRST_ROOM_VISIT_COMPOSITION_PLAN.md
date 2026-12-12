# Einmalige Raumankunft mit vorhandenen Autorenwerkzeugen

**Nachweisvorbereitung, keine neue Funktion und keine Abnahme.** Für eine
Einführung beim ersten Raumwechsel, ohne Wiederholung beim Hin- und
Zurückgehen, im vorhandenen Hintergrundablauf **Beim Betreten** wählen.

1. „Ablauf nur fortsetzen, wenn“: Spielwert `ServiceBesucht` = 0.
2. Denselben Spielwert auf 1 setzen, **vor** der sichtbaren Aktion.
3. Eine Raummeldung anzeigen. In einem zweiten Ablauf ohne die Bedingung
   eine kurze unabhängige Reaktion für jede Ankunft auslösen.

Der Modell-/Quelltest nutzt dieselben Bearbeitungsfunktionen wie das
Studio und belegt Persistenz, native Raum-Entry-Bindung sowie die Reihenfolge
Wert prüfen → Besuch merken → Raummeldung. Der bereits nachgewiesene
bedingte Stopp im wiederholten Ablauf ist ein anderer Test; dafür kein neues
Steuerelement bauen.

Noch offen: im Station-7-Editor bei 1440 anlegen, bei 430 erneut öffnen
und beide Exporte vergleichen. Den identischen Export in unverändertem
ScummVM spielen. Beim ersten Eintritt erscheint die Einführung, beim
zweiten nur die gewöhnliche Reaktion. Beim Laden eines Spielstands vor dem
ersten Eintritt ist der Weg erneut offen; beim Laden nach dem ersten
Besuch und erneutem Betreten bleibt er geschlossen. Laden selbst ist
hier ausdrücklich kein neuer Autorenauslöser. Ein neues Spiel muss den
Spielwert wieder bei 0 starten. Wenn diese Kombination funktioniert, den
bestehenden Grundweg nachweisen statt einen weiteren Schalter einzuführen.
