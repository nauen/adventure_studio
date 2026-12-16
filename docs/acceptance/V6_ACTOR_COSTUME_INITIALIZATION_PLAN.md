# Kostüm beim Einblenden einer Figur vollständig initialisieren

**Vorhandener Studio-Ablauf im sichtbaren Kostümwechsel nachgewiesen.**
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
- Der Abgleich des aktuellen Studio-Codes zeigt bereits beide Wege:
  [Actor-Aufbau](../src/adventure_studio/scumm_bootstrap.py#L599) und
  [Kostümwechsel](../src/adventure_studio/scumm_bootstrap.py#L1249) verbinden
  die vorhandene Animation `init` (ersatzweise die Standpose) vor dem
  nativen Kostümwechsel mit `setActorInitFrame`. Die normale
  Kostüm-Timeline kann die Bilder der benannten Rolle ändern.
  Deshalb zuerst den vorhandenen Autorenweg beweisen, kein zweites
  Bedienelement und kein redundanter Modellwert.

## Abnahme vor einer Umsetzungsmeldung

1. Die vorbereitete Station-7-Datei enthält Wartungskostüm mit
   regulärer lila Pose, einen vorhandenen grünen Visierframe und
   einen normalen Kostümwechsel. In Chrome derselben vorhandenen
   `init`-Animation in allen vier Blickrichtungen den Visierframe
   zuweisen. `stand`, `walk`, Figur und Auslöser bleiben unverändert.
2. Die bestehende Figur sichtbar umkleiden: grüne Visierpose statt
   lila Standpose, normales Kostüm zurück, grüne Einblendepose erneut.
   Zweite Figur bleibt unverändert. Kein nachgelagerter eigener
   Animationsschritt darf die native Initialisierung vortäuschen.
3. Regulären Studio-Dialog speichern, auf 430 px wieder öffnen und
   bytegleichen Export im unveränderten ScummVM abspielen.
   Verdeckter Wechsel bzw. Speichern/Laden der Einblendepose bleiben
   getrennte Varianten; die bestehende einmalige Raum-Startanimation
   wird nicht umdefiniert.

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

## Nachweis im regulären Studio

[Chrome am Desktop und bei 430 px sowie unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48597848913/artifacts/16428338846)
verifizieren denselben normalen Studio-Export. Die gewöhnliche
`init`-Animation wurde in allen vier Ansichten bearbeitet; Wiederholung,
andere Rollen und Figur blieben unverändert. Die Technikerin trägt vor
dem Wechsel Orange, erscheint beim Wechsel tatsächlich mit der nur für
`init` gewählten grünen Visierpose, kehrt zum Original zurück und zeigt
bei der nächsten Ausrüstung erneut die Visierpose. Der Roboter bleibt
pixelgleich. Das ist der Nachweis des bereits vorhandenen
`setActorInitFrame`-Wegs; kein neues Bedienelement und kein zusätzlich
abgespielter Ersatzschritt. Verdeckter Wechsel, Speichern/Laden der
Pose und ein neuer Vollregressionslauf sind nicht Teil dieses Belegs.

Archiv-SHA-256: `cd6d97fc0202502bd54702175e1d3056dd8dcb8f808da5d0a6b28f8b208ec9f1`.
