# Eine normale Spieleraktion aus einem Ablauf einplanen

Ein Szenenablauf oder Hintergrundablauf soll eine normale Spieleraktion
auslösen können: etwa die Figur zur Prüflampe laufen und sie dort
ansehen lassen, ohne dass der Spieler noch einmal klicken muss. Eine
vorhandene Objektaktion direkt aufzurufen ist nicht dasselbe: Dort
überspringt das Spiel den normalen Weg, mit dem es eine Spieleraktion
bearbeitet.

- [ScummC `doSentence`](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L257-L260)
  nimmt ein Verb, ein Objekt, den von v6 nicht genutzten dritten Wert
  und ein optionales zweites Objekt. Die
  [v6-Implementierung](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L1460-L1469)
  reicht die echten Operanden an den normalen Befehlsablauf durch.
- Die [ScummC-Standardvorlage](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/examples/road/common.scc#L489-L568)
  kann erst zur Requisite laufen, bei kombinierten Verben ein
  Inventarobjekt aufnehmen und erst dann die tatsächliche Objektaktion
  starten. [Der bestehende Station-7-Nachweis](https://github.com/nauen/adventure_studio/actions/runs/48380881856/artifacts/16324996320)
  hat bereits einen solchen echten Klick vor der Ankunft abgefangen.
  Den nativen Ablauf wiederverwenden, nicht einen zweiten Wegfinder bauen.
- Die [native Liste](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/scumm.h#L108-L114)
  hat sechs Einträge; der [Interpreter](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script.cpp#L1077-L1135)
  entnimmt nach dem Ende des aktiven Befehls die zuletzt eingetragene
  Aktion. Nicht mehrere Einträge desselben Editorvorgangs auf einen
  Schlag in die rohe Liste schreiben. Eine getrennte Studio-Anfrage
  wartet auf einen freien normalen Ablauf, bevor sie ihren einen
  Befehl einplant; nach einem zwischenzeitlichen Raumwechsel darf sie
  keinen Befehl mehr für den alten Raum absetzen. Erst den kleinsten
  vollständig geprüften normalen Fall liefern.

## Prüfszene für den regulären Editor

1. In einem unabhängigen Ablauf „Spieleraktion einplanen“ wählen:
   normales Verb „Ansehen“ und eine vorhandene, entfernte Requisite.
   Die Aktion muss denselben echten Weg und denselben Objekttext
   ergeben wie ein normaler Klick. Kein separater Skripteingabemodus.
2. Vor der Ankunft den bestehenden Schritt „Auf geplante Spielaktionen
   warten“ beobachten. Ein Gegenversuch mit bestehendem Abbruch muss
   die eingeplante Aktion vor Ausführung verwerfen. Eine nebenher
   laufende Anzeige verändert dadurch weder Zustand noch Bedienbarkeit.
3. Speichern, bei 430 px wieder öffnen, das unveränderte native
   Exportspiel in Station 7 prüfen. Spätere Folgen für kombinierte
   Verben und mehrere gleichzeitig angefragte Befehle getrennt
   nachweisen.

Das ist eine unabhängige Vorbereitung auf Quellenbasis, kein neuer
Studio- oder Spielnachweis.

## Nachweis im regulären Studio

[Browser- und Laufzeitbeleg](https://github.com/nauen/adventure_studio/actions/runs/48391301608/artifacts/16329388018): Im normalen Hintergrundeditor Spielverb und Requisite eingestellt und bei 430 px wieder geöffnet. Beide Exporte sind bytegleich. Die entfernte Aktion lief in unverändertem ScummVM erst nach der Laufstrecke und ohne einen zusätzlichen Klick auf die Tür. Beide Station-7-Enden und der Kontrollspielstand blieben erhalten.
