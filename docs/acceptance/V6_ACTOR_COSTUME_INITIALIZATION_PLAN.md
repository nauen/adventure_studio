# Kostüm beim Einblenden einer Figur vollständig initialisieren

**Quellprüfung und Abnahmeplan, noch keine Produktabnahme.**
Ein Autor soll beim Kostümwechsel oder beim erstmaligen Einsetzen
einer Figur den sichtbaren Startzustand des Kostüms bestimmen können.
Das ist vom bisherigen einmaligen Abspielen einer Animation bei der
ersten Raumbetretung getrennt. Beispiel: Ein bisher ausgeblendeter
Roboter erscheint im Wartungskostüm mit geschlossenem Visier; späterer
Wechsel zurück nutzt dessen eigene Grundpose, ohne Teile aus dem
vorigen Kostüm fortzuführen.

## Native Grenze und kleinster vollständiger Autorenweg

- Der Vorgang „Startanimation“ im heutigen Actors-Formular emittiert
  eine einmalige Room-Entry-Animation mit einem persistierten Flag
  ([Studio](../src/adventure_studio/scumm_bootstrap.py#L722)).
  Das ist keine Abbildung des Initialisierungszustands.
- Der native [Actor-Opcode](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L2292-L2294)
  setzt nur den Initialisierungsindex. Der sichtbare Wechsel des klassischen
  Kostüms [blendet den Actor neu ein](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/actor.cpp#L3639-L3664);
  beim Neubeginn [wird die Initialisierung ausgeführt](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/actor.cpp#L2227-L2235)
  und [setzt die Kostümteile zurück](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/actor.cpp#L2735-L2753).
  Die Benutzung desselben numerischen Index beim expliziten Animieren
  ist ein klassischer Reset, kein unsichtbarer Generalzweck-Startknopf.
- Im vorhandenen Werkzeug für Kostümwechsel die Initialisierungspose des
  gerade gewählten Kostüms anbieten. Ein optionaler Zielwert vor dem
  tatsächlichen Kostümwechsel entscheidet über sichtbar oder erst beim
  Einblenden; eine leere Einstellung bewahrt das bisherige Verhalten.
  Keine neue rohe Nummernliste. Die bestehende Figur, ihre Zuordnungen,
  Position, Laufrichtung und normale Stand-/Sprechprofile erhalten.
  Der Abnahmelauf muss unterscheiden, ob ein früherer Initialisierungsindex
  über einen späteren Wechsel leckt; falls nötig den vorigen Wert
  ausdrücklich wieder einsetzen, nicht die vorhandene Startaktion
  umdefinieren.

## Abnahme vor einer Umsetzungsmeldung

1. Zwei vorhandene klassische Kostüme mit unterscheidbaren mehrschichtigen
   Starts und mindestens eine repräsentative benannte Figur. Derselbe
   Ablauf wechselt bewusst die Startpose für das neue Kostüm und
   vergleicht mit dem bestehenden unveränderten Wechsel.
2. Native Figur vor Raumwechsel sichtbar und später außerhalb des
   aktuellen Raums umrüsten. Beim ersten sichtbaren Bild, beim
   wiederholten Wechsel und beim Laden die tatsächliche Grundpose sehen.
   Eine nach dem Einblenden normal gestartete Aktion darf nicht zusätzlich
   unsichtbar dieselbe Pose als Umgehung abspielen.
3. Regulären Studio-Dialog speichern, auf 430 px wieder öffnen und
   bytegleichen Export im unveränderten ScummVM abspielen. Die getrennte
   einmalige Raum-Startanimation und vorhandene Spielenden unverändert
   prüfen. Der Standardexport ohne neue Einstellung bleibt bytegleich.

## Nicht nebenbei umdeuten

- `actorNeverZClip` und `setActorZClip(0)` setzen denselben
  [_forceClip-Wert](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L2302-L2317).
  Vor einem neuen Bedienelement vorhandene automatische Verdeckung
  prüfen, nicht Walkbox-Führung abschalten.
- [`clearCharsetMask`](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L3226-L3228)
  leert in [ScummVM nur den Maskenpuffer](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/gfx.cpp#L1321-L1331).
  Das ist weder das Löschen sichtbaren Texts noch das Stoppen der
  Sprachausgabe. Vor einem eigenen Autorenschritt gezielt den Unterschied
  beim Neuzeichnen beobachten.
- Die native Spielaktions-Zentrierung betrifft
  [Textposition und Trefferfläche](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/verbs.cpp#L989-L1006);
  die sogenannte Hintergrundfarbe wird beim
  [Wiederherstellen der vorherigen Fläche](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/verbs.cpp#L1162-L1185)
  benutzt, nicht als neues immer sichtbares Rechteck und nicht als
  Bitmap-Stil. Als eigene Aufgabe einer Spielmenü-Anordnung prüfen.
