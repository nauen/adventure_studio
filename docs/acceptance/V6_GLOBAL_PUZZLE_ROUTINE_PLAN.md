# Station 7: Eine Diagnose bedient zwei Räume ohne doppelte Abläufe

Ein Autor soll dieselbe Diagnose aus Technikraum und Kontrolle
auslösen können. Ein Wechsel zwischen den Räumen lässt sie weiterlaufen.
Beide Bedienfelder lesen denselben Befund; Abbruch an der anderen Stelle
verhindert das spätere Ende. Zwei gleichzeitige Auslösungen starten
denselben Ablauf nicht doppelt.

Den vorhandenen Editor für Hintergrundabläufe verwenden. Bei einem
Ablauf sichtbar wählen: „Nur in diesem Raum“ oder „Spielweit“. Vorhandene
Raumabläufe bleiben unverändert lokal und enden wie bisher bei Verlassen
ihres Raums. Für die Spielweit-Variante nur Aktionen anbieten, deren Ziel
auch beim Raumwechsel eindeutig bleibt, z. B. eine Spielvariable setzen
oder warten. Aktionen mit lokalem Ziel nicht stillschweigend anhand
des aktuellen Raums umdeuten. Keine freie Skriptsyntax.

- In ScummVM [löst der Aufruf globale Skripte und lokale Skripte
  unterschiedlich auf](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script.cpp#L50-L67).
  Beim [Raumwechsel beendet die Engine lokale Slots](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script.cpp#L1018-L1041).
  Der Spielweit-Modus braucht deshalb eine echte globale native
  Ressource, nicht einen raumlokalen Timer, der nachgeahmt wird.
- Im regulären Editor speichern, neu öffnen und die verknüpften
  Bedienelemente in beiden Räumen prüfen. Derselbe exportierte
  Spielstand läuft in unverändertem ScummVM über die Route Technik →
  Kontrolle und umgekehrt. Beobachten, dass nur ein Ablauf läuft,
  sein Befund nach Raumwechsel erscheint und eine echte Quittierung
  von der anderen Seite den alten Befund verhindert.
- Ein Kontrollablauf bleibt raumlokal und endet beim Verlassen.
  Beide bisherigen Endläufe und native Kontrollspeicherstände bleiben
  erhalten. Keine Aussage über beliebige Skriptargumente, Rekursion
  oder die Wiederaufnahme einer neuen laufenden Diagnose aus einem
  gespeicherten Spiel, solange das nicht gesondert geprüft ist.

Vorbereitet, noch nicht umgesetzt oder abgenommen.

## Vorbereiteter Exportvertrag

ScummC [unterscheidet globale und lokale Deklarationen](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_parse.y#L985-L996).
Ein [raumqualifizierter Aufruf](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_parse.y#L1741-L1771)
erlaubt die global sichtbare Ressource, lehnt dieselbe Aufrufform für
ein fremdes lokales Skript aber ausdrücklich ab. Darum beim Export
genau eine deklarierte, vom Linker adressierte globale Ressource
verwenden; nicht denselben lokalen Slot in mehreren Räumen anlegen.
Die vorhandene Projekt-Kompilierung erzeugt bereits gemeinsamen Header,
Bootstrap und Raumsourcen. Der stabile interne Zielschlüssel soll
Umbenennen überleben und darf nicht nur ein Name im aktuellen Raum sein.

Vor dem UI-Nachweis einen kleinen Linktest mit je einem Start- und
Stoppaufruf in unterschiedlichen Räumen ausführen. Derselbe native
Global-Slot muss erreichbar sein. Den Raum-Exit nur für lokale
Aufräumaktionen benutzen; für den bewusst spielweiten Ablauf darf
er keinen automatisch eingefügten Stopp erzeugen. Das ist zunächst
ein Compiler- und Lebenszyklusvertrag, kein bereits laufendes Spiel.
