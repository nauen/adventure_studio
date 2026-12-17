# Adventure Studio – verbindliche Produktroadmap

**Stand: 02.12.2026.** Diese Datei steuert die Produktreihenfolge, nicht
den aktuellen PR oder CI-Zustand. Das einzige aktive Paket mit Jetzt,
Offen, Blocker und Danach steht in [PROJECT_STATUS.md](PROJECT_STATUS.md).
Das unveränderliche Ziel steht in [PRODUCT_VISION.md](PRODUCT_VISION.md),
die technische Abdeckung in [SCUMM_V6_CAPABILITIES.md](SCUMM_V6_CAPABILITIES.md).

## Gesamtauftrag

Die Roadmap führt bis zur vollständigen Fertigstellung von Adventure Studio,
nicht nur bis zu einem Referenzadventure oder der Entfernung künstlicher
Grenzen. Maßgeblich ist die [Definition der Gesamtfertigstellung](PRODUCT_VISION.md#definition-der-fertigstellung-des-gesamten-produkts).
Die fünf folgenden Produktphasen sind verbindlich; nach einem abgeschlossenen
Meilenstein wird ohne erneute Grundsatzentscheidung der nächste noch offene
Produktabschnitt gewählt. Das Architekturaudit liefert konkrete Befunde für
Phase 2, ist aber keine alternative oder abschließende Produktroadmap.

## Erster Produktmeilenstein

Ein vollständiges, im regulären Studio-Workflow erstelltes, speicherbares,
mehrraumiges klassisches Point-and-Click-Adventure mit eigener Grafik,
NPCs, Inventar, Rätseln, Dialogen und erreichbarem Spielende; nativer
SCUMM-v6-Export ohne Zusatzruntime, spielbar in unverändertem ScummVM.
Ein Testspiel ist Entwicklungsmittel, keine Einschränkung des Endziels.

## Verbindliche Entwicklungsreihenfolge nach Referenzspielen

Die fachlichen Anforderungen stehen in [REFERENCE_ADVENTURES.md](REFERENCE_ADVENTURES.md).
Zuerst die vorhandenen Projekt-/Autorenpfade gegen
LH01–LH05 abgleichen. Bereits funktionierende Schritte übernehmen; den ersten
konkreten fehlenden Schritt in Abhängigkeitsreihenfolge mit RED → GREEN →
gegebenenfalls REFACTOR schließen. Nicht alle drei Spiele parallel entwickeln.

| Reihenfolge | Referenzspiel | Abnahme |
| --- | --- | --- |
| 1 | Das Geheimnis des Leuchtturms (LH01–LH05) | Klassischer vollständiger nativer Spielpfad inklusive Inventar/Rätsel, Rückkehr, Save/Load und Ende. |
| 2 | Der verschwundene Professor (PF01–PF05) | Zwei alternative Lösungswege, NPC-/Wissenszustände und zwei Enden. |
| 3 | Notfall auf Station 7 (ST01–ST05) | Zeitfenster, parallele Actors, Kamera, Audio und überspringbare Sequenz mit Ende. |

Gemeinsame Anforderungen aller drei Spiele von Anfang an berücksichtigen,
aber nur konkrete aktuelle Lücken implementieren. Der erste Spielabschluss
bleibt Meilenstein 1; technische Matrix und weitere Produktphasen bleiben
bestehen.

## Technische Zuordnung zum ersten Referenzadventure (kein separater Backlog)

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
Nicht im Referenzspiel benötigte Funktionen bleiben Teil des Abdeckungsziels.
Die [ScummC-Quellinventur](scumm-v6-reference/SCUMMC_COVERAGE.md) steuert
zusammen mit der Studio-Funktionsmatrix die offene Vollständigkeitsprüfung.

## Verbindliche Produktphasen und Abnahme

| Phase | Ergebnis | Abschlusskriterium |
| --- | --- | --- |
| 1 | Durchgängiger Autorenworkflow und native Referenzadventures | Alle drei Referenzspiele über den regulären Studio-/Exportpfad abgenommen; Save/Load, alternative Wege und Enden nachgewiesen. |
| 2 | Vollständige native SCUMM-v6-Abdeckung und visueller Editor | Visuelle Autorenpfade anhand konkreter Referenz-Erweiterungen liefern, dabei blockierende künstliche Grenzen und Daten-/Kompatibilitätsrisiken zuerst lösen. Alle vereinbarten nativen Funktionslücken und die zugehörigen Autoren-, Persistenz- und Exportpfade schließen; übrige [Auditbefunde](architecture-audit.md) bis zur Gesamtabnahme nachhalten und tatsächliche native Grenzen belegen. Die Funktionsmatrix und konkrete Spielszenarien liefern die Abnahme, nicht nur eine grüne Auditliste. |
| 3 | Cineastischer Shot-/Cutscene-Editor | Bewegte Szenen aus Kamera, Figuren, Objekten, Animationen und Audio direkt im laufenden v6-Spiel inszenieren. Regulär authorieren, speichern und einschließlich Skip-/Endzuständen im unveränderten ScummVM abnehmen. Keine vorgerenderten Videos als Voraussetzung; kein v7-Exportziel. |
| 4 | KI-gestützte, überprüfbare Spielentwicklung | Nutzerwünsche führen zu nachvollziehbaren, validierten und editierbaren Modell-/Ressourcenänderungen; vollständiger Workflow mit menschlicher Kontrolle und nativem Export belegt. |
| 5 | Produktreife und komfortable Distribution | Dokumentierter, zuverlässig nutzbarer Gesamtworkflow einschließlich Projektverwaltung, Reproduzierbarkeit, Fehlerdiagnostik, Distribution und Release-Abnahme; alle vereinbarten Produktfähigkeiten integriert, keine offenen Produktblocker. |

Bestehende Implementierungen aus späteren Phasen werden übernommen, nicht
erneut entwickelt. In jeder Phase zuerst den tatsächlichen Ist-Stand
prüfen und die nächste noch fehlende Fähigkeit schließen. Phasen sind
Abhängigkeiten und Abnahmemeilensteine, keine zusätzlichen Parallelprojekte.
Nach Phase 2, 3 und 4 folgt ausdrücklich die nächste Phase. Erst die
erfüllte Gesamtdefinition in der Produktvision beendet den Auftrag.

## Phase 2: Breite vor Tiefe (Nutzerentscheidung 09.12.2026)

Zuerst für jede eigenständige ScummC-v6-Grundfunktion einen normalen
Studio-Weg liefern, speichern, erneut öffnen und mit einem repräsentativen
Export- oder Spieltest belegen. „Implementiert“ und „Grundfunktion getestet“
getrennt ausweisen. Varianten und Parameterkombinationen nicht als
separate Pflichtnachweise behandeln, solange der Grundablauf funktioniert. Ähnliche ScummC-Einträge
gehören in gemeinsame Autorenwerkzeuge. Pro Paket fehlende Grundfunktionen
schließen, keine Varianten einer bereits benutzbaren Funktion vertiefen,
solange anderswo noch grundlegende Funktionen fehlen. Beispielsweise keine
weiteren Musikmarken-, Warteschlangen- oder Kameraspezialfälle vorziehen.
Notwendige Parameter einer Grundfunktion, Datenverlust und echte
Kompatibilitätsfehler bleiben vorrangig. Die drei Referenzspiele bleiben
Regressionen und End-to-End-Abnahmen; sie bilden keine Prioritäts- oder
Scope-Grenze.

Arbeit aus dem [ScummC-Abgleich](scumm-v6-reference/SCUMMC_ABGLEICH.md)
auswählen, aber „nicht geprüft“ erst mit vorhandenem Modell, normalen
Bedienelementen und Export vergleichen. Grundzugang, Nachweis und fehlende
Varianten unterscheiden. Die nächsten unterrepräsentierten Bereiche sind
**Spieloberfläche und Spielmenü**, **Figurenverhalten** sowie **Text- und
Hinweisabläufe**. Bestehende Spielverb-, Figuren- und Texteditoren nutzen;
keine neue Oberfläche nur zum Erfüllen von Opcode-Zahlen. Typografie oder
tiefe Spezialvarianten erst nach der Grundabdeckung. Die unveränderten
Produkt- und Release-Gates bleiben getrennt von dieser Arbeitsreihenfolge.

## Referenz-Autorenpakete (Entscheidung 03.12.2026)

Die drei vorhandenen Spiele bleiben verbindliche Regressionen. Sie werden
nicht neu gebaut; Änderungen erfolgen in Kopien über denselben regulären
Studio-Workflow. Die nächste Aufgabe ist eine nutzbare Autorenfunktion,
nicht die nächste Nummer aus dem Audit.

1. **Professor: Rätsel-/Dialogworkflow (PF06).** Bestehendes Spiel öffnen,
   einen neuen zustandsabhängigen NPC-Dialog und einen dritten unabhängigen
   Zugang zum Labor authorieren, speichern, erneut öffnen und nativ bis zu
   einem vorhandenen Ende spielen. Die beiden bestehenden Pfade und Enden
   bleiben erhalten.
2. **Leuchtturm: visueller Raumworkflow (LH06).** Im vorhandenen Projekt
   einen Raum und seinen Rätselweg visuell überarbeiten: Hintergrund,
   Hotspot, begehbare Flächen und Übergang bearbeiten und als zusammenhängenden
   Ablauf speichern, neu laden und nativ verifizieren. Bestehende Rätsel
   und Rückwege bleiben spielbar.
3. **Station 7: visuelle Inszenierung (ST06, Phase 3).** Nach den nötigen
   Phase-2-Abnahmen die Alarm-/Evakuierungssequenz in der Timeline bearbeiten:
   Kamera, Figuren, Timing und Audio koordinieren; Export mit normalem und
   übersprungenem Ablauf, gleichem notwendigen Endzustand und erreichbarem Ende.

Unabhängige Grenzen bleiben sichtbar und werden spätestens zur vorgesehenen
Abnahme geklärt. Das ändert weder den vereinbarten nativen Funktionsumfang
noch KI-Authoring, Distribution oder die Qualitäts- und Release-Gates.

## Priorität und Bedienung (Nutzerentscheidung 04.12.2026)

- Bestehende UI-/Layout-Vorgaben anwenden. Alle Autorenfunktionen im normalen
  Editor beim passenden Arbeitsablauf auffindbar machen; kein Expertenmodus
  und keine versteckten Expertenmenüs. Ähnliche Aktionen gemeinsam gestalten,
  nicht für jeden ScummC-Befehl eigene Bedienelemente hinzufügen.
- Durchgängige Abläufe und ihre Blocker vor isolierter Detailpflege bearbeiten.
  Schrift- und Formatvarianten bleiben im vereinbarten Umfang, werden aber
  nicht vorgezogen, wenn sie den aktuellen Kernablauf nicht blockieren.
- Editorfehler an Anlegen, Bearbeiten, Speichern und Wiederöffnen zuerst mit
  einem gezielten Test reproduzieren und beheben. Der native Spieltest bleibt
  Abnahme, aber nicht der erste Test für einen Formularfehler.
- Zieltermin ist der 04.01.2027, keine Zusage ohne Nachweis. Wöchentlich
  bestandene und offene Pflichtabnahmen zeigen; die Abdeckung getrennt nach
  Compiler-Nachweisen und nach Autorenabläufen verfolgen.

Die [zählbaren Pflichtabnahmen](PRODUCT_ACCEPTANCE.md) zeigen umgesetzt und
abgenommen getrennt. Ungeklärter ScummC-Umfang bleibt im Abgleich sichtbar.

## Freigaberegel pro Paket

1. Aktuelle Produktphase, konkrete Nutzeranforderung und zugehörige
   Referenz-/Capability-ID (wo einschlägig), relevante Grenzen und Abnahme
   festlegen. Vorhandenes Verhalten prüfen.
2. RED-Akzeptanztest für fehlendes Verhalten zuerst formulieren; kleinste
   allgemeine Lösung Modell → Authoring/Persistenz → ScummC-Export.
   REFACTOR nur bei konkreter Vereinfachung. Bestehende Helfer nutzen.
3. Gezielt am konkreten Stand abnehmen: Gameplay vom normalen Studio-Export
   bis unverändertem ScummVM, Werkzeuge über ihr beobachtbares Ergebnis.
   Nach Diff-/Vertragsreview squash-mergen, ohne auf die tägliche Vollregression
   zu warten. Ein Merge ohne erforderlichen Nachweis ist keine Abnahme.
4. Commit, Nachweis und belegte Änderung im Projektstatus und in den
   betroffenen Matrixzeilen verlinken. Die ausstehende Abnahme bleibt im
   selben Paket; erst danach das nächste Paket öffnen. Release-Gates
   bleiben verbindlich (siehe [AGENTS](../AGENTS.md)).
5. Jede Übergabe nennt Erledigt, Offen, Blocker, Danach und ungeprüfte Grenzen.

## Historie (keine Arbeitsanweisungen)

- [Bestehendes Roadmap-Archiv](roadmap-history.md).
- [Vollständiger Roadmap-Stand vor der Bereinigung am 29.11.2026](https://github.com/nauen/adventure_studio/blob/6420a8072a4810349de8d2b7ab456c37e4b74c02/docs/roadmap.md).
- [Projektchronik](PROJECT_HISTORY.md).

Historische Jetzt-/Danach-Felder und alte PR-Nummern niemals als aktive
Aufträge verwenden. Produktziel, Reihenfolge und Evidenz nicht duplizieren.
