# Gerätesound als Ganzes wiederverwenden

Ein heruntergeladener SOUN-Block soll über **Gerätevarianten für einen
Raumsound** wieder als eine gemeinsame Sound-ID übernommen werden. Keine
manuelle Trennung nach Geräten. Der Vorschau- und Übernahmeschritt zeigt alle
erkannten Varianten, erlaubt alternativ die vorhandenen Einzeldateien und
verändert keine Tonquelle. Unterstützt sind die belegten ScummC- und
Studio-Linker-Formate. Dateien außerhalb dieser gut abgegrenzten Formate
bleiben im Inspektor als Originalblock verfügbar, werden aber nicht blind
als kompatible Soundquelle eingebettet.

**Abnahme:** Den bereits nativ geprüften AdLib/General-MIDI-SOUN aus dem
Station-7-Archiv über den normalen Inspektor entnehmen. Eine Kopie des
Raumsounds unter anderer ID anlegen, erneut öffnen und das aus Desktop sowie
430 px exportierte Spiel vergleichen. Im unveränderten ScummVM denselben
Interaktionsschritt einmal mit AdLib und einmal mit General MIDI abspielen:
Beide behalten den jeweils bereits gemessenen Ton. Ein ausgetauschter Block
oder ein neues Projekt erfordert eine neue Vorschau. Die vorherige
Einzeldatei-Zuweisung und beide Station-7-Enden bleiben erhalten.

## Nachweis im regulären Studio

[Browser- und Laufzeitnachweis](https://github.com/nauen/adventure_studio/actions/runs/48688348947/artifacts/16476492056): Raum 3/SOUN 1 im normalen
Spielpaket-Inspektor entnommen, als `RecoveredConsoleSignal` zusätzlich
gespeichert und Control → Door → Push darauf umgestellt. Die ursprüngliche
Sound-ID bleibt erhalten. Der neue Raumsound enthält beide ursprünglichen
Gerätespuren. Desktop und 430-Pixel-Ansicht öffnen dasselbe Projekt und
exportieren das exakt gleiche ZIP
(`026c913b15d0889ddc1543e89811e7e4c8a579f5482bc09b9280681a1e9a4b52`).

Unverändertes ScummVM spielt aus genau diesem ZIP im FluidSynth-Profil
General MIDI und im AdLib-Profil den anderen Prüfton. Beide ursprünglichen
Spielenden haben Exitcode 0; der Kontrollspielstand bleibt unverändert.
Roland, PC-Lautsprecher und andere Kombinationen sind damit nicht belegt.
