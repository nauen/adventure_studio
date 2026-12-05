# Zwei Inventarregeln am gleichen Objekt bearbeiten

Beim Öffnen eines gemeinsamen Studio-Projekts werden Raum, Ziel, Quelle,
Antwort und Inventarübersicht zusammen veröffentlicht. Der Wechsel der Quelle
zeigt die gespeicherte Antwort aus dem bereits geladenen Formular. Ein Wechsel
per Maus oder Tastatur braucht keine separate Serveranfrage. Das Speichern und
Ändern einer Regel aktualisiert nicht die unbeteiligten Aktionsfelder.

## Abnahme

- [Chrome, ohne gebundenen Erfolgsablauf](https://github.com/nauen/adventure_studio/actions/runs/47564917229/artifacts/15951871879):
  Zwei Inventargegenstände lösen am selben Ziel unterschiedliche Antworten
  aus. Nur der zweite Gegenstand wird verbraucht. Nach Wiederöffnen zeigen
  Maus und Tastatur die jeweils richtige Antwort. Das Entfernen der zweiten
  Regel ergibt bytegenau wieder die Ausgangsdatei mit der ersten Regel.
- [Chrome, zwei gebundene Erfolgsabläufe](https://github.com/nauen/adventure_studio/actions/runs/47564917229/artifacts/15951886709):
  Die Antworten bleiben nach Wiederöffnen getrennt. Nur der zweite
  Gegenstand wird verbraucht; seine zwei Sekunden Wartezeit und die
  eine Sekunde des ersten Ablaufs bleiben unverändert zugeordnet.
  Ohne weitere Änderung erneut gespeichert, ist die Projektdatei bytegleich.
- Modelltests bestätigen den bestehenden nativen Export mit zwei getrennten
  Regeln. Der Editor-Fix ändert weder das Projektformat noch den Compiler.
  Für diese Reparatur wurde kein neuer vollständiger ScummVM-Durchlauf
  als Produktabnahme gezählt.
