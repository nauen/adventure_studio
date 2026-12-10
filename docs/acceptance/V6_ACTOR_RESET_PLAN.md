# Figur nach einer Szene zurücksetzen

**Im regulären Studio nutzbar und nativ nachgewiesen.** Nach einer Verkleidung,
Bewegungssteuerung oder einem geplanten Ortswechsel sollte der Autor eine
Figur wieder in einen verlässlichen Zustand bringen können, ohne aus
vielen einzelnen Figuraktionen ein manuelles Reset-Skript zu bauen.
Das Werkzeug gehört zu den normalen Figuraktionen. „Behalten“ bzw.
„Nach Süden drehen“ ist eine verständliche Richtungswahl, keine Wahl
zwischen internen Befehlsnamen. „Nur Animationsrollen zurücksetzen“
ist ein anderer, bewusst engerer Ablauf.

## Unterschied im klassischen SCUMM v6

Die gepinnte [ScummC-Tabelle][scc] weist drei getrennte Befehle aus.
Der [native Handler][handler] und die [Figureninitialisierung][actor]
geben die Grenzen vor:

- **Figurzustand zurücksetzen:** `initActor` ruft `initActor(0)` auf.
  Position, Raum, Kostüm und aktuelle Blickrichtung bleiben. Höhe,
  Animationsrhythmus, Skalierung, Annäherungsbreite, Gehgeschwindigkeit,
  Zeichenebene, Sprachparameter, Lauf-/Sprechskripte, Klassen und
  Standard-Animationsrollen werden zurückgesetzt. Lauf und geplante
  Wendung dürfen nicht weiterlaufen.
- **Figurzustand zurücksetzen und nach Süden drehen:** `initActorQuick`
  ruft `initActor(2)` auf. Die Standardrichtung ist 180°. Kein anderer
  Ort und kein Kostümwechsel; „Quick“ ist keine Laufzeitgarantie.
- **Nur Animationsrollen zurücksetzen:** `setActorDefaultFrames`
  schreibt die fünf Rollen Init/Laufen/Stand/Sprechbeginn/Sprechende auf
  1/2/3/4/5. Dieser Befehl verändert keine Figurposition, Breite, Ebene
  oder Richtung. Eine bereits laufende Animation nicht ungeprüft als
  sofort ausgetauscht darstellen.

Keine versprochene Wiederherstellung projektspezifischer Startwerte;
„SCUMM-Standard“ ist nicht „auf den Editor-Startzustand“. Auch wird die
Figur dabei nicht automatisch neu in den Raum gesetzt. Vorhandene
Animationen, die genau auf einem eigenen Rollensatz beruhen, brauchen
einen verständlichen Hinweis beim Zurücksetzen.

## Zielgerichteter Nachweis

1. **Stock-Vorprobe:** Im normalen Station-7-Serviceraum die sichtbare
   Technikerin auf Osten drehen. Annäherungsbreite 48, Zeichenebene +2,
   eigene Laufrolle und eigenes Kostüm einsetzen. Vor dem Reset Raum,
   X/Y, Richtung, Breite, Zeichenebene und Kostüm-ID erfassen. Sie
   innerhalb desselben Raums wirklich beim Laufen erfassen; anschließend
   denselben Messpunkt nach dem Reset verwenden. Mit zwei separaten
   Durchläufen die Richtung Osten (behalten) und 180° prüfen.
   Breite 24, Zeichenebene 0 und Ende der Laufbewegung sind messbare
   positive Kontrollen. Kostüm, Raum und Position am Ausführungspunkt
   müssen bleiben. Kein veränderter Interpreter.
2. **Nur Rollen:** Bekannten alternativen Lauf- oder Sprechframe wählen,
   ausschließlich die fünf Rollen zurücksetzen, eine neue passende
   Bewegung auslösen und Bildbeweis aufnehmen. Breite und Richtung,
   die von Schritt 1 bewusst abweichen, bleiben in der Kontrolle.
3. **Regulärer Autorenweg:** Eine Figur im vorhandenen Interaktions-
   oder Szenenwerkzeug wählen. Erst die gewöhnliche Reset-Aktion mit
   der optionalen Richtungsänderung authorieren; Rollen separat am
   bestehenden Rollenwerkzeug. Speichern, bei 430 px wieder öffnen,
   bytegleichen Spiel-Export ausprobieren und beide bisherigen Endläufe
   als Regression erhalten. Nicht drei neue Dialoge und keine
   Sonderseite für die nativen Befehle.
4. Eine grüne Stock-Sonde für den Befehlsunterschied ersetzt nicht die
   normale Autoreneingabe. Abgleichstatus je tatsächlich gespieltem
   Befehlsumfang pflegen, Innenparameter aus der Quelle nicht als
   separat getestete Editor-Funktion zählen.

[scc]: https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L439-L498
[handler]: https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L2261-L2343
[actor]: https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/actor.cpp#L161-L231

## Nachgewiesene Stock-Semantik

[Die gezielte Stock-Sonde](https://github.com/nauen/adventure_studio/actions/runs/48513334167/artifacts/16387826164)
startet die Figur tatsächlich in Bewegung, prüft die Blickrichtung
und speichert Raum, Ausgabe-Koordinaten und Kostüm-ID direkt vor dem
Reset. Beide Voll-Resets stoppen die Bewegung und behalten die vier
erfassten Werte, setzen Breite 48 → 24, Ebene 2 → 0 und Höhe 7 → 0.
Die erste Variante lässt die Blickrichtung auf Osten, die zweite
setzt sie auf 180°. Die Rollen-Sonde startet die Standrolle erst mit
Frame 2 und nach dem expliziten Rollensatz-Reset mit Frame 3; Breite
48, Ebene 2, Höhe 7 und Blickrichtung bleiben bei diesem Vorgang.
Die anderen vier Rollen wurden in dieser Sonde nicht einzeln erneut
gestartet. Die Sonde verändert nur generierten Diagnose-Quelltext. Der reguläre Nachweis ist unten getrennt dokumentiert.


## Nachweis im regulären Studio

[Der Browserlauf](https://github.com/nauen/adventure_studio/actions/runs/48515854675/artifacts/16388532052)
belegt dieselbe Aktion für alle drei Auswahlen im bestehenden
Interaktionseditor. Bei 430 px wieder öffnen und erneut exportieren
liefert denselben ZIP-Inhalt wie Desktop (SHA-256 3d640e3a557db4624ddbfd2dbda4f0741def55a60aad98c47ed2d1def531738c).
[Der Stock-ScummVM-Lauf](https://github.com/nauen/adventure_studio/actions/runs/48517746735/artifacts/16391378005) verwendet genau diese ZIP-Datei.
Die Annäherungsbreite nimmt bei beiden Voll-Resets 24 an; Osten bleibt
erhalten oder wird zu Süden, abhängig von der im Editor gewählten
Variante. Bei „Nur Standard-Animationsrollen“ bleiben 48 und Osten
unverändert; die gezielte Prüfung des Standframes ist separat oben
verlinkt. Beide bisherigen Endläufe und der Kontrollspielstand bleiben.
