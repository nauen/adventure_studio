# Sauberer Start des verwalteten Studios (5-SETUP / 5-BUILD)

**Container-Ablauf geprüft, keine formale Phasenabnahme.** Das vorhandene Dev-Container-Profil
wird aus einem leeren Cache im tatsächlich konfigurierten Container-Image
mit den dokumentierten Setup- und Startskripten gestartet. Das Image
und der gepinnte ScummC-Stand werden als Nachweis festgehalten. Ein
erneuter normaler Start darf keinen zweiten Server starten.

Die Arbeitsumgebung lädt Station 7 im normalen Studio, speichert am
Desktop, öffnet bei 430 px wieder und exportiert beide Male bytegleich.
Außerhalb des Containers spielt unverändertes ScummVM beide Enden des
entpackten Exports und behält den Kontrollspielstand. Das ergänzt den
[separaten Linux-Wheel-Nachweis](CLEAN_WHEEL_START_PLAN.md).

Geprüft wird die reproduzierte Container-Umgebung, nicht der
GitHub-Codespaces-Dienst, ein veröffentlichtes Installationspaket,
macOS, Windows oder die vollständige Freigabe.

## Nachweis im normalen Studio

[GitHub Actions mit Originalartefakt](https://github.com/nauen/adventure_studio/actions/runs/49008859548/artifacts/16631323367)
hat das unveränderte Setup aus einem leeren Cache mit dem im Projekt
konfigurierten Image ausgeführt. Es nutzte den ScummC-Stand
`2f61ce0f7b5051e920876dc4b71935dc99f38fff v6-walkbox-cost-abi2`.
Beim erneuten Start blieb der vorhandene Server auf Port 7860 aktiv.

Desktop und ein frischer 430-px-Browser speicherten dasselbe Projekt und
lieferten exakt dasselbe Spiel-ZIP:
`b62be5e1307e7b5c420b0e34edf2881702a105712ed355fc6cabc2fc3a10ae2f`.
Das entspricht bytegenau dem separaten Linux-Wheel-Nachweis. Aus dem
entpackten Archiv erreichte unverändertes ScummVM außerhalb des Containers
beide Station-7-Enden; der vorhandene Kontrollspielstand blieb unverändert.
Das Produkt, die Startskripte und der Export wurden für diesen
Vorbereitungszweig nicht geändert.
