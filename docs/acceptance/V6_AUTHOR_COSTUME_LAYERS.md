# Station 7: Zwei unabhängige Kostümebenen gestalten

**Vorbereitung; nicht im normalen Studio abgenommen.** Eine Figur soll
Körper und bewegliches Zubehör getrennt animieren können, statt pro
Kombination ein neues zusammengesetztes PNG zu benötigen. Die Ebenen
gehören in die vorhandene Animationsfolge; keine Rohskripte und kein
zweiter Editor. Eine Animation kann nur eine Ebene ändern, ohne die
andere zurückzusetzen.

## Kleinster sinnvoller Referenzablauf

1. Im vorhandenen Figurenbereich den Piloten am Körper weiterlaufen
   lassen und eine zusätzliche Zeichenebene „Signalarm“ aus eigenen
   Bildern danebenlegen. Ihre Reihenfolge und der Anker sind sichtbar;
   transparente Bildteile lassen die darunterliegende Pose unverändert.
2. Den Ablauf mit einer Geste verbinden, danach die vordere Ebene
   ausblenden, ohne den Körper zu verstecken. Speichern und erneut öffnen.
3. Den aus genau diesem Projekt exportierten Lauf, die Geste und die
   Rückkehr in unverändertem ScummVM beobachten. Beide bisherigen
   Station-7-Enden und der Kontrollspielstand bleiben erhalten.

## Kleinster Modellvertrag

- Die vorhandene Körperfolge bleibt als Standard für alle früheren
  Projekte erhalten. Eine optionale, geordnete Liste benennt die
  Ebenen; die Reihenfolge gilt für Beschreibung, Vorschau und Export.
  Die [native Ebenenmaske](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_cost.c#L387-L453)
  hat 16 Bits. Keine darunterliegende künstliche Mengenbeschränkung.
- Zusätzliche Spuren gehören zu Animation und Blickrichtung. Fehlende
  Spur bedeutet „nicht ändern“, eine ausdrücklich gelöschte Spur
  bedeutet „diese Ebene leeren“. HIDE/SHOW sind native Zustandsbefehle,
  keine Bildnummern. Die Körperfolge kann unverändert bleiben, wenn
  nur eine andere Ebene gesteuert wird.
- Im Code zuerst die bestehenden Frame-/Animierungsmodelle und den
  vorhandenen ScummC-Exporter erweitern. Anlegen, Umbenennen, Entfernen
  und Speichern ändern keine fremden Spuren. Alte JSON- und native
  Exporte bleiben ohne Ebenen bytegleich.
- Die belegte Compilerprobe des [Zweiebenen-Kostüms](https://github.com/nauen/adventure_studio/actions/runs/47691296776/artifacts/16004694545)
  belegt Orientierung und Zeichenreihenfolge im Decoder, ist aber keine
  Abnahme für den künftigen Studio-Writer oder das Gameplay.
