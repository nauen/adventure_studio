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
