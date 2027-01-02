# Studio ohne Entwickler-Checkout starten

## Aktueller Releasekandidat (#1092)

**[Ein gemeinsamer Download: Studio, Compiler-Setup und vier Originalspiele](https://github.com/nauen/adventure_studio/actions/runs/53273398603/artifacts/18456965947).**

Zum Spielen genügt ScummVM: eines der mitgelieferten Spiel-ZIPs in einen
eigenen Ordner vollständig entpacken und in ScummVM hinzufügen.
Die .000, .001 und eine vorhandene .sou bleiben zusammen.

**Lokales Studio (verifiziert: Ubuntu 24.04 / macOS 15 Apple Silicon,
Python 3.12).** Alle Dateien vollständig in einen frischen Ordner
entpacken. Falls noch nicht installiert:

- Ubuntu: `sudo apt-get update && sudo apt-get install python3.12-venv git`.
- Apple Silicon: Xcode Command Line Tools (`xcode-select --install`),
  [Homebrew](https://brew.sh/) und `brew install python@3.12`.

Im Terminal im entpackten Release-Ordner:

```bash
bash Start-Studio.sh
```

Der Start prüft das Studio-Paketmanifest, installiert das Wheel in eine
eigene lokale `.studio-venv` und richtet den gepinnten, ABI-geprüften
ScummC-Compiler separat ein. Internet und die jeweiligen
Build-Abhängigkeiten sind beim ersten Setup nötig; erkannte Installationen
werden geprüft und wiederverwendet. Unbekannte Compilerprofile werden
nicht überschrieben. Das Studio läuft nur lokal auf
`http://127.0.0.1:7860`. Unter **Gemeinsames Studio-Projekt** die
gewünschte .studio.json laden; **Native Interaktionsabläufe → Natives
SCUMM-ZIP bauen** erzeugt das spielbare ZIP. Änderungen als eigenes
Studio-Projekt speichern. Terminal zum Beenden geöffnet lassen.

Der private [Codespaces-Start](../../README.md#gradio-studio-erste-lokale-vorschau)
bleibt eine Alternative im Browser. Kein universeller Installer oder
Offline-Setup. Optionaler Sprach-/KI-Zugriff ist separat installierbar und
nicht für bestehende Spiele nötig. Für eigene PCM-WAV-Aufbereitung lokal
FFmpeg installieren (`sudo apt-get install ffmpeg` bzw. `brew install ffmpeg`).
START-HERE.txt enthält eine kurze spoilerfreie Spieltest-Anleitung.

### Aktuelle technische Qualifikation

[Vier unabhängige saubere installierte Starts und reguläre Exporte](https://github.com/nauen/adventure_studio/actions/runs/53273398603)
mit demselben Wheel, ohne Entwickler-Checkout/PYTHONPATH, echter
Compiler-Setup aus genau demselben Snapshot `2143c17671cdef0b78c3e2d6757748411492b08b`.
Alle vier neuesten Originalprojekte geöffnet, äquivalent gespeichert
und wieder geöffnet; Desktop/430px-ZIPs bytegleich. Die zuvor
akzeptierten Projektdateien, Spiel-ZIPs und inneren nativen Dateien sind
bytegleich; alle vier vollständigen Spielwege frisch in unverändertem
ScummVM 2.8.0 unter Linux geprüft.

| Originalprojekt | Spiel und editierbares Studio-Projekt | Vollständige Spielabnahme |
| --- | --- | --- |
| Das Geheimnis des Leuchtturms | [Download](https://github.com/nauen/adventure_studio/actions/runs/53273398603/artifacts/18456137611) | [Rettung, Dialog, Stimmen, Brandung und Rätsel](https://github.com/nauen/adventure_studio/actions/runs/53273398603/artifacts/18455847558) |
| Der verschwundene Professor | [Download](https://github.com/nauen/adventure_studio/actions/runs/53273398603/artifacts/18456033522) | [Drei Ermittlungswege, beide Schlussbilder und Enden](https://github.com/nauen/adventure_studio/actions/runs/53273398603/artifacts/18456840466) |
| Notfall auf Station 7 | [Download](https://github.com/nauen/adventure_studio/actions/runs/53273398603/artifacts/18455947727) | [Normal und Escape aus demselben Kontrollspielstand](https://github.com/nauen/adventure_studio/actions/runs/53273398603/artifacts/18456258075) |
| Das letzte Sternzeichen | [Download](https://github.com/nauen/adventure_studio/actions/runs/53273398603/artifacts/18456895835) | [Acht Räume, drei Kapitel, Kinoeinstellungen, Rollenstimmen und echter Spieler-Save/Load](https://github.com/nauen/adventure_studio/actions/runs/53273398603/artifacts/18456481741) |

Nach der Rettung in Sternzeichen im realen ScummVM-Menü gespeichert,
Prozess vollständig beendet, exakt dieselbe Spielausgabe neu gestartet,
Slot 1 geladen. Acht Gegenstände und gelöster Funkzustand erhalten,
Schlüsselhinweis erneut vollständig sichtbar gelesen, danach ins Morgenarchiv,
Rückweg und abgeschlossenes Sternbuch-Ende. Spielstand-SHA256
`8fab2974007fa935861403ad75879fd828fde53b41fc81fa9faac5318f640959`.

Auf Apple Silicon lief dasselbe Startskript; scc, sld und cost sind
native ARM64-Programme. [Mac-Autorenbearbeitung und Export](https://github.com/nauen/adventure_studio/actions/runs/53273398603/artifacts/18455698820):
ursprüngliche Desktop-/Mobilprojekte und ZIPs bytegleich mit Sternzeichens
Linux-Export, geänderter Sternbuch-Rätseltitel in gesonderter Kopie
gespeichert, mobil erneut geöffnet und eigenständig exportiert,
verwaltetes Compilerprofil beim erneuten Start geprüft.
[Exportbericht](https://github.com/nauen/adventure_studio/actions/runs/53273398603/artifacts/18456341537).
Bearbeitetes Projekt-SHA256 `b10c653fd4cb6f28d84d0de3b347a818b99cd069af1489fbae2636375a5896f4`;
bearbeiteter Spiel-ZIP-SHA256 `2f2ada8a6c3498149435e81755377fdbeeecfbfbd3f96ac17cea89b02f8a3566`.
Die Mac-Runtime wurde nicht als gespielter Mac-ScummVM-Nachweis ausgegeben;
stattdessen ist das unveränderte Mac-Spiel-ZIP exakt gleich dem unter
Linux gespielten. Kein Anspruch auf Intel-Mac oder Windows.

Das finale [Distributionsarchiv](https://github.com/nauen/adventure_studio/actions/runs/53273398603/artifacts/18456965947)
wurde anhand beider enthaltener Manifeste, aller vier Spiel-/Projekt- und
inneren tatsächlich gespielten nativen Dateien, aller acht tatsächlichen
End-/Wegbelege, Spielstand und Mac-Bericht erneut geprüft.
Wheel-SHA256 `641e27858c3318d27ef3bf522e519d873002ade93f6ee84bf41ca4206def4b85`;
äußeres Downloadarchiv-SHA256 `5095f16bfe6cb8a7c7244f83826ab9a401d88c05aa7ebf5860ce56728abf0857`.
Künstlerischer Gesamtvergleich und ungeführter Ersttest sind keine technische
Installationsabnahme. [Historische Distribution #1090](https://github.com/nauen/adventure_studio/actions/runs/53265316547/artifacts/18453260534) ·
[Historische Distribution #1087](https://github.com/nauen/adventure_studio/actions/runs/53250912819/artifacts/18446369015) ·
[Historische Distribution #1082](https://github.com/nauen/adventure_studio/actions/runs/53231301875/artifacts/18438134887) ·
[Historische Distribution #1079](https://github.com/nauen/adventure_studio/actions/runs/53198657379/artifacts/18424473548).

## Historischer 5-SETUP-Abnahmenachweis

[Ubuntu 24.04 / Python 3.12](https://github.com/nauen/adventure_studio/actions/runs/50203049169/job/154828790665): Das [damalige Wheel](https://github.com/nauen/adventure_studio/actions/runs/50203049169/artifacts/17185268659) wurde in
einer frischen Umgebung installiert. Das dokumentierte Linux-Profil
(`.devcontainer/install-scummc.sh`) wurde separat mit leerem Home erstellt.
Der Server startete außerhalb des Checkouts und ohne `PYTHONPATH`.
Das vorhandene Station-7-Projekt ließ sich regulär am Desktop und Handy
öffnen und bytegleich exportieren. Der [exakte Download](https://github.com/nauen/adventure_studio/actions/runs/50203049169/artifacts/17185982552) bestand
in unverändertem ScummVM inklusive beider Enden und Kontrollspielstand.
Der Nachweis gilt für die Wheel-Distribution plus separaten Compiler.
Kein Beleg für einen veröffentlichten Installer oder eine Offline-Installation.

## Historischer 5-BUILD-Abnahmenachweis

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
