# Studio ohne Entwickler-Checkout starten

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


## Verwaltetes Apple-Silicon-Profil mit Linux-kompatiblen v6-Korrekturen

[Frische Installation und erneute Nutzung](https://github.com/nauen/adventure_studio/actions/runs/49724935644/artifacts/16965536926)
bestanden auf ARM64 die nativen Prüfungen für geometrische Laufbereiche und
klassische Kostüm-Tonmarken. Das Studio lief anschließend aus einem frischen
Wheel außerhalb des Quellverzeichnisses auf macOS 15.
[Station 7 am Desktop und bei 430 px](https://github.com/nauen/adventure_studio/actions/runs/49729038867/artifacts/16967267078)
wurde regulär geöffnet, gespeichert, erneut geöffnet und bytegleich exportiert.
ZIP SHA-256: `b62be5e1307e7b5c420b0e34edf2881702a105712ed355fc6cabc2fc3a10ae2f`.
Beide verlinkten Spieldateien wurden direkt mit den Dateien des
[unveränderten Linux-ScummVM-Tests](https://github.com/nauen/adventure_studio/actions/runs/49251932266/artifacts/16734442696)
verglichen: bytegleich; beide Enden und unveränderter Kontrollspielstand.
Das ist kein macOS-ScummVM-Test und keine formale Freigabe von 5-SETUP.
