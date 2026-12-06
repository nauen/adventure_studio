# Station 7: Eine Meldung vor dem nächsten Schritt bestätigen

**Autorenablauf abgenommen.** Im normalen Interaktionseditor
„Bestätigung anzeigen“ hinzufügen. Die klassische Spieloberfläche
setzt die Position. Der nächste Schritt läuft erst, wenn der Spieler
das Fenster geschlossen hat.

- [Chrome](https://github.com/nauen/adventure_studio/actions/runs/47676546033/artifacts/15999645071) legt das Fenster an, bearbeitet den Text und setzt eine
  anschließende Raummeldung. Das Projekt wurde gespeichert, frisch
  geöffnet und regulär exportiert.
- [Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47676546033/artifacts/15999930282) zeigt denselben Export. Die Meldung ist
  vor Enter lesbar und bleibt stehen (1036
  kontrastreiche Textpixel; „CONFIRM 100% READY“ im Screenshot).
  Der anschließende Text erscheint erst nach Enter
  (3900 Bildpunkte).
  Beide ursprünglichen Enden und der Kontrollspielstand bleiben erhalten.
- Export-SHA-256: `021d3363ea5b59f5edfd92e37629641da3ced7a790381f4f92bdb4b015836226`.
  Der Test verknüpft Speicherdatei, ZIP und die nativen Spieldateien.

Ohne gesetzte [klassische GUI-Palettenfarben](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/gfx_gui.cpp#L1366-L1368)
erschien im Vorversuch nur ein schwarzes Feld. Der Export setzt diese
Farben aus der Raumpalette und zeigt wörtliche Prozentzeichen in der
klassischen Oberfläche an. Andere GUI-Konfigurationen, zusätzliche
Textattribute und bewusst dauerhafte Vorgaben bleiben separat zu prüfen.
