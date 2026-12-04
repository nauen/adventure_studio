# Nächster visueller Autorenpfad: Figurengröße statt Raumkurve

Ausgangspunkt ist
[der bereits gespielte Leuchtturm](https://github.com/nauen/adventure_studio/actions/runs/47120175207/artifacts/15731214635).
`edited.studio.json` und `reopened.studio.json` sind identisch
(SHA-256 `ffd309a8aff9b73a2499d63ff2bc5b7b341ca87bb306904447fe73074884af37`).
Der reguläre Studio-Import samt Story-Zusammensetzung liefert genau das
native Projektdokument des Spiels. Die Hafenmeisterin steht bei X168/Y130.
`Harbor / Door / Pull` war in diesem Projekt frei. Die freigegebene
`WalkTo`-Verbindung in die Werkstatt und alle anderen Interaktionen bleiben
unverändert.

## Abnahme im selben Projekt

1. Im Studio für den bislang freien Verbablauf dieselbe Figur kurz auf
   einen festen, sichtbar kleineren Maßstab setzen, dann wieder die
   normale Walkbox-Perspektive verwenden. Den Unterschied zwischen einer
   einzelnen Figur und der unveränderten Raumkurve vor dem Übernehmen
   verständlich machen. Eingabe und Rückkehr speichern, erneut öffnen,
   im Studio exportieren. Keine Änderung am exportierten Script oder Spiel.
2. In unverändertem ScummVM Grundgröße, kleinere Silhouette an demselben
   Standpunkt, Rückkehr zur vorherigen Größe und denselben Endzustand
   nach Escape beobachten. Die rote Kostümfläche ist im Baselinebild
   `gameplay/scummvm-harbor-before-light-dismissed.png` lokal unterscheidbar:
   RGB 197/40/41 im 2×-Ausschnitt nahe X493–568/Y371–431. Software-Cursor
   in einem leeren **inneren** Ausschnitt parken, nie für die Kontrollprobe
   über der Figur. Baseline und Änderung im selben nativen Spiel messen.
3. Vorhandener Dialog und beide Endläufe bleiben erreichbar. Die
   anfängliche Walkbox- und Z-Clipping-Konfiguration nicht unbemerkt
   überschreiben. Für ein Profil mit absichtlicher Verdeckung sind die
   Nebenwirkungen als eigener Nachweis offen.

## Vertrag und Nicht-Ziele

- [ScummC](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L461-L475)
  gibt `setActorScale(scale)`, `setActorIgnoreBoxes()` und
  `setActorFollowBoxes()` als unterschiedliche Operationen aus.
  [ScummVM v6](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L2099-L2120)
  setzt mit der normalen Größenoperation beide Achsen. Beim Zeichnen
  [hat die Walkbox Vorrang](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/actor.cpp#L430-L447),
  solange der Actor ihr folgt. Das Umschalten der Box-Modi setzt nativ
  Force-Clip zurück und kann Position/Bewegung ändern; nicht als reine
  Größenänderung ausgeben. Standardpfad an einer sicheren Standposition,
  den bisherigen Modus bzw. den beabsichtigten Endmodus explizit behandeln.
- Die ältere [#329](https://github.com/nauen/adventure_studio/pull/329) ist
  ungemergt und eine Teilprobe. Dort war „0“ ein Studio-Signal für
  Perspektiv-Automatik, nicht die SCUMM-Bedeutung einer Größe. Eine
  ausdrückliche Auswahl „Walkbox-Perspektive“ vermeidet diese
  Mehrdeutigkeit; die tatsächlich nativen Größenwerte separat prüfen.
- Der vom Compiler verdeckte [Kernel-Fall
  107](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L3012-L3015)
  ist X-only und steht nicht für einen Studio-Nachweis dieser Strecke.
  Der erste gleichnamige Eintrag gewinnt im unveränderten ScummC.
  Keine v7-Annahme, kein neues Zusatztool als Voraussetzung.

## Abnahme auf dem unveränderten Leuchtturm-Projekt

Das Interaktionsformular bietet „Actor Größe festlegen“ und separat
„Actor Walkbox-Perspektive“. Beide Schritte werden in derselben Projektdatei
gespeichert und aus dem normalen Export als native Befehle ausgegeben.
Das Formular nennt die Auswirkungen auf Walkboxen und Z-Verdeckung vor
dem Hinzufügen.

[Chrome und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47269816878/artifacts/15811316386)
bestätigen die Änderung im bestehenden Projekt, Speichern und frisches
Öffnen sowie den nativen Export ohne Handarbeit. Die wieder geöffnete
Autorenfassung hat SHA-256
`b2ec583519afee8366c1bf748f9a36746c5b031c424da666fd8e523bc5ac14a1`.
Im Spiel mit identischen Linker-Dateien hatte der rote Torso der
Hafenmeisterin 1.924 Pixel, bei Größe 117/255 noch 512, danach wieder
dieselben 1.924 Pixel in derselben Silhouette. Normal dauerte der
sichtbare Wechsel 3,049 s; Escape stellte die ursprüngliche Größe
nach 0,216 s wieder her. Drei unbeeinflusste Hintergrundstichproben
blieben exakt gleich. Beide bisherigen Endläufe endeten mit Status 0.

Weitere Actor- und Kostümprofile, Bewegung bei ignorierten Walkboxen
sowie die aktive Verdeckung nach einem Box-Moduswechsel bleiben getrennte
Spielnachweise. Die Reihenfolge mit explizitem Z-Clipping ist lokal auf
Script-Ebene geprüft, nicht als zusätzlicher visueller Fall abgenommen.
