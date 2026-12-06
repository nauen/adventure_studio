# Phase 2: Eine Figur zu ihrem tatsächlichen Gegenüber ausrichten

**Abnahmevorbereitung.** Der normale Figuren-Schritt „Actor drehen“ bekommt
ein Ziel, ohne manuell Himmelsrichtungen für jede mögliche Position anzugeben.
Station 7: Nach einer Inspektionsbewegung sieht die Technikerin zum Roboter;
erst nach der Drehung beginnt das Gespräch. Der Roboter kann im selben Raum
links oder rechts stehen. Der vorhandene Schritt für eine feste Richtung
bleibt unverändert. Kein Eingabefeld für Compilercodes, keine zweite
Editoransicht.

## Kleine, vollständige Abnahme

- Im vorhandenen Interaktionseditor anlegen und bearbeiten: dieselbe Figur
  einmal zu einem vorhandenen Raumobjekt, einmal zu einer anderen Figur
  ausrichten. Den unmittelbar folgenden sichtbaren Gesprächsschritt bei Bedarf
  auf die vollständig beendete Drehung warten lassen. Speichern, mobil und
  am Desktop neu öffnen, aus der normalen Oberfläche exportieren.
- Stock ScummVM: Beispielschalter setzt denselben Roboter erst rechts, dann
  links; derselbe Gesprächsschritt dreht die Technikerin tatsächlich nach
  Osten bzw. Westen. Die sichtbare Richtungsprüfung benutzt zwei vorhandene
  eindeutig unterscheidbare Posen. Dialog/Aktion darf erst nach der
  beobachteten Drehung freigegeben werden. Drittes Beispiel: festes Objekt
  führt zu sinnvoller Blickrichtung ohne Änderung der Laufposition.
- Negative Kontrolle: Ziel wird in einen anderen Raum versetzt, bevor der
  Schritt ausgelöst wird. Keine falsche Drehung, kein Hängen, kein ersatzweises
  Koordinatenziel. Bei Escape während der Drehung richtige sichtbare
  Endrichtung und ursprüngliche Spielbarkeit, keine zweite Dialogausgabe.
- Einen bereits laufenden Actor bewusst separat prüfen. Die gebräuchliche
  Szene fügt vor dem Drehen den vorhandenen Schritt „Auf Actor warten“ ein;
  nicht stillschweigend einen nativen Laufweg abbrechen, ohne das als
  Verhalten im Autorenablauf erkennbar zu machen.

## Quellenvertrag

- [ScummC, festes Ziel-Commit](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L249-L255)
  bietet `actorFace` (0x81) mit zwei Werten.
  [ScummVM 2.8.1](https://github.com/scummvm/scummvm/blob/v2.8.1/engines/scumm/script_v6.cpp#L1418-L1422)
  übergibt die Ziel-ID an
  [`Actor::faceToObject`](https://github.com/scummvm/scummvm/blob/v2.8.1/engines/scumm/actor.cpp#L1579-L1608):
  im v6-Profil rechts/Ost oder links/West, nicht Winkel nach X und Y.
  `turnToDirection` wechselt in den nativen Drehzustand und ist daher
  kein orthogonaler Look-at-Effekt während des Gehens.
- [`waitForTurn` in Stock ScummVM](https://github.com/scummvm/scummvm/blob/v2.8.1/engines/scumm/script_v6.cpp#L2484-L2499)
  prüft `MF_TURN` im aktuellen Raum. Werte, die durch 45 teilbar sind,
  werden im vorhandenen Interpreter als ältere Winkelform umgedeutet; vor
  Unterstützung solcher Actor-IDs die tatsächliche v6-Compiler-/Player-
  Kombination prüfen. Nicht mit dem schon vorhandenen Marker-Wartepunkt
  gleichsetzen, der eine Animationszählung beobachtet.
- „Figur **sofort an das Objekt stellen**“ ist ein anderer Arbeitsgang
  (`putActorAtObject`). [Der Interpreter](https://github.com/scummvm/scummvm/blob/v2.8.1/engines/scumm/script_v6.cpp#L1400-L1416)
  nutzt beim fehlenden Ziel eine harte Ersatzposition. Diesen ungeprüften
  Fall nicht als fertige normale Autorenfunktion gelten lassen und nicht
  mit der hier geplanten Drehung vermischen.
