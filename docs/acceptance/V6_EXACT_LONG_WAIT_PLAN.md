# Lange Wartezeiten ohne stillen Sekundenüberlauf

Der normale Schritt „Warten“ nimmt beliebige positive ganze Sekunden an,
im Interaktionsablauf wie im Hintergrundablauf. Der Export gibt bisher
eine einzelne Zahl an den Compiler. Das ist bei 32.768 Sekunden nicht
mehr dieselbe Dauer. Es geht nicht um eine zusätzliche Menüoption,
sondern darum, dass der vorhandene Editor seine Eingabe einhält.

- Der [gepinnte ScummC-Compiler](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_code.c#L201-L210)
  emittiert ein Byte oder 16 Bit. [ScummVM](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L2570-L2598)
  nutzt für Sekunden die Zahl mal 60 und für Minuten einen vorzeichenlosen
  16-Bit-Operanden mal 3600. Die [Slot-Dauer](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script.h#L86-L93)
  ist vorzeichenbehaftet 32 Bit. Damit sind `floor(2147483647/60)`
  ganze Sekunden in einem einzigen Wartebefehl darstellbar.
- Alte funktionierende Eingaben und das Sekundenfeld unverändert lassen.
  Ein genau durch 60 teilbares Intervall mit bis zu 65.535 Minuten
  kann einen einzelnen `delayMinutes` verwenden. Bei anderen langen
  Eingaben sichere Einzeloperanden und eine Laufzeitrechnung benutzen: Der
  Compiler faltet reine Zahlen auf 16 Bit. Zwei direkt aufeinanderfolgende
  Lesezugriffe auf dieselbe Raumvariable ergeben auf dem VM-Stack null,
  ohne ein neues lokales Register oder einen weiteren Wartebefehl zu nutzen. Mit genau einem Wartebefehl bleibt das Scheduler- und
  Escape-Verhalten gleich. Klar reagieren, wenn selbst der tatsächliche
  Timerbereich überschritten wird.
- Automatisiert prüfen: 32.767/32.768 Sekunden, mindestens ein großes
  Minutenintervall, Maximum und Maximum+1, in Interaktion und Hintergrund.
  Bevor der Compiler-Pfad als bestätigt gilt, die tatsächlich kompilierten
  Operanden und das ausführbare Produkt aus dem normalen Studio prüfen.
  Für die v6-Minuten-Einheit einen überschaubaren Ein-Minuten-Referenzlauf
  in unverändertem ScummVM nutzen; für Extremwerte keine wochenlange
  Simulation als Pflicht ausgeben.

## Nachweis im regulären Studio

[Browser- und ScummVM-Artefakt](https://github.com/nauen/adventure_studio/actions/runs/48433631975/artifacts/16350130603): 60, 32.768 und 36.000
Sekunden eingegeben, gespeichert und bei 430 px wieder geöffnet. Die
beiden ZIPs sind bytegleich. Die drei Operanden wurden im verlinkten
Objektskript nachgewiesen. Die Meldung nach einer Minute erschien nach
62,87 Sekunden in unverändertem ScummVM; beide Station-7-Enden und
der Kontrollspielstand bleiben erhalten. Die langen Intervalle wurden
nicht in Echtzeit abgespielt.
