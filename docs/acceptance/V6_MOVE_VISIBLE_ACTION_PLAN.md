# Eine sichtbare Spielaktion im Rätsel versetzen und zurückstellen

Im normalen Interaktionseditor **Spielaktion sichtbar versetzen** wählen,
eine vorhandene eigene Aktion und ihre neue Position angeben. **Spielaktion
auf Startposition zurücksetzen** nimmt nur die Aktion; ihre Startposition
stammt aus der Projektübersicht. Name und Kürzel werden dabei nicht geändert.

## Nachweis im normalen Studio

- [Vorher](https://github.com/nauen/adventure_studio/actions/runs/49902160251):
  Der reguläre Station-7-Editor bietet den Schritt „Versetzen“ nicht an.
- [Studio und Core](https://github.com/nauen/adventure_studio/actions/runs/49913123347/job/153831481864): 13 gezielte Tests für Datentyp,
  Speichern und Validierung. In Chrome am Statuspanel „Ziehen“ mit X100/Y192
  und „Schließen“ mit Rückstellung speichern. Das Projekt bei 430 px
  wieder öffnen. [Projekt und ZIP](https://github.com/nauen/adventure_studio/actions/runs/49913123347/artifacts/17051728887) sind am Desktop und Handy bytegleich.
- [Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/49915840762/artifacts/17054606034) spielt exakt dieses ZIP
  (SHA-256 `8965dac06976d867d2732cd53e0f83219212c87b8565e8ce97ce87d545b7bebb`).
  Die Schriftpixel am alten und neuen Platz wechseln 288/0 → 0/288 → 288/0.
  Ein Klick am jeweils sichtbaren Platz löst dieselbe grüne Antwort aus;
  die beiden Klicks am jeweils leeren Platz lassen den Kontrollfarbwert
  unverändert. Die benachbarte Aktion zeigt dieselben Pixel und reagiert
  weiterhin. Beide bestehenden Endläufe und der Kontrollspielstand bestehen.

## Umfang

Nur vorhandene eigene Spielaktionen in nicht überspringbaren Interaktionen;
ganzzahlige X-Anker 0–319 und Y-Oberkanten 144–199. Klassische feste Plätze,
Sprachauswahl und Inventar sind keine Ziele. Speichern und Laden *während*
der versetzten Stellung ist nicht Teil dieser Abnahme.
