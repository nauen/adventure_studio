# Auf das Ergebnis einer Spielbestätigung reagieren

**Im regulären Studio nutzbar.** Der vorhandene Interaktionsschritt
„Bestätigung anzeigen“ zeigt den echten klassischen Spielhinweis. Nach
dessen Schließen geht der angelegte Ablauf weiter, die auslösende Taste
geht dem Autorenprojekt bisher verloren. Damit man z. B. eine
Rätselentscheidung bestätigen, abbrechen und verzweigen lassen kann,
soll derselbe Schritt auf Wunsch das Ergebnis in einem benannten
Spielwert speichern. Ein Projekt ohne Ergebnisfeld behält exakt den
bisherigen Export und die bisherige Bedienung.

## Tatsächliches Verhalten im v6-Ziel

Der [Stock-ScummVM-Quelltest](https://github.com/nauen/adventure_studio/actions/runs/48550090051/artifacts/16408208351)
verwendet denselben sichtbaren klassischen Banner wie der vorhandene Editor.
Jede der vier Tasten schließt den Banner. Direkt danach liest der native
Test Return = 13, Escape = 27, kleines y = 121 und kleines n = 110.
[Die v6-Ausgabe ruft denselben Nachrichtenpfad auf](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/string.cpp#L106-L172);
der speichert das Ergebnis in `VAR_KEYPRESS`. Der Quelltest belegt
das native Ergebnis im vereinbarten klassischen Zielprofil, keine
neue Studio-Bedienung. Insbesondere macht er aus einem beliebigen
Tastendruck kein automatisches Ja und fügt keine eigene Dialog-Runtime hinzu.

## Kleinster vollständiger Studio-Weg

- In „Bestätigung anzeigen“ zusätzlich „Taste in Spielwert speichern“
  anbieten, standardmäßig leer. Verwendet die vorhandenen benannten
  Spielwerte und bleibt beim Wiederöffnen erhalten.
- Direkt nach `sysPrint` den tatsächlich zurückgegebenen nativen Wert
  übernehmen, nicht später die gehaltene Taste abfragen. Die vorhandene
  Ablauflogik kann Return und Escape gezielt unterscheiden; andere Tasten
  behalten ihre echten Werte. Wird ein Schritt durch einen übergeordneten
  Szenenwechsel vor seiner Ausführung übersprungen, bleibt der Wert erhalten.
- Mit denselben Datenbank- und Exportpfaden wie bestehende benannte
  Spielwerte arbeiten. Modell/Save/Export für leer und ausgefüllt prüfen.
- In Station 7 im normalen Studio speichern, auf dem Handy wieder öffnen und
  bytegleich exportieren. Im gleichen unveränderten ScummVM-Export eine
  Folgeaktion für Return auslösen und bei Escape eine getrennte Folgeaktion
  oder den Rückweg sehen. Negativvergleich mit einer beliebigen weiteren
  Taste, Bestand der bisherigen Enden und des Kontrollspielstands.


## Nachweis im regulären Studio

[Browser und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48554219236/artifacts/16410222711) verwenden dasselbe Spiel
aus den bytegleichen Desktop- und Handy-Exporten. Station 7 speichert
die gedrückte Taste im benannten Spielwert und zeigt ihn in einer
normalen nachfolgenden Raummeldung an. Eingabe, Escape und kleines n
erzeugen drei unterscheidbare Werte. Beide bisherigen Enden und der
Kontrollspielstand bleiben erhalten. Ohne Ergebnisfeld schreibt der
Bestätigungsschritt wie bisher keinen Spielwert.
