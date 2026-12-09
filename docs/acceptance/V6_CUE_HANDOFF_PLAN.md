# Einen Hintergrundablauf an einen anderen übergeben

Im normalen Editor „Hintergrundabläufe“ soll eine abgeschlossene
Spielphase an einen ausgewählten anderen Ablauf übergeben können: Auf die
Diagnose folgt etwa die Auswertung, und diese sieht die Diagnose bereits
als beendet. Das unterscheidet „übergeben“ vom vorhandenen Start, der
einen weiteren Ablauf beginnen lässt und seinen Aufrufer fortsetzt.

## Konkreter Unterschied im nativen v6

[Gepinntes ScummC: `jumpToScript`, 0xD5](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L924-L925)
nimmt Startflags, ein Zielskript und eine Argumentliste. Im [unveränderten
ScummVM 2.8](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L925-L934)
beendet der Aufruf zuerst den aktuellen Slot, erst dann startet er das
Ziel. [Beim Beenden](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script.cpp#L834-L847)
werden auch slotgebundene Arrays freigegeben. Ein aktiver
Cutscene-/Escape-Override ist ausdrücklich ein Laufzeitfehler. Daher
keinen Sprung direkt innerhalb eines `cutscene`/`override`-Blocks
emittieren. Der erste Weg gehört in die eigenständige Definition des
Hintergrundablaufs, nicht in eine Objektaktion mit Szenensteuerung.
`killAllScriptsExceptCurrent` ist eine andere, globale Operation: Sie
[beendet sämtliche übrigen Slots](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script.cpp#L1068-L1075)
und würde auch unabhängige Abläufe und Studio-Infrastruktur treffen.
Nicht als Ersatz für die gezielte Übergabe verwenden.

## Kleinster vollständiger Nachweis

1. Im vorhandenen Ablaufeditor eine optionale letzte Aktion „An Ablauf
   übergeben“ hinzufügen. Auswahl nur mit denselben Gültigkeitsregeln wie
   beim normalen Start: Raumziele in ihrem Raum, spielweite Ziele von
   überall. Keine separaten Autorenfelder für Skriptnummern oder Flags.
   Beim Entfernen eines referenzierten Ziels denselben Schutz wie beim
   gewöhnlichen Start verwenden.
2. Quellablauf A ändert einen sichtbaren Spielwert und übergibt an B.
   B prüft nativ, dass A nicht mehr läuft, und zeigt genau den von A
   unmittelbar davor gesetzten Wert. Prüfalternative mit gewöhnlichem
   Start: B läuft, während A im Einstieg zu B noch aktiv ist. Nach dem
   Sprung läuft kein restlicher Quellschritt; ein unabhängiger Ablauf C
   setzt seinen Spielwert vor und nach der Übergabe weiter. Eine
   absichtliche A→B→A-Schleife ohne Pause darf nicht als gültige
   unmittelbare Kette exportieren; auch bestehende Startparameter und
   Raumgrenzen der Ziele unverändert prüfen.
3. Im normalen Desktop-Studio konfigurieren, bei 430 px wieder öffnen,
   Export vergleichen und genau dieses Spiel in unverändertem ScummVM
   prüfen. Bei einem vor der Übergabe durch die bestehende Stopp-Aktion
   abgebrochenen A darf B nicht starten. Bestehende Station-7-Route als
   Regression wiederverwenden, nicht neu erfinden.

Dieser Plan ist konfliktfreie Vorbereitung und noch keine Studio-Abnahme.
Die temporäre Bildprobe und ihre Zwischenformatdateien bleiben unberührt.

Die [isolierte Prüfszene](../../tests/fixtures/v6_cue_handoff.scc) hält das
Vergleichsbild bereit: links regulärer Start mit Rückkehr, rechts Übergabe
ohne Rückkehr, daneben der weiterlaufende Hintergrundablauf. Der [isolierte native Lauf](https://github.com/nauen/adventure_studio/actions/runs/48368047067/artifacts/16317040175)
bestätigt im unveränderten ScummVM beide Fälle. Nach gewöhnlichem Start
läuft und kehrt A zurück. Bei der Übergabe ist A vor dem Start von B
bereits beendet, der Wert 41 kommt an und C läuft unverändert zu Ende.
Das belegt den Laufzeitunterschied; der normale Studio-Autorenweg fehlt noch.

## Nachweis im regulären Studio

[Browser- und Laufzeitbeleg](https://github.com/nauen/adventure_studio/actions/runs/48371721555/artifacts/16318309952): Im normalen Stationsprojekt wurde „Danach an einen Ablauf übergeben“ mit dem Ziel Auswertung gespeichert. Das 430-Pixel-Projekt erzeugt denselben Export wie der Desktop. Unverändertes ScummVM belegt den Wert 41 beim Wechsel, keine Übergabe nach Abbruch, beide Enden und den unveränderten Kontrollspielstand.
