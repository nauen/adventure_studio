# Station 7: Ein Spielverb verständlich beschriften und per Taste auslösen

**Vorbereitung, keine Abnahme.** Das Statusfeld weist der vorhandenen
Aktion „Öffnen“ vorübergehend einen anderen Namen und eine andere Taste
zu. Dieselbe Objekt-Interaktion bleibt zuständig; kein neues
Steuerungs- oder Skriptsystem.

- [ScummC](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L530-L582):
  den bestehenden Verb-Slot auswählen, Namen und Schlüssel ändern und den
  Slot neu zeichnen. Verben, Bilder, Position, Farben, Dimmen und
  Sichtbarkeit liegen im selben Autorenbereich, sind aber eigenständig
  nachzuweisen. Das Sprachmenü ist kein Ersatzbeleg.
- Der kleine Stock-Test bestätigt vor der Umstellung den echten Tastendruck
  O. Anschließend muss die sichtbare Beschriftung „Scan“ erscheinen.
  O darf den Effekt nicht mehr auslösen, X muss den gleichen Objektablauf
  erreichen. Nach Rückstellung gilt O wieder und X nicht mehr. Die beiden
  ursprünglichen Enden bleiben erhalten.
- Erst nach positivem Nachweis einen normalen Studio-Autorenweg für
  eine vorhandene Aktion vorsehen. Name und Taste sind optionale
  Eigenschaften, kein Expertenmodus. Tastenkonflikte verständlich machen,
  statt numerische Engine-Codes zu verlangen. Weitere Tastentypen,
  Spielerprofile und save/load separat belegen.
