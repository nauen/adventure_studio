# Phase 5, 5-SETUP: Adventure Studio frisch starten

Der Nachweis nutzt das im Repository konfigurierte Dev-Container-Image
mit unveränderten Startbefehlen und leerem Compiler-Cache. Kein manuell
gestarteter Studio-Prozess, kein Compilerpfad von Hand und kein API-Schlüssel.

1. Das festgelegte Dev-Container-Image in einer frischen CI-Umgebung starten
   und auf beide vorhandenen Lebenszyklus-Hooks warten.
2. Im Browser den bereits eingetragenen Compiler und ein vorhandenes
   Leuchtturm-Projekt prüfen. Das Spiel ohne Eingabe eines Compilerpfads
   herunterladen.
3. Die beiden nativen Spieldateien byteweise gegen den unabhängig in
   Stock ScummVM geprüften [Leuchtturm-Export](https://github.com/nauen/adventure_studio/actions/runs/47676980069/artifacts/15999605940)
   prüfen. Container-Image, Compilerstand und Projekt/Export-Hashes im
   Nachweis festhalten.

Das prüft die tatsächliche Container-Konfiguration, aber nicht die Anmeldung
oder Portweiterleitung eines persönlichen Codespaces. Es ist kein öffentliches
Release und kein Nachweis für eine andere Installation auf macOS oder Windows.

## Verifizierter Teilablauf

Der [erste frische Containerlauf](https://github.com/nauen/adventure_studio/actions/runs/47706380309)
scheiterte beim Compiler-Setup am fehlenden Schlüssel des vorinstallierten
Yarn-Archivs. [Der Startfix](https://github.com/nauen/adventure_studio/pull/709)
verwendet nur für die Installation die signierte Debian-Basisquelle, ohne
globale Paketquellen oder die Signaturprüfung zu verändern.

[Der bestätigte Neuversuch](https://github.com/nauen/adventure_studio/actions/runs/47707062309/artifacts/16011797272)
startete das konfigurierte Image mit den bestehenden Lifecycle-Hooks.
Der Browser öffnete Leuchtturm mit dem vorbelegten Compiler. Der Download
war bytegleich mit dem früheren Entwicklungs-ZIP; die nativen Dateien
stimmen zusätzlich exakt mit dem im unveränderten ScummVM gespielten
Spielerpaket überein.

- Container-Image-ID: `sha256:b5ef87142a7a86e3f85003bd15304e70b5dd629a12b476eb2c912425d0913925`
- Studio-Projekt: `dce87b23168ada71954bac4bc1acb7741782074bf214e92b0dfccde3be21e993`
- Neu erzeugtes ZIP: `831ade63c4e38ae1649b1b4e509c514698dfcf188b8b61045de0532c1ab6945e`

Die Ports eines persönlichen Codespaces und die endgültige Distribution
bleiben separat zu prüfen.
