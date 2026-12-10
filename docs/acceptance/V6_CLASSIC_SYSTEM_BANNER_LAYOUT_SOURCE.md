# Klassisches Systemfenster: Parser und sichtbares Layout trennen

**Quellprüfung und vorhandener Spielnachweis; kein zusätzliches UI.**
ScummC bietet für den Systemtext mehrere Namen an, die denselben
[v6-Textparser](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L3681-L3725)
mit Slot 3 aufrufen. Dort lassen sich Position, Ausrichtung, rechte
Grenze, Farbe, Kopfposition und Mundanimation setzen. Das bedeutet
nicht, dass der Zielrenderer diese Slotwerte für das sichtbare
Systemfenster verwendet.

Im klassischen, mit Adventure Studio geprüften v6-Spiel läuft
[Slot 3 in `showMessageDialog`](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/string.cpp#L108-L172)
und von dort bei Original-GUI in `showBannerAndPause(0, -1, msg)`.
[Der klassische Banner](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/gfx_gui.cpp#L82-L238)
berechnet seine Fenstermaße aus Nachricht und Bildschirm, bezieht die
Farben aus der GUI-Palette und verwendet die eigene GUI-Schrift. Die
X/Y-, Ausrichtungs-, Ausschnitt- und Figureneinstellungen dieses
Textslots steuern das Fenster damit nicht. Der normale [Station-7-Export
mit Bestätigungsantwort](https://github.com/nauen/adventure_studio/actions/runs/48554219236/artifacts/16410222711)
belegt den tatsächlich benutzten Banner und die unterscheidbaren Tasten.

Für den Abgleich daher die Wirkung des klassischen Zielprofils nennen,
nicht je Parsername einen wirkungslosen Schalter einbauen. Persistente
Parser-Vorgaben und die nicht klassische InfoDialog-Variante nur mit
eigenem Geltungsbereich bewerten; die alte GUI v4/v5 und die v7/v8-
Profile werden durch diesen Befund nicht pauschal eingeordnet.
