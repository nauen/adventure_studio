# Einen Hintergrundablauf mit unterschiedlichen Startwerten wiederverwenden

**Vorbereitung, keine Produktabnahme.** Die bereits geprüfte Funktion
[Spielwert vom Ablaufstart übernehmen](V6_ROOM_CUE_CAPTURED_VALUES.md)
nimmt einen Schnappschuss an der richtigen Stelle. Jede Startaktion
verwendet jedoch dieselbe vorher eingestellte Spielvariable. Verschiedene
Bedienpulte müssen deshalb erst gemeinsam genutzte Werte überschreiben
oder fast gleiche Abläufe anlegen. Ein normal benannter Startwert pro
Aufruf beseitigt diese Einschränkung.

## Kleinster üblicher Autorenweg
- Bei „Hintergrundablauf starten“ die vorhandenen, in diesem Ablauf
  verwendeten Startwerte zeigen. Je vorhandenen Startwert kann der
  Startschritt dessen bisherige Quelle beibehalten, eine ganze Zahl
  einsetzen oder einen vorhandenen Spielwert auswählen. Ohne Eingabe
  bleibt der alte Aufruf bytegleich. Startwerte sind kein freier
  Skripteditor und keine eigene verborgene Betriebsart.
- Die Quellwerte nur beim Aufruf als native Argumente weitergeben,
  nicht erst eine gemeinsam genutzte Spielvariable überschreiben.
  Bestehende automatische Aufrufe und Übergaben behalten ihre bisherige
  Quelle. Unbekannte oder doppelte Eingaben sichtbar ablehnen, nicht
  nachträglich verwerfen. Die bereits belegte Compilergrenze für
  unterschiedliche lokale Werte gilt unverändert und ist keine Grenze
  für die Zahl der Schritte oder der Aufrufstellen.
- Im regulären Editor denselben vorhandenen Station-7-Ablauf von zwei
  normalen Bedienpultaktionen mit unterschiedlichen Startwerten
  auslösen; die bisherige dritte Startform bleibt unverändert.
  Am Desktop speichern, bei 430 px öffnen, exakt exportieren und in
  unverändertem ScummVM beobachten. Ein späterer Wechsel des
  ursprünglichen Standardwerts verändert nicht den schon übergebenen
  Wert. Bestehende Enden und Kontrollspielstand bleiben erhalten.
