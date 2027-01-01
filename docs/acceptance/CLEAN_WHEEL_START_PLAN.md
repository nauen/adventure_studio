# Studio ohne Entwickler-Checkout starten

## Aktueller Releasekandidat (#1079)

**[Ein gemeinsamer Download: Wheel, Compiler-Setup und vier Originalspiele](https://github.com/nauen/adventure_studio/actions/runs/53198657379/artifacts/18424473548).**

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
Sprach-/KI-Zugriff ist separat installierbar und nicht für bestehende Spiele nötig.

### Aktuelle technische Qualifikation

[Vier unabhängige saubere Installationen und reguläre Exporte](https://github.com/nauen/adventure_studio/actions/runs/53196814382)
mit demselben Wheel, ohne Entwickler-Checkout/PYTHONPATH, echter
Compiler-Setup aus genau demselben Produktstand
`c0affa08c0adf33965b7ea63cf9bc5da467db09a`.
Alle vier Originalprojekte geöffnet, äquivalent gespeichert und wieder
geöffnet; Desktop/430px-ZIPs bytegleich. Die drei nativen Anfangs-
Übergangsänderungen gegenüber älteren Spiel-ZIPs wurden vollständig
nachgespielt, nicht als identische Dateien ausgegeben. Das Sternzeichen
war unverändert bytegleich und wurde ebenfalls erneut durchgespielt.

[Leuchtturm](https://github.com/nauen/adventure_studio/actions/runs/53198657379/artifacts/18424843600) ·
[Professor](https://github.com/nauen/adventure_studio/actions/runs/53196814382/artifacts/18424617113) ·
[Station 7](https://github.com/nauen/adventure_studio/actions/runs/53196814382/artifacts/18424347762) ·
[Sternzeichen](https://github.com/nauen/adventure_studio/actions/runs/53196814382/artifacts/18424945798).
Das finale [Distributionsarchiv](https://github.com/nauen/adventure_studio/actions/runs/53198657379/artifacts/18424473548) wurde anhand beider enthaltenen
Manifeste und aller inneren nativen Dateien erneut geprüft.

Wheel-SHA256 `e4c3e5d1e078b70416a0aa8a7346e1d752c83c1afd00f9a7e85de715eae4aaed`;
äußeres Downloadarchiv-SHA256
`9d05bc6b6c79d8c5a1894b8110fcd52d0fc33b1b8b4e7be1d8d974c5db9b47ec`.
Künstlerischer Gesamtvergleich und ungeführter Ersttest sind keine technische
Installationsabnahme.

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
