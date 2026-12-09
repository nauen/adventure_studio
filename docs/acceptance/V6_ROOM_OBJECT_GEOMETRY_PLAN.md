# Geplante Abnahme: Bildgrenzen eines Raumobjekts im Rätsel verwenden

**Phase 2, Vorbereitung; noch kein Autoren- oder Spielnachweis.** Der
reguläre Schritt „Raumposition als Spielwert speichern“ liefert bei einem
Objekt den Anlaufpunkt. Das darf sich nicht ändern. Für Requisiten sollen
zusätzlich die sichtbare linke/obere Bildkante sowie Breite/Höhe als vier
Eigenschaften desselben bekannten Raumobjekts wählbar sein. Keine
Objekt-ID-Eingabe und kein Expertenmodus. Die Auswahl an Ort und Stelle
bei den Quellen der bestehenden Messaktion ergänzen.

## Abgrenzung und Spieltest

- Station 7 / Technikgang: Die vorhandene Konsole als auslösender,
  ortsfester Hotspot; ein davon getrenntes Raumobjekt als Messquelle
  wählen. Die Tür zum Reaktorraum ist im bestehenden Export bei
  X296/Y100 mit 16×16 Pixeln sichtbar. Für den Größen-Nachweis zusätzlich
  ein vorhandenes unabhängiges Bild mit ungleichen Abmessungen wählen
  oder das normale Objektbild im Entwurf entsprechend ändern. Nur eine
  Änderung von vier bekannten Zahlen reicht nicht als Spielnachweis.
- Ein vorhandener verschiebbarer Gegenstand liefert vor/nach
  Verschieben unterscheidbare X/Y-Werte. Sinnvoll ist, am selben
  Messpunkt zusätzlich den vorhandenen Anlaufpunkt zu prüfen: stimmt
  nur die Schrittbezeichnung, aber werden die Werte verwechselt,
  muss der Gegenversuch scheitern.
- Einen Gegenstand aufnehmen und eine Messung erneut versuchen. Die
  Messung soll in diesem Fall den alten Wert erhalten. Nur lokal
  vorhandene, tatsächlich auslesbare Raumobjekte dürfen an diese
  Kernelabfrage übergeben werden. Fremde/abwesende Objekte und ungültige
  Listenplätze vor dem Runtime-Aufruf abfangen.
- Vier Felder gemeinsam im normalen Ablauf anlegen, speichern, bei
  430 px exakt wieder öffnen und denselben Export spielen. Sichtbare
  Zustandswechsel müssen die vier erwarteten Werte getrennt belegen.
  Beide bisherigen Station-7-Endläufe und Kontrollspielstand erhalten.

Das gilt für die vier ScummC-Kernelabfragen für lokale Objektbildgrenzen.
Es ersetzt weder Actor-Position noch Anlaufpunkt und beansprucht keinen
Nachweis für frei referenzierbare Objekte aus anderen Räumen.
