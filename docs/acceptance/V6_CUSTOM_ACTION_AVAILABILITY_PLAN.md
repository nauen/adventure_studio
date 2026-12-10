# Eigene Spielaktionen im Spiel sperren oder freigeben

Eine selbst angelegte Aktion wie „Scannen“ lässt sich in Station 7 bereits
per Klick und Taste auslösen. Im normalen Interaktionseditor kann man
aber nur klassische Aktionen ausblenden, sichtbar sperren oder freigeben.
Das Rätsel kann also eine eigene Aktion nicht auf dieselbe Weise steuern.

- Bestehendes Feld „Spielverb“ um tatsächlich vorhandene eigene Aktionen
  ergänzen. Keine zweite Liste oder Zusatzaktion erfinden.
- Vorhandene native Verfügbarkeitswerte auch beim Neuzeichnen eigener
  Slots anwenden; insbesondere darf globales Verstecken und erneutes
  Zeigen keine Autorensperre aufheben. Verweis auf gelöschte eigene Aktion
  ablehnen. Unveränderte Projekte bleiben unverändert bedienbar.
- Kleiner Beleg in Station 7: „Scannen“ reagiert auf Klick und Z, verschwindet
  und reagiert nicht, ist anschließend sichtbar aber gesperrt, und
  reagiert nach Freigabe auf beide Eingaben. Freigabe nach Raumwechsel
  abgleichen und prüfen, dass eine klassische Aktion weiterhin funktioniert.
  Im normalen Editor speichern, bei 430 px wieder öffnen, dasselbe Spiel
  in unverändertem ScummVM prüfen.
- Native Slotlöschung ist nicht dasselbe wie Ausblenden: ScummVM
  [setzt die ID zurück und gibt die Text- bzw. Bildressource frei](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/verbs.cpp#L1261-L1277).
  Die vorhandene Verfügbarkeit daher nicht als Vollbeleg für `killVerb`
  zählen; Erzeugen und Routing dynamisch wechselnder Slots separat bewerten.

## Nachweis im regulären Studio

[Browser- und ScummVM-Artefakt](https://github.com/nauen/adventure_studio/actions/runs/48437900476/artifacts/16351141891): „Scannen“ wird im bestehenden
Interaktionseditor ausgewählt. Die drei Zustände bleiben beim erneuten
Öffnen bei 430 px erhalten, die Desktop- und Handy-Exporte sind bytegleich.
Unverändertes ScummVM prüft Klick und Taste Z vor dem Sperren, ausgeblendet,
sichtbar gesperrt und nach Freigabe. Die klassische Aktion „Ansehen“ und
beide bisherigen Station-7-Enden samt Kontrollspielstand bleiben erhalten.
