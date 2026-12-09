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
- Erster kleiner Lauf: Eine bestehende Figur beim Beginn einer Bewegung und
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
- Stock v6 ruft [beim Lauf](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/actor.cpp#L635-L646)
  Kommando 1 auf, auch bei einer Richtungsänderung. Das normale Ende
  benutzt den [Stand-Frame direkt](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/actor.cpp#L948-L965),
  nicht einen Ankunfts-Callback. UI daher „Beim Laufen“, nicht „Bei Ankunft“.
  Vorgesehenen Lauf-Frame über die v6-Umleitung 57 wiedergeben.
- Nicht einfach `setActorDirection` im Lauf-Callback einsetzen: Der Befehl
  ruft [`turnToDirection`](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L2354-L2361)
  auf; das ersetzt das Bewegungsbitfeld. Der native Sofortwechsel mit
  `animateActor(Figur, 248 + alteRichtung)` löscht nur das Drehbit und
  setzt die jeweilige Hauptrichtung. Die [Richtungstabelle](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/util.cpp#L39-L58)
  liefert W=0, O=1, S=2, N=3. Das ist zunächst ein plausibler
  Vier-Richtungs-Adapter, kein Nachweis für explizit erzwungene Boxwinkel.
  Im unveränderten Interpreter um eine Ecke und erneut zur Gegenrichtung
  laufen lassen; das Ende muss den Standard-Stand-Frame behalten.
  Für unentdeckte Abhängigkeiten keinen funktionierenden Autorenschritt
  durch eine frei erfundene Sperre ersetzen.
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

### Anschluss nach der Sprech-Abnahme

Sprechverhalten ist bereits im normalen Figureneditor abgenommen
([#796](https://github.com/nauen/adventure_studio/pull/796)). Es ist die
Negativkontrolle für die neue Laufbindung, kein erneut zu entwickelndes
Paket. Die Laufbindung in derselben Figurenkarte speichern; ein leer
gespeichertes Lauffeld lässt die Sprechbindung unangetastet.

Für den klassischen v6-Lauf kommt aus
[`Actor::updateActorDirection`](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/actor.cpp#L1544-L1555)
nach Interpolation oder einem klassischen Box-Richtungsflag eine der
vier klassischen Richtungen. Der v7-Aufruf mit Kommando 2 ist
[versionsgebunden](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/actor.cpp#L565-L572);
Kommando 3 am normalen Ende ebenfalls. Deshalb ist für das v6-Verhalten
das Kartenpaar 248/249 für West/Ost, 250/251 für Süd/Nord und danach die
[Weiterleitung an das aktuell gewählte Laufbild 57](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/actor.h#L30-L36)
ausreichend, sofern der native Rundlauf das bestätigt. Das erhält auch
eine bereits im Studio ausgewählte eigene Laufanimation. Den gewählten
Hintergrundablauf erst **nach** dem Richtungs- und Frame-Wechsel starten.
Bei einer Ecke kann der Callback erneut kommen. Im ersten Beleg einen
idempotenten Spielwert setzen statt bei jeder Richtung unabsichtlich zu zählen.

Kleiner negativer Spieltest: vor der Bewegung kein Signal, erst nach
einem tatsächlichen Lauf auf einer Route mit Richtungswechsel ein Signal,
danach normale Ruhepose. Einen zweiten Weg in Gegenrichtung und nach
Raumwechsel benutzen. Das nach Entfernen der Bindung exportierte Projekt
muss dieselben Wege bewältigen, jedoch ohne das neue Signal. Als
`setActorWalkScript` erst nach diesem Laufzeitbeleg erfassen.
