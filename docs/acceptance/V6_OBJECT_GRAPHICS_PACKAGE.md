# Objektbild und Tiefenmasken gemeinsam wiederverwenden

Im Export-Inspektor ein Spielpaket öffnen, Raum, Objekt und Bildzustand
wählen und **Objektbild mit vorhandenen Tiefenmasken als ZIP herunterladen**
anklicken. Im vorhandenen Objektbildeditor den Zielzustand wählen, das
Paket prüfen und ausdrücklich übernehmen. Das ersetzt Bild und Masken nur
in diesem Zustand. Ein einzelnes BMP oder PNG behält vorhandene Masken.
Palettenplätze, Bildgröße und Masken werden geprüft; das Paket enthält
weder Skripte noch Spielregeln. Transparente Bildschirmeinblendungen
bleiben separat.

## Nachweis im Studio und im Spiel

Quelle ist der [bereits verlinkte Export](https://github.com/nauen/adventure_studio/actions/runs/48625749837/artifacts/16443338604)
des R07-Hafenraums. Die 64 × 48 Pixel des offenen Vorhangbilds und
seine native ZP01 wurden im normalen Desktop-Studio als Paket entnommen.
Im vorbereiteten Zielzustand waren Pixel geändert und die Maske fehlte.
Beides wurde gemeinsam wiederhergestellt. Das Grundbild, dessen Maske
und der restliche Raum blieben unverändert.

Der [erneute Browser- und ScummVM-Lauf](https://github.com/nauen/adventure_studio/actions/runs/49588464046/artifacts/16902777620)
bestätigt bytegleiche Projekt- und Spieldateien am Desktop und bei 430 px.
Beide verlinkten Spieldateien stimmen überdies bytegenau mit dem
ursprünglichen Export überein. Unverändertes ScummVM hat den Schlüssel
aufgenommen, den blockierten Durchgang vor dem Öffnen geprüft und danach
den Keller erreicht. Das ist ein Spieltest des R07-Raums, keine Abnahme
aller Leuchtturm-Enden und keine neue Messung der sichtbaren Verdeckung.

- Studio-Spiel-ZIP (beide Ansichten): `dc75dac8307950a7339f0ddeac3c07b31b6c2cc0dfba91d8827d9ae143fa68c6`
- Objektgrafikpaket: `f8bf2e6b3c5124193c55dee798642c2ff4964ab40f5d3145f5f2972302b73d1e`
