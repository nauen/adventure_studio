# Rätsel reagieren darauf, wer etwas bei sich hat

**Im normalen Studio und unveränderten ScummVM nachgewiesen.** Im normalen
Interaktionseditor gibt es Inventarbedingungen und die Übergabe an
eine Figur. Zuvor prüften die Bedingungen nur die Spielfigur.
Ob eine andere Figur das Objekt tatsächlich besitzt, sollte keine
zweite, manuell gepflegte Spielvariable benötigen.

- Bei „Anzahl im Inventar“ und „Im Inventar: …“ steht im selben
  Formular „Inventar von“. Die Spielfigur bleibt voreingestellt.
  Bestehende Bedingungen behalten ihre Bedeutung und Speicherung.
  Für einen Gegenstand gibt es keinen neuen Dropdown-Eintrag je
  Gegenstand-Figur-Kombination.
- [Unverändertes ScummVM](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/object.cpp#L75-L96)
  zählt die wirklichen Einträge des gewählten Besitzers. Beim
  Gegenstand wird der wirkliche Besitzer verglichen. Beides gilt
  über Raumgrenzen; eine Figur muss dafür nicht im Bild sein.
  Zwei ausdrückliche Besitzer desselben Gegenstands sind getrennte
  Fälle, nicht überlappende Bedingungen.
- In Station 7 das Ersatzrelais zunächst nicht halten, es an den
  Wartungsroboter übergeben und anschließend zurücknehmen. Zwei
  normale Bedingungen reagieren getrennt auf seine Inventaranzahl
  und auf genau das Relais. Nach Rückgabe hat es die Spielfigur;
  beim Roboter treffen beide Bedingungen nicht mehr zu.
- Beide Bedingungen im normalen Studio auf den Roboter umstellen,
  speichern, auf dem Handy wieder öffnen und den identischen Export
  in Stock ScummVM prüfen. Beide bisherigen Enden und der
  Kontrollspielstand bleiben erhalten. Keine Umdeutung der
  Pflichtabnahme oder neue Expertenansicht.

## Nachweis

[Normales Studio und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48615485657/artifacts/16438724467):
Die beiden Bedingungen werden am Desktop auf den Wartungsroboter
umgestellt und bei 430 px wieder geöffnet. Beide Exporte sind bytegleich.
Vor der Übergabe bleiben beide Bedingungen falsch, beim Wartungsroboter
werden sie wahr. Nach Rückgabe ist das Relais wieder bei der Spielfigur
und die Bedingungen für den Roboter sind falsch. Beide ursprünglichen
Station-7-Enden und der Kontrollspielstand bleiben erhalten.
