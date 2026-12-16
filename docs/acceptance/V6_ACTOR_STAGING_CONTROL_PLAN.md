# Station 7: Eine Figur während einer Szene sichtbar anders inszenieren

**Quellabgleich mit Abnahmeplanung, keine neue Studio-Funktion.**
Die 16 im ScummC-Abgleich zugeordneten Figurenbefehle lassen sich in
wenige Autorenaufgaben bündeln. Keine einzeln sichtbare Befehlsliste.

1. **Blick und Bewegung.** Eine Figur soll im selben Gang zunächst in
   Laufrichtung blicken, dann bei gleichbleibendem Weg eine Blickrichtung
   beibehalten und am nächsten Ziel wieder normal wenden. Sofortige
   Blickrichtung, animierte Wendung und Unterdrücken weiterer Wendungen
   separat sichtbar machen. Mit normalem Ende, Escape und erneutem
   Raumaufruf prüfen, dass keine Einstellung versehentlich hängen bleibt.
2. **Kostüm und Figurenzustand.** Bereits bestehende Rollen für Lauf,
   Stand und Sprache um Startrolle und belegte Rücksetzung ergänzen,
   statt einen zweiten Kostümeditor zu bauen. Testweise einen
   individuellen Animationswert schreiben und in einem Rätsel lesen;
   die zweite Figur und ein anderer Platz bleiben unverändert.
   Interne Figurenbreite von Bildabmessungen und Skalierung trennen.
3. **Ton- und Ablaufbindung.** Figurenname unabhängig von Ortsobjekt-
   und Dialogbeschriftung belegen. Vorhandene Szene oder Animation im
   normalen Figurenwerkzeug verwenden, statt numerische Skript-IDs zu
   verlangen. Zwei hörbare Figurentöne getrennt von Raummusik prüfen.
   Native Bewegungs- und Sprech-Callbacks in getrennten Gegenproben
   auslösen, weil die Runtime andere Argumente übergibt.

Native Rücksetzungen und Null-Z-Clipping haben andere Auswirkungen als
ein Kostümwechsel oder das Abschalten der Walkbox-Führung. Wo das
normale Studio dieselbe Wirkung bereits über ein Äquivalent hat,
einen vorhandenen Nachweis gezielt zuordnen statt ein doppeltes
Bedienelement zu entwickeln. Jede ausgewählte Probe regulär speichern,
bei 430 px wieder öffnen und denselben Export in unverändertem ScummVM
spielen; in Station 7 beide bisherigen Endläufe und Kontrollspielstand
erhalten. Weitere Variantengrenzen jeweils als solche kennzeichnen.
