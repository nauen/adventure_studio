# Zwei Studio-Spiele in derselben ScummVM-Bibliothek

**Getrennte native Spielstände geprüft, vollständiger Installationsweg offen (E09).**

Ein eigener Name in der Spieleliste und getrennte Spielstände sind nicht
dasselbe wie eine neue Engine-Spielkennung. Der Stock-Interpreter darf
die beiden v6-Pakete weiterhin über sein vorhandenes SCUMM-Spielprofil
erkennen. Ein Bibliothekseintrag hat laut
[ScummVM-Dokumentation](https://docs.scummvm.org/en/v2.9.0/advanced_topics/command_line.html)
eine eigene ID und Beschreibung. ScummVM v2.9.0
[sucht Spielstände anhand der Eintrags-ID](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/metaengine.cpp#L525-L544).
Das ist noch kein Beleg, dass der gesamte Installationsweg mit zwei
Studio-Exporten funktioniert. Insbesondere kann
[`--add` einen gleichen erkannten Eintrag überspringen](https://github.com/scummvm/scummvm/blob/v2.9.0/base/commandLine.cpp#L1547-L1568).

## Kleinster Nachweis im normalen Ablauf

1. Zwei unveränderte, bereits im Studio erzeugte ZIPs mit unterschiedlichen
   Spielinhalten (Station 7 und Professor) anhand ihrer Prüfsummen entpacken.
   Je ein Spielverzeichnis, eine gemeinsame frische ScummVM-Bibliothek und ein
   gemeinsames leeres Spielstandverzeichnis verwenden. Kein Zugriff auf
   persönliche ScummVM-Einstellungen.
2. Erstes Spiel über „Spiel hinzufügen“ registrieren. Die Anzeige im normalen
   Fenster „Spieloptionen“ eindeutig benennen und die ID ändern, bevor ein
   Spielstand entsteht. Dasselbe für das zweite Spiel. Beide Anzeigenamen,
   IDs und tatsächlich geöffneten Startbilder dokumentieren. Eine manuell
   erzeugte INI kann den Engine-Mechanismus separat prüfen, ersetzt aber
   nicht diese Installationsprobe.
3. In beiden Spielen im selben Slot einen Spielstand mit eindeutigem Namen
   erstellen. Datei, Slot, Name und Zuordnung pro ID im gemeinsam genutzten
   Pfad prüfen. Spiel A nach Speichern von Spiel B erneut laden und den
   erwarteten Raum oder Inventarzustand verifizieren; anschließend Spiel B
   laden und prüfen, dass sein Zustand unverändert ist.
4. Beide ZIP-Prüfsummen, beide sichtbaren Bibliothekseinträge und die beiden
   Ladeergebnisse sichern. Ohne Nachweis keine Freigabe und kein neues
   Engine-Spielprofil behaupten.

Falls der normale Dialog einen zweiten Eintrag nicht zulässt, den genauen
Wortlaut und die GUI-Schrittfolge sichern. Erst dann über eine unterstützte
Installationshilfe entscheiden. Die Produktphasen und Release-Regeln
bleiben unverändert.

## Getrennte native Spielstände nachgewiesen

[Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/49300664672/artifacts/16759226506)
öffnet die beiden Originalexporte mit verschiedenen Einträgen in derselben
frischen Konfiguration. Beide Spiele erzeugen im gemeinsamen Ordner einen
eigenen Spielstand im Slot 1. Der zweite Spielstand ändert den ersten nicht.
Beide Einträge verwenden dasselbe vorhandene Engine-Profil.

Der Test hat die Einträge in der Testkonfiguration vorgegeben. Er belegt
noch nicht, dass die Registrierung über „Spiel hinzufügen“ oder das erneute
Laden verschiedener sichtbarer Spielzustände im normalen Ablauf funktioniert.
