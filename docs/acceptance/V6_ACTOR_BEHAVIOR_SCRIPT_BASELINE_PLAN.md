# Figurenverhalten: Spielregeln an Lauf und Sprache binden

**Erstnachweis einer bisher fehlenden Fähigkeit.** Vorhandene Kostüme,
Laufsteuerung und Dialoge beibehalten. Im normalen Figurenwerkzeug einen
vorhandenen Ablauf als Verhalten beim Laufen oder Sprechen einsetzen,
danach ändern und entfernen können. Kein neuer Skripteditor und keine
weitere Einzelfigur-Pose als Ersatz.

Die [ScummC-Funktionen](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L505-L528)
`setActorWalkScript` und `setActorTalkScript` hinterlegen unterschiedliche
Skriptbindungen. Der [v6-Handler](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L2344-L2371)
speichert sie am ausgewählten Actor. Es sind **keine parallel mitlaufenden
Beobachter**: Beim [Laufen](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/actor.cpp#L919-L942)
übergibt ScummVM Figur, Laufkommando und Winkel **anstelle** der normalen
Animationsentscheidung. Beim [Sprechen und Verstummen](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/actor.cpp#L3522-L3560)
übergibt es Figur und den vorgesehenen Frame **anstelle** der normalen
Sprechanimation. Ein Emitter, der nur einen leeren Ablauf setzt, würde
sichtbar Bewegung oder Mundbilder verschlechtern.

- Vor dem Modell festlegen, wie der vorhandene normale Bewegungs- bzw.
  Sprechpfad im definierten Ablauf sogar bei aktiver Bindung erhalten
  bleibt. Keine Klicks in Spiele ohne gültige Referenz auf falsche Skripte
  umleiten. 0 bedeutet die vorhandene native Standardbehandlung.
- Erster kleiner Lauf: Eine bestehende Figur beim ankommenden Lauf und
  bei einer vorhandenen Dialogzeile je einen sichtbaren Spielwert ändern
  lassen. Normal laufen/stehen, drehen und sprechen wie zuvor. Bindung
  wieder lösen und zeigen, dass der normale Ablauf ohne neue Reaktion
  funktioniert. Nach mobilem Wiederöffnen denselben Export verwenden.
- Native Skriptnummern gehören nicht in die UI. Vor der Umsetzung
  nachweisen, ob die existierenden raumlokalen Abläufe in jedem relevanten
  Raum auflösbar sind; alternativ einen vorhandenen allgemeinen
  Ablaufmechanismus verbinden. Nicht als belegt zählen, nur weil der
  Compiler den Aufruf akzeptiert.

### Kleinstes konkretes Paket und Negativkontrolle

Der Autor verknüpft zwei bereits vorhandene **spielweite** Hintergrundabläufe
mit der Figur: „Beim Laufen“ und „Beim Sprechen“. Damit bleiben die Ziele
nach dem Raumwechsel auflösbar: Die aktuelle Exportfunktion erzeugt für
`RoomCue(scope="game")` ein globales Script, für einen Raumablauf nur ein
LSCR des aktiven Raums. Eine dauerhafte Figurenbindung darf nicht auf die
gleich nummerierte, aber andere lokale Routine nach einem Raumwechsel zeigen.
Autoren wählen einen sichtbaren Ablaufnamen, keine Scriptnummer. Zwei leere
Felder erhalten die bisherige native Behandlung vollständig.

Adapter vor dem neuen Verhalten:
- Laufkommando 1/2: vorhandene Richtung sofort setzen; 1 spielt den
  vorhandenen Lauf-Frame. Kommando 3: vorhandene Drehung und Stand-Frame
  wiederherstellen. Die v6-Engine unterstützt native Animationsumleitung
  auf die aktuell gewählten Lauf-/Stand-Frames in
  [`startAnimActor`](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/actor.cpp#L2690-L2739);
  nicht auf feste Kostümnummern verdrahten und Bewegung nicht mit dem
  nativen Stopp-Befehl unterbrechen.
- Sprache: den vom Interpreter gelieferten Frame normal spielen; erst
  dann den bestehenden Ablauf auslösen. Keine neue Sprachdatei, keine
  Animation als Ersatz für die vorhandene Mundspur.
- Exportbeleg: derselbe mobile Studio-Export ändert beim Lauf bzw. der
  Dialogzeile zwei verschiedene Zustände. Ohne gebundenen Ablauf bleiben
  beide Werte unverändert, aber Figur, normale Animation und Dialog
  funktionieren weiterhin. Der Prüfer muss zumindest einen echten
  Raumwechsel mit einer mobil erneut geöffneten Bindung abdecken.

Der erste Persistenztest benutzt zwei bereits authorierbare spielweite
Abläufe in Station 7 und prüft unabhängig voneinander Speichern, Entfernen
einer Bindung sowie eine ungültige Referenz. Beides sind neue Grundpfade,
kein Nachweis für Varianten. Die ungeladenen nativen Wrapper bleiben bis zur
Browser-/ScummVM-Kette offen.
