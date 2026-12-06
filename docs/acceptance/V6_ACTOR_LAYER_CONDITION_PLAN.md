# Station 7: Auf die tatsächliche Zeichenebene einer Figur reagieren

**Autorenablauf abgenommen.** Im normalen Interaktionseditor unter den
Bedingungen die Zeichenebene einer Figur wählen. Vergleich und ganze Zahl
bestimmen die passende Variante. 0 steht für die Sortierung nach Bodenhöhe.
Die Aktion liest den tatsächlichen Interpreterwert, keine Story-Variable.

- [Chrome](https://github.com/nauen/adventure_studio/actions/runs/47673785400/artifacts/15998430213): Am selben Statusfeld drei Varianten für 0, +1 und −1
  anlegen, mit unterschiedlichen Meldungen, speichern, frisch öffnen und
  exportieren.
- [Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47673785400/artifacts/15998745858): Dieselbe Interaktion zeichnet je nach
  Zeichenebene exklusiv die erwartete Meldung (2.512, 2.788 bzw. 2.908
  sichtbare Pixel). Die jeweils anderen Messbereiche bleiben unverändert.
  Beide bisherigen Enden und der Kontrollspielstand bleiben erhalten.
- Export-SHA-256: `f702ad2b12e4b8aa1475923a6ebc62138189132d10b6ed99830c6eddb45fc88b`.
  Der Test verknüpft Speicherdatei, ZIP und die beiden nativen Spieldateien.

[ScummC `getActorLayer`](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L953-L958)
liest über [Opcode 0xEC](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L1680-L1683)
die Eigenschaft der betreffenden Figur. Die sichtbare Sortierung eines
anderen Spielprofils ist eine andere Aussage. Vergleiche exportieren hier
vorzeichenbehaftete ScummC-Konstanten. Größere Ausdrücke, weitere
Aufrufkontexte und Persistenzvarianten sind separat zu prüfen.
