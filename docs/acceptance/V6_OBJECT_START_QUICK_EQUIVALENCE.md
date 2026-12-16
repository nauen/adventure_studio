# Bestehender Direktauslöser und ScummC startObject2

Kein weiteres Steuerelement nur für einen Compiler-Namen anlegen. Der
normale Interaktionsschritt „Andere Objektaktion auslösen“ startet eine
ausgewählte Aktion eines anderen Raumobjekts ohne Player-Klick.

Der [Compiler](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L813-L817)
kennt `startObject2` (0xBE). Im
[unveränderten v6-Interpreter](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L1012-L1030)
rufen beide Varianten dieselbe Funktion auf: Bei `startObject(2,...)`
ist das erste Flag aus und das zweite an, genau wie bei `startObject2`.
Das Studio nutzt 0x60 mit Flag 2 und fester Argumentliste. Es emittiert
nicht 0xBE und bietet keine freien Parameter oder beliebige Starts an.
Ein zweiter Auslöser während einer laufenden Aktion bleibt gesperrt.

Der [Station-7-Nachweis](https://github.com/nauen/adventure_studio/actions/runs/48052844313/artifacts/16164308968)
enthält den normal authorierten, gespeicherten und wieder geöffneten
Export. Dessen Bericht und ScummVM-Bericht haben identische Hashes für
die Projektdatei, ZIP und drei Mitglieder. Das entschlüsselte
`tentacle.001` enthält direkt vor Opcode 0x60 die Stapeloperanden
Flag 2, Objekt 29 („Alarm ausloesen“), Aktion 9 (Pull), die drei Argumente
9/29/0 und deren Anzahl. Der Test bestätigt den Fremdstart, dass der
zweite Start die Aktion nicht neu beginnt, beide Enden und den
unveränderten Kontrollspielstand.

Als funktional teilweise belegt einordnen, nicht als direkten Nachweis
des alternativen Opcodes oder unbeschränkter Argumente. Der vorhandene
Studio-Weg deckt die Kernhandlung bereits ab; hier keine zweite UI.
