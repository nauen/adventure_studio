# Die aktuell gesteuerte Figur sprechen und denken lassen

Zwei vorhandene Funktionen zusammen prüfen, bevor für ungeprüfte
`egoPrint`-Namen ein neues Autorenwerkzeug entsteht. Die normale
Sprecherauswahl ohne feste Figur speichert keinen Schauspielernamen.
Der Export verwendet dafür `egoSay` bzw. `egoPrintBegin`. Laut
[ScummVM v2.9.0](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp)
liest `o6_printEgo` die aktuelle `VAR_EGO` für den gemeinsamen
Textkanal. Die ScummC-Print-Familie und ihre Kurzformen stehen in
[`scc_func.h`](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L769-L792).
Varianten oder Format-Schalter nicht pauschal als abgenommen markieren.

## Konkrete Prüfung

- In Station 7 die Pilotin über den vorhandenen Figurenwechsel
  übernehmen. Eine normale Gedankenzelle und eine anschließende
  gesprochene Zeile der aktuell gesteuerten Figur anlegen. Speichern,
  bei 430 Pixeln wieder öffnen und bytegleichen Export verlangen.
- Den unveränderten Export in ScummVM beobachten. Der Gedanke erscheint
  über der gesteuerten Pilotin, ohne ihre Sprechpose zu aktivieren.
  Die nächste Zeile zeigt die Sprechpose der Pilotin. Der ursprüngliche
  Roboter spricht nicht für sie. Kontrollspielstand und beide Enden
  bleiben erhalten.
- Der Modell-/Emittertest belegt schon die Verbindung der normalen
  Autorenfelder mit dem Late-Binding-Nativpfad. Ein Beleg nach dem
  Figurenwechsel am fertigen Export fehlt noch. Das Professor-Artefakt
  unter V6_ACTOR_THOUGHT_PLAN belegt nur die fest gewählte Assistentin.
