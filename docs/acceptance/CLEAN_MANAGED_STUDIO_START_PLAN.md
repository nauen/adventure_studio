# Sauberer Start des verwalteten Studios (5-SETUP / 5-BUILD)

**Vorbereitung, keine formale Abnahme.** Das vorhandene Dev-Container-Profil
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
