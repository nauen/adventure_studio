# ScummC v6: Ton und andere Ressourcen für eine Szene vorbereiten

## Autorenschritt

In Station 7 soll ein Autor einen eigenen Ton im Technikgang schon beim
Vorbereiten des Alarms laden können, ohne dass er hörbar startet. Eine
zweite normale Interaktion spielt anschließend denselben Ton. Die
Ladeaktion gehört zu den nativen Interaktionen beim Ton, nicht in eine
Opcode-Liste oder einen Expertenmodus. Verwendet wird zunächst ein
bereits im Raum zugewiesener Soundeffekt mit stabilem Ressourcenbezug;
Stimmen im separaten Spracharchiv werden dadurch nicht abgedeckt.

Beim Export für beide Aktionen denselben vom Compiler verlinkten Ton
referenzieren. Ein bis dahin unbenutzter VOC dient als Nachweis; kein
bereits gebooteter Ton und keine Umdeutung von „Sound starten“. Die
vorhandene ScummC-Startvorlage lädt und sperrt den Startraum intern. Das
ist kein Nachweis für eine vom Autor frei platzierbare Lade-/Sperraktion.

## Eine Familie prüfen, Varianten getrennt belegen

[ScummC 0x9B](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L315-L370)
und [ScummVM 2.8.0](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L1775-L1879)
bündeln diese Befehle in einem Handler:

| Referenz | Laden | Halten / Freigeben | Zum Verdrängen vormerken |
| --- | --- | --- | --- |
| Ton | `loadSound` | `lockSound` / `unlockSound` | `nukeSound` |
| Kostüm | `loadCostume` | `lockCostume` / `unlockCostume` | `nukeCostume` |
| Raum | `loadRoom` | `lockRoom` / `unlockRoom` | `nukeRoom` |
| Globales Skript | `loadScript` | `lockScript` / `unlockScript` | `nukeScript` |

`nuke` in dieser Tabelle setzt einen Verdrängungszähler. Es stoppt
keinen Ton und löscht keine Datei. [Die Speicherverwaltung](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/resource.cpp#L1079-L1123)
gibt erst bei Speicherdruck geeignete, weder gesperrte noch in Benutzung
befindliche Ressourcen frei. Sperre und Freigabe nicht allein aus einer
erfolgreich gespielten Szene ableiten. `loadCharset` / `nukeCharset`
sowie `loadFlObject` haben eigene Pfade und bleiben getrennt.

## Kleine, getrennte Belege

1. Im normalen Editor Ladeaktion und anschließenden Start hinzufügen,
   speichern, am Telefon wieder öffnen und denselben ZIP-Export erhalten.
   Den Ton in der Routine und den Start getrennt wiedererkennen.
2. Im unveränderten ScummVM die echte `resource`-Spur und PCM aufnehmen.
   Anhand des verlinkten Ressourcenindex ausschließlich den Testton
   zählen. Mit Ladeaktion: `loadResource` während der Vorbereitung,
   dabei kein Ton, später hörbarer Start. Gegenprobe ohne Ladeaktion:
   keine erste physische Ladung während der Vorbereitung, dafür beim
   normalen ersten Start. Skin/Palette, andere Tonslots und ein
   `ensureResourceLoaded` auf schon geladene Daten zählen nicht als Beleg.
   [Die Laufzeit unterscheidet Abfrage und physisches Laden](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/resource.cpp#L593-L646).
3. Für Sperren und Verdrängung eine separat beobachtete Speicherfolge
   mit Ausnutzung der Stock-Ressourcenspur verwenden; keine unterstellte
   sofortige Freigabe. Andere Ressourcenarten erst eintragen, wenn ihre
   eigene normale Autorwahl, Speicherung und native Wirkung belegt sind.

Plan und Quellabgleich, noch keine Produktabnahme.
