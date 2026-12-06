# Station 7: Zwei Figuren stehen vor oder hintereinander

**Autorenablauf abgenommen; R11 und 2-V6 bleiben teilweise bzw. offen.**
Im regulären Interaktionseditor „Zeichenreihenfolge der Figur ändern“ wählen,
Figur und Ebene einstellen. Ebene 0 verwendet die normale Sortierung nach
Bodenhöhe. Kleinere Ebenen zeichnen weiter vorn, größere weiter hinten.
Die Aktion ändert weder Positionen noch Kostüme oder Raumverdeckung.

## Nachweis im Studio und im Spiel

- [Chrome](https://github.com/nauen/adventure_studio/actions/runs/47670470632/artifacts/15996970627): Am Servicefeld wurden die beiden Aktionen angelegt,
  gespeichert, in einer frischen Sitzung wieder geöffnet und exportiert.
  Der Download aus der endgültigen Editor-Fassung ist bytegleich mit
  dem für die Stock-Prüfung verwendeten Download samt Projekt.
- [Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47669990620/artifacts/15996576928): Erst stellt Open die beiden Figuren
  mit der vorhandenen Versetzen-Aktion übereinander. Pull stellt nur die
  Zeichenebene des Roboters auf 1; Close setzt sie auf 0 zurück. Die
  gemessenen orangefarbenen/blauen Pixel wechseln
  676/1280 →
  1280/688 →
  676/1280.
  Das zurückgekehrte Figurenbild und der Wand-Kontrollausschnitt sind
  pixelgleich. Keine zusätzliche Neuzeichnung. Beide bisherigen
  Station-7-Enden und der Kontrollspielstand bleiben erhalten.
- Export-SHA-256: `8a9e4ed58548e81c76a7f4f9759ff617038c8d7142b4f0f7e2dde211dcc8cb14`.
  Der Stock-Test prüft auch den gespeicherten Projekt-Hash sowie
  die Hashes beider nativer Dateien aus genau diesem Archiv.

## Native Grenze und offener Umfang

[ScummC `setActorLayer`](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L505) setzt über
[`SO_ACTOR_DEPTH`](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L2145-L2147)
die Figurenebene. Werte werden als vorzeichenbehaftete 16-Bit-Konstanten
exportiert; das breitere Interpreterfeld ist nicht damit gleichzusetzen.
Kein stilles Überlaufen und kein aus dem Beispiel abgeleitetes Limit.
Belegt ist das gewählte DOTT-kompatible Profil; die
[Sortierung in Sam & Max](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/actor.cpp#L2232-L2293)
verwendet einen eigenen Pfad. Die [lesende Bedingung](V6_ACTOR_LAYER_CONDITION_PLAN.md)
ist getrennt geprüft. Andere Aufrufkontexte und größere Ausdrücke bleiben offen.
