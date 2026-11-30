# Adventure Studio – verbindliche Produktroadmap

**Stand: 29.11.2026.** Diese Datei steuert die Produktreihenfolge, nicht
den aktuellen PR oder CI-Zustand. Das einzige aktive Paket mit Jetzt,
Offen, Blocker und Danach steht in [PROJECT_STATUS.md](PROJECT_STATUS.md).
Das unveränderliche Ziel steht in [PRODUCT_VISION.md](PRODUCT_VISION.md),
die technische Abdeckung in [SCUMM_V6_CAPABILITIES.md](SCUMM_V6_CAPABILITIES.md).

## Erster Produktmeilenstein

Ein vollständiges, im regulären Studio-Workflow erstelltes, speicherbares,
mehrraumiges klassisches Point-and-Click-Adventure mit eigener Grafik,
NPCs, Inventar, Rätseln, Dialogen und erreichbarem Spielende; nativer
SCUMM-v6-Export ohne Zusatzruntime, spielbar in unverändertem ScummVM.
Ein Testspiel ist Entwicklungsmittel, keine Einschränkung des Endziels.

## Verbindliche Reihenfolge bis zum Referenzadventure

Vorhandene Fähigkeiten verwenden, nicht neu implementieren. Die Matrix
ist kein linearer Backlog. Je Schritt nur konkrete verbleibende
Autoren-/Spielerblocker bearbeiten; Teilnachweise sind kein Phasenabschluss.

| Reihenfolge | Produktfunktion | Abnahme im regulären Workflow |
| --- | --- | --- |
| 1 | Eigene Räume und Hintergründe (R01–R03) | Eigene Raumgrafik importieren, speichern, laden und nativ darstellen; benötigte Raumgrößen und Paletten funktionieren. |
| 2 | Begehbarkeit, Perspektive, Tiefe und Verdeckung (R05–R10) | Benötigte Laufwege, Masken, Objektzustände und Perspektive im erzeugten Spiel sichtbar korrekt. |
| 3 | Türen und Raumübergänge (R04) | Benötigte Räume verbinden; Hin-/Rückwege, individuelle Eintrittspunkte und Spielzustand stimmen. |
| 4 | Spielfiguren und NPCs (A01–A10) | Eigene Figuren platzieren und die für das Spiel benötigten Bewegungen, Costumes und Interaktionen authorieren. |
| 5 | Gegenstände, Inventar, Kombinationen (O01–O10) | Gegenstände aufnehmen, benutzen und kombinieren; benötigte Inventarübergaben nativ prüfen. |
| 6 | Rätsel, Bedingungen, Spielvariablen (O08, S01–S04, P01–P03) | Zusammenhängende Rätsel mit Zuständen und Konsequenzen, negative Pfade und benötigte Save/Load-Fälle prüfen. |
| 7 | Dialoge und zusammenhängende Geschichte (D01–D04, benötigte Audio-/Script-Fähigkeiten) | NPC-Gespräche, Hinweise, Verzweigungen und erforderliche Audio-/Szenenabläufe authorieren und spielen. |
| 8 | Vollständiges Referenzadventure | Regulär authoriertes Projekt speichern, neu laden, exportieren und im stock ScummVM bis zum Spielende durchspielen. |

Keine isolierte Actor-Komfortarbeit oder zusätzliche Kombinationsprobe
ohne konkreten Produktblocker. ZP05+ bleibt für stock-v6 fail-closed.
Nicht benötigte Matrixlücken werden im späteren Abdeckungsziel bearbeitet.

## Weitere Produktphasen (unverändert aus der Produktvision)

1. Durchgängiger Autorenworkflow und vollständiges natives Referenzadventure.
2. Vollständige native SCUMM-v6-Abdeckung und Ausbau des visuellen Editors.
3. Cineastischer Shot-/Cutscene-Editor auf dem nativen Compilervertrag.
4. KI-gestützte, überprüfbare Spielentwicklung.
5. Produktreife und komfortable Distribution.

## Freigaberegel pro Paket

1. Konkretes Nutzerverhalten, Capability-ID, 0/1/2/N-Grenzen und Abnahme festlegen.
2. Kleinstes vollständiges Paket: Modell → Studio-Authoring/Persistenz →
   produktiver ScummC-Export → Tests → tatsächliches Gameplay/Rendering im
   unveränderten ScummVM. Bestehende Helfer nutzen, Root Cause beheben.
3. Core und risikobasierten Native/Studio-Merge-Gate auf dem finalen Head
   prüfen (siehe [AGENTS](../AGENTS.md#ci-freigabe-nutzerentscheidung-30112026));
   unbekannte/gemeinsame Pfade: Vollprüfung. Nächtliche und Release-Vollprüfung
   bleiben erhalten. Kein Merge bei roten/offenen Pflichtgates. Squash-Merge nur grün und mergeable.
4. Repo-Hygiene, Projektstatus und betroffene Matrixzeilen konsolidieren.
   Erst danach ein konkretes Folgepaket öffnen.
5. Jede Übergabe nennt Erledigt, Offen, Blocker, Danach und ungeprüfte Grenzen.

## Historie (keine Arbeitsanweisungen)

- [Bestehendes Roadmap-Archiv](roadmap-history.md).
- [Vollständiger Roadmap-Stand vor der Bereinigung am 29.11.2026](https://github.com/nauen/adventure_studio/blob/6420a8072a4810349de8d2b7ab456c37e4b74c02/docs/roadmap.md).
- [Projektchronik](PROJECT_HISTORY.md).

Historische Jetzt-/Danach-Felder und alte PR-Nummern niemals als aktive
Aufträge verwenden. Produktziel, Reihenfolge und Evidenz nicht duplizieren.
