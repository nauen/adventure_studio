# Station 7: Aktuelle Raumkoordinaten als Rätselwerte speichern

**Phase 2, native Autorenabnahme offen.** Am Statuspult für ein Rätsel
die X-Position des Roboters und den Y-Anlaufpunkt eines Raumobjekts
messen. Die Werte ändern sich erst beim nächsten Messen, nicht bereits
beim späteren Verschieben. Ein bereits mitgenommener Gegenstand liefert
nicht die Position seiner Trägerfigur. Ist die Quelle nicht im Raum
verfügbar, bleibt der Spielwert unverändert.

- Im regulären Interaktionseditor „Raumposition als Spielwert speichern“
  zweimal verwenden. Figur, Objekt und Achse auswählen; die gespeicherten
  Werte sind normale Variablen oder Wertelistenplätze. Bei 430 px frisch
  öffnen, die beiden Einstellungen prüfen und den normalen Export
  in unverändertem ScummVM spielen.
- Vor und nach derselben Verschiebung die gespeicherten X- und Y-Werte
  getrennt abfragen. Erst eine neue Messung lässt beide Rätselzweige
  wechseln. Beide bisherigen Endläufe und der Kontrollspielstand bleiben.
- [ScummVM](https://github.com/scummvm/scummvm/blob/750f2373fb100efe08c6444e36b68c01387fc307/engines/scumm/object.cpp#L1625-L1655)
  liest Figurenpositionen und native Objekt-Anlaufpunkte; das ist weder
  Bildschirm- noch Mausposition. Der bestehende geordnete Escape-Pfad
  führt ausstehende Bewegung und Messung in derselben Reihenfolge aus.
  Schon ausgeführte Messungen werden dabei nicht wiederholt.
