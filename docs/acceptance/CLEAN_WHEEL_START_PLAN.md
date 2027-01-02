# Studio ohne Entwickler-Checkout starten

## Aktueller Releasekandidat (#1087)

**[Ein gemeinsamer Download: Wheel, Compiler-Setup und vier Originalspiele](https://github.com/nauen/adventure_studio/actions/runs/53250912819/artifacts/18446369015).**

Zum Spielen genügt ScummVM: eines der mitgelieferten Spiel-ZIPs in einen
eigenen Ordner vollständig entpacken und in ScummVM hinzufügen.
Die .000, .001 und eine vorhandene .sou bleiben zusammen.

**Lokales Studio (verifiziert: Ubuntu 24.04 / Python 3.12).**
Auf einem minimalen Ubuntu mit Python 3.12 ggf. zuerst venv und Git
installieren; Internet und sudo sind für Compiler-Abhängigkeiten nötig.

```bash
sudo apt-get update && sudo apt-get install python3.12-venv git
```

Im vollständig entpackten Releasekandidaten:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install './adventure_studio-0.1.0-py3-none-any.whl[studio]'
bash .devcontainer/install-scummc.sh
export ADVENTURE_STUDIO_SCUMMC="$HOME/.cache/adventure-studio/scummc-v6-walkbox-cost-abi2"
python -m adventure_studio.studio_gradio
```

Im Browser `http://127.0.0.1:7860` öffnen; unter **Gemeinsames Studio-Projekt**
die gewünschten .studio.json-Datei auswählen. **Native Interaktionsabläufe →
Natives SCUMM-ZIP bauen** erzeugt das spielbare ZIP. Änderungen als eigenes
Studio-Projekt speichern. Der private [Codespaces-Start](../../README.md#gradio-studio-erste-lokale-vorschau)
bleibt eine Alternative im Browser. Kein universeller Installer oder Offline-Setup;
der aktuelle lokale Kandidat wurde unter Ubuntu geprüft. Optionaler
Sprach-/KI-Zugriff ist separat installierbar und nicht für bestehende Spiele nötig. Für eigene PCM-WAV-Aufbereitung lokal FFmpeg installieren (`sudo apt-get install ffmpeg`); der WAV-Grundtest im installierten Wheel ist abgenommen. START-HERE.txt enthält einen kurzen spoilerfreien Spieltest-Leitfaden.

### Aktuelle technische Qualifikation

[Vier unabhängige saubere Installationen und reguläre Exporte](https://github.com/nauen/adventure_studio/actions/runs/53250912819)
mit demselben Wheel, ohne Entwickler-Checkout/PYTHONPATH, echter
Compiler-Setup aus genau demselben Snapshot `397a81c884c88a012766d7109ff8547e0ffed5f5`.
Alle vier neuesten Originalprojekte geöffnet, äquivalent gespeichert und
wieder geöffnet; Desktop/430px-ZIPs bytegleich. Auch die jeweils zuvor
abgenommenen Spiel-ZIPs, Projektdateien und die inneren nativen Dateien
sind bytegleich. Alle vier vollständigen Spielwege dennoch frisch
in unverändertem ScummVM gespielt.

| Originalprojekt | Spiel und editierbares Studio-Projekt | Vollständige Spielabnahme |
| --- | --- | --- |
| Das Geheimnis des Leuchtturms | [Download](https://github.com/nauen/adventure_studio/actions/runs/53250912819/artifacts/18446797381) | [Rettung, Dialog, Stimmen, Brandung und Rätsel](https://github.com/nauen/adventure_studio/actions/runs/53250912819/artifacts/18446654278) |
| Der verschwundene Professor | [Download](https://github.com/nauen/adventure_studio/actions/runs/53250912819/artifacts/18446733147) | [Drei Ermittlungswege, beide Schlussbilder und Enden](https://github.com/nauen/adventure_studio/actions/runs/53250912819/artifacts/18447301562) |
| Notfall auf Station 7 | [Download](https://github.com/nauen/adventure_studio/actions/runs/53250912819/artifacts/18446004976) | [Normal und Escape aus demselben Kontrollspielstand](https://github.com/nauen/adventure_studio/actions/runs/53250912819/artifacts/18447207964) |
| Das letzte Sternzeichen | [Download](https://github.com/nauen/adventure_studio/actions/runs/53250912819/artifacts/18447256224) | [Fünf Räume, Ruths Okularübergabe, wiederkehrender Meridianton und Kometenfinale](https://github.com/nauen/adventure_studio/actions/runs/53250912819/artifacts/18446852202) |

Das finale [Distributionsarchiv](https://github.com/nauen/adventure_studio/actions/runs/53250912819/artifacts/18446369015) wurde anhand beider
enthaltenen Manifeste und aller inneren nativen Dateien erneut geprüft.
Wheel-SHA256 `38070ba79fcfce963c2d76d4bf3cfa1a3c33478407b31dd3808b836cb5e20bf1`;
äußeres Downloadarchiv-SHA256 `370c2ac6aad46d2ae54c68bc138c9082c81cd3fb6455494a89fd847042395a3d`.
Künstlerischer Gesamtvergleich und ungeführter Ersttest sind keine technische
Installationsabnahme. [Historische Distribution #1082](https://github.com/nauen/adventure_studio/actions/runs/53231301875/artifacts/18438134887) · [Historische Distribution #1079](https://github.com/nauen/adventure_studio/actions/runs/53198657379/artifacts/18424473548).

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
