# Studio ohne Entwickler-Checkout starten

## Aktueller 5-SETUP-Abnahmenachweis

[Ubuntu 24.04 / Python 3.12](https://github.com/nauen/adventure_studio/actions/runs/50203049169/job/154828790665): Das [aktuelle Wheel](https://github.com/nauen/adventure_studio/actions/runs/50203049169/artifacts/17185268659) wurde in
einer frischen Umgebung installiert. Das dokumentierte Linux-Profil
(`.devcontainer/install-scummc.sh`) wurde separat mit leerem Home erstellt.
Der Server startete außerhalb des Checkouts und ohne `PYTHONPATH`.
Das vorhandene Station-7-Projekt ließ sich regulär am Desktop und Handy
öffnen und bytegleich exportieren. Der [exakte Download](https://github.com/nauen/adventure_studio/actions/runs/50203049169/artifacts/17185982552) bestand
in unverändertem ScummVM inklusive beider Enden und Kontrollspielstand.
Der Nachweis gilt für die Wheel-Distribution plus separaten Compiler.
Kein Beleg für einen veröffentlichten Installer oder eine Offline-Installation.

## Aktueller 5-BUILD-Abnahmenachweis

Der [zweite unabhängige Ubuntu-Runner](https://github.com/nauen/adventure_studio/actions/runs/50206794888/job/154841146195) installierte exakt dasselbe
Wheel, verifizierte den Compiler neu und exportierte dieselbe Station 7.
Beide GitHub-Runner und der erfolgreiche Wiederholungsexport nach einem
absichtlich falschen Compilerpfad lieferten exakt dasselbe ZIP:

`b62be5e1307e7b5c420b0e34edf2881702a105712ed355fc6cabc2fc3a10ae2f`

Beim falschen Pfad benannte der Editor die fehlende ScummC-Toolchain,
ohne ein Teil-ZIP auszugeben. Die [Export- und Spielbelege](https://github.com/nauen/adventure_studio/actions/runs/50206794888/artifacts/17187337496)
enthalten den reparierten Export sowie die beiden Enden und den
unveränderten Kontrollspielstand in Stock ScummVM.

## Frühere Plattformnachweise

**Linux-Paketstart, regulärer Export und Spielnachweis geprüft.**
Das installierte Python-Paket enthält jetzt dieselbe Startgeschichte
wie das Beispiel im Repository. Es braucht keinen Checkout zur Laufzeit.
Der kleine Test verhindert, dass die beiden Fassungen auseinanderlaufen.

[GitHub Actions](https://github.com/nauen/adventure_studio/actions/runs/48940468876/artifacts/16603100859) installierte das unveränderte Wheel in einer
frischen Python-3.12-Umgebung unter Ubuntu. Das Studio lief außerhalb des
Checkouts ohne PYTHONPATH. Im normalen Studio wurde dieselbe gespeicherte
Station 7 am Desktop (1440 px) und am Handy (430 px) geöffnet und mit der
separaten kompatiblen, gepinnten ScummC-Toolchain exportiert. Die beiden
Spiel-ZIPs sind bytegleich:

- SHA-256 des Spiels: `b62be5e1307e7b5c420b0e34edf2881702a105712ed355fc6cabc2fc3a10ae2f`
- Unverändertes ScummVM bestätigt beide Enden und den Kontrollspielstand.

## macOS (Apple Silicon): Start und Projekt-Roundtrip

[GitHub Actions auf macOS 15 mit Python 3.12](https://github.com/nauen/adventure_studio/actions/runs/49263108241/artifacts/16740336868)
hat das Wheel in einer leeren Umgebung installiert und das Studio
außerhalb des Checkouts ohne PYTHONPATH gestartet. Station 7 ließ sich
im normalen Studio öffnen, speichern und bei 430 px wieder öffnen;
der vollständige gespeicherte Projektinhalt blieb identisch.

## Native Ausgabedateien unter macOS

[Der separate macOS-Exportlauf](https://github.com/nauen/adventure_studio/actions/runs/49273358804/artifacts/16743823308)
baute den gepinnten ScummC-Compiler und Linker als native ARM64-Programme.
Die historische Konfiguration erhielt im Test die fehlende Erkennung für
Little-Endian-ARM64; die Compiler- und Linkerlogik blieb unverändert.
Das installierte Studio exportierte Station 7 bei 1440 und 430 Pixeln
bytegleich. Das vollständige ZIP und beide Spieldateien stimmen bytegenau
mit dem [in unverändertem ScummVM geprüften Linux-Export](https://github.com/nauen/adventure_studio/actions/runs/49251932266/artifacts/16734442696)
überein. ScummVM selbst lief in dieser Gegenprobe unter Linux, nicht auf macOS.

Der Nachweis gilt für diesen separat gebauten Compiler und dieses
Spiel. Kein veröffentlichter Installer, keine Offline-Installation,
kein Nachweis für Windows oder Intel-Macs.
