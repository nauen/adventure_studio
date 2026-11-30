# Adventure Studio – Arbeitsvertrag für Coding-Agenten

Dieses Dokument gilt für Arbeit am Repository `nauen/adventure_studio`.

## Übergeordnete Entwicklungsrichtlinien

Dieses Projekt übernimmt die allgemeinen Regeln aus dem privaten Repository
[`nauen/ai-development-guidelines`](https://github.com/nauen/ai-development-guidelines):
[AGENTS.md](https://github.com/nauen/ai-development-guidelines/blob/main/AGENTS.md),
[Entwicklungsprinzipien](https://github.com/nauen/ai-development-guidelines/blob/main/DEVELOPMENT_PRINCIPLES.md),
[Qualitätsgates](https://github.com/nauen/ai-development-guidelines/blob/main/QUALITY_GATES.md),
[Technische Schulden](https://github.com/nauen/ai-development-guidelines/blob/main/TECHNICAL_DEBT.md),
[Produktfokus](https://github.com/nauen/ai-development-guidelines/blob/main/PROJECT_FOCUS.md)
und [Workflow](https://github.com/nauen/ai-development-guidelines/blob/main/WORKFLOW.md).

**Arbeitsregel:** Vor größeren Entwicklungsarbeiten die zentrale `AGENTS.md`
lesen, **sofern der konfigurierte GitHub-Zugriff es erlaubt**. Ein privates
Repository wird nicht automatisch in den Arbeitskontext geladen; ein
fehlender Zugriff ist kein Anlass, Berechtigungen zu umgehen oder die
Produktarbeit zu blockieren. In diesem Fall gelten mindestens diese lokalen
Regeln: Produktziel zuerst, bestehende Änderungen respektieren, fachliche
0/1/2/N-Fälle statt Demo-Limits modellieren, Versionen/Regressionen schützen,
keine stillen Fallbacks, konkrete technische Schulden bewerten,
Abnahmekriterien und CI prüfen sowie abgeschlossene Teilaufgaben nicht als
fertige Arbeitspakete ausgeben.

**Priorität:** Nutzer- und Sicherheitsvorgaben sowie die folgenden
Adventure-Studio-spezifischen SCUMM-v6-Verträge haben bei Konflikten Vorrang.
Die zentrale Sammlung ist der allgemeine Qualitätsstandard, **nicht** eine
zweite Produkt-Roadmap. Allgemeine Regeln im zentralen Repository pflegen;
projektspezifische Entscheidungen hier dokumentieren.

## Reihenfolge vor jeder Entwicklungsaufgabe

1. `docs/roadmap.md` – **einzige verbindliche Produktreihenfolge**.
2. `docs/PROJECT_STATUS.md` – **einziger aktiver Arbeitsstand** (Jetzt, Offen,
   Blocker, Danach); mit aktuellen GitHub-PRs, Issues und CI abgleichen.
3. `docs/PRODUCT_VISION.md` – unveränderliches Hauptziel.
4. `docs/SCUMM_V6_CAPABILITIES.md` – einziger technischer Funktionskatalog;
   historische Einträge sind keine Arbeitsaufträge oder Live-PR-Status.
5. `docs/scumm-v6-reference/README.md` – verbindlicher technischer Referenzvertrag.
6. `docs/architecture-contracts.md` und relevante ADRs – Modell-/Exportgrenzen.
7. Nur die für eine **noch offene** Frage einschlägigen Source-Audits.

Bei jedem neuen Chat zuerst diese Dateien auf **main** lesen; bei einem
aktiven PR zusätzlich dessen Head, Diff, aktuelle CI und Kommentare prüfen.
Keine historischen Jetzt-/Danach-Angaben aus Archiven übernehmen. Bei
Widersprüchen: Produktreihenfolge aus der Roadmap, Arbeitsstand aus dem
Projektstatus plus tatsächlichem GitHub-Zustand, technische Evidenz aus der
Matrix und den aktuellen Nachweisen. Keine neue Paketauswahl aus alten Chats.

Vor Änderungen außerdem `git status`, aktuelle PRs/CI und die betroffenen
Tests prüfen. Vorhandene Änderungen respektieren; keinen fremden
Worktree-Zustand zurücksetzen.

## Produktgrenze

Erstes Ziel ist ein **vollständiger originaler SCUMM-v6-Generator** für
klassische Adventures im Stil von *Sam & Max* und *Day of the Tentacle*.
Generierte Spiele dürfen **keine eigene Adventure-Studio-Runtime** benötigen.
ScummC und ScummVM sind die maßgeblichen offenen Quellcode-Referenzen.
Original-LucasArts-Interpreter-Kompatibilität nicht ohne eigene
Gegenprobe behaupten.

Die moderne Editoroberfläche darf abstrakte Konzepte (Shot, Nahaufnahme,
Animations-Ereignis) haben, **muss aber** deren native SCUMM-v6-Abbildung
nachweisen. Kein neuer Engine-Befehl ohne Versions-/Bytecode-Beweis.

## Modell- und Exportgrenzen

- Fachlich gültige Stories nicht auf aktuelle Test- oder Layoutgrenzen reduzieren.
  Nicht unterstützte Exporte als konkrete Blocker ausweisen.
- Jede Mengenbegrenzung einer Klasse zuordnen: native Grenze,
  Exporter-, Fixture-, UI-Limit oder begründete Fachregel (ADR-0002).
- Vor Architekturänderungen Characterization-/Kompatibilitätstests
  des bestehenden Modells und der JSON-Versionen einplanen.
- [Architekturaudit](docs/architecture-audit.md) und
  [ADR-0001](docs/adr/0001-domain-and-export-boundaries.md) beachten.

## Verbindliche Produktpriorität (Nutzerentscheidung 27.11.2026)

Der Maßstab ist ein vollständiges, mit Adventure Studio erstelltes und in
unverändertem ScummVM spielbares mehrraumiges Adventure – nicht die Anzahl
abgedeckter Opcodes, Spezialposen, PRs oder Einzelproben. Die native
SCUMM-v6-Kompatibilität und das Ziel vollständiger Engine-Abdeckung bleiben
bestehen, bestimmen aber nicht allein die Reihenfolge der Produktarbeit.

- Zuerst den vorhandenen durchgängigen Autorenworkflow auf main und die
  bereits implementierten offenen PRs prüfen. Vorhandene Funktionen nutzen
  und integrieren, nicht doppelt entwickeln.
- Fehlende Funktionen nach ihrem Nutzen für das vollständige Adventure
  priorisieren; jedes neue Paket muss einen konkreten Autoren- oder
  Spielerblocker des Referenzspiels beseitigen.
- Keine neuen isolierten Actor-Posen, Chore-Bindungen, Opcode-Varianten oder
  zusätzlichen Kombinationsproben als Selbstzweck. Nur dann aufnehmen, wenn
  eine konkrete benötigte Spielmechanik ohne sie nicht funktioniert.
- Verbindliche Reihenfolge: vorhandenen Stand konsolidieren, dann native
  Lücken priorisieren, genau eine Fähigkeit vollständig Modell → Export →
  stock ScummVM bis zur Evidenz abnehmen, erst dann das nächste Paket öffnen.
  Keine neuen parallelen Feature-PRs bei offenen Pflichtgates des aktiven
  Pakets; bestehende Branches und Nachweise erhalten. Kein Merge vor Pflichtgates.
- NPC-Komfort nach #190 beendet. Nach der Konsolidierung haben Raumgrafik,
  Z-Masken und Walkboxen Vorrang vor weiteren isolierten Actor-Details.
  Tests und Dokumentation dienen der konkreten Produktabnahme. Bei roter CI
  Ursache des aktiven Pakets beheben, keine neue Fähigkeit beginnen.

## Referenzspielgetriebene Entwicklung (Nutzerentscheidung 30.11.2026)

- Verbindliche fachliche Abnahme: [drei Referenzadventures](docs/REFERENCE_ADVENTURES.md).
  Zuerst Leuchtturm, dann Professor, dann Station 7; bekannte Anforderungen
  aller drei berücksichtigen. Keine parallelen Produktpakete.
- Erst vorhandenen regulären Projektpfad gegen die nächste konkrete
  Referenzanforderung prüfen. Bereits grün/belegt wiederverwenden.
  Fehlendes Verhalten vor Implementierung als RED-Akzeptanztest formulieren
  und erwarteten fachlichen Fehlschlag belegen; GREEN kleinste allgemeine
  Lösung; REFACTOR nur bei tatsächlicher Vereinfachung. Nicht automatisierbares
  RED begründen, native End-to-End-Abnahme bleibt erforderlich.
- Keine spielbezogenen Produkt-Sonderpfade, hartkodierten Beispiel-IDs
  oder Demo-Limits. Gemeinsame Anforderungen gemeinsam lösen, Unterschiede
  als Daten/Regeln ausdrücken; keine hypothetischen Frameworks bauen.
- Adventure Studio testen, nicht bekannte ScummC-/ScummVM-Eigenschaften
  pro Variante neu beweisen. Eigene Modellierung, Parameter, Reihenfolge,
  Persistenz und Zusammenspiel prüfen; native Semantik nur bei Unklarheit,
  Versions-/Vertragswechsel, Fehler oder Integrationsrisiko untersuchen.
- Bestehende Referenzprojekte und produktive Akzeptanzpfade erweitern.
  Forschungsbelege archivieren; redundante Testgates erst bei belegtem
  gleichwertigem Ersatz oder begründeter Umstufung reduzieren.
  Keine roten erforderlichen Gates umgehen.

## Wahl des Arbeitspakets

- Das eine aktive Paket aus `PROJECT_STATUS.md` abschließen; erst dann
  die nächste konkrete Nutzerfunktion aus der Produktreihenfolge auswählen.
- Repo-Hygiene zuerst: vollständige offene PR-/Issue-Listen prüfen; grüne,
  mergeable PRs squash-mergen, redundante/veraltete PRs mit Begründung
  und tatsächlichem Nachfolger (falls vorhanden) schließen, nur nachweislich
  erledigte Issues als abgeschlossen schließen. Zurückgestellt ist nicht fertig.
  Keine parallelen Feature-Pakete; vorhandene Branches und Nachweise erhalten.
- Technische Schulden nur vorziehen, wenn ein konkreter
  Kompatibilitäts-, Test- oder Entwicklungsblocker vorliegt.
- Kleine vertikale Pakete: Referenzanforderung → RED → validiertes Modell,
  Authoring und Export → GREEN → Interpreternachweis; gezielt refactoren.
- Keine neue Architekturschicht einführen, bevor der native
  Compiler-/Interpreterpfad untersucht ist.
- Bereits dokumentierte ScummC-/ScummVM-Semantik aus
  `docs/scumm-v6-reference/NATIVE_PRIMITIVES.md` wiederverwenden.
  Quellcode nur für fehlende Encoder-/Decoder-/v6-Varianten-Beweise oder
  Versionswechsel erneut analysieren; Unsicherheit ausdrücklich dokumentieren.
- Den verbindlichen Scope nicht durch eine neue kleine Demo neu definieren.
  Die Referenz-Szenarien werden aus wiederverwendbaren nativen Bausteinen erfüllt.

## Evidenz- und Statusregeln

Vier Stufen getrennt führen:

1. **Untersucht:** Quellcode-/Formatbefund mit Referenz.
2. **Implementiert:** Im Adventure-Studio-Generator modelliert und ausgegeben.
3. **Getestet:** Automatisierter Test mit eindeutigem Zweck grün.
4. **In ScummVM verifiziert:** Konkretes generiertes Spiel zeigt
   das erwartete Gameplay/Rendering im unveränderten Interpreter.

Der Status „fertig“ ist für spielrelevante Funktionen erst auf Stufe 4
mit erfüllten Akzeptanzkriterien zulässig. Compiler-Erfolg oder
Screenshots anderer Features nicht als Gameplay-Nachweis umetikettieren.

## CI-Freigabe (Nutzerentscheidung 30.11.2026)

- Core auf jedem Commit. Vor Merge müssen Core und der aggregierte Native/Studio-Merge-Gate am finalen Head grün sein; alle ausgewählten Jobs sind Pflicht. Neue/unklare oder gemeinsam genutzte Modell-/Compiler-Pfade lösen die Vollprüfung aus. Reine Markdown-Dokumentation benötigt keine Gameplay-Prüfung.
- Neue Gameplay-Funktionen brauchen weiterhin einen konkreten nativen Nachweis; bestehende Proben möglichst erweitern, nicht redundant neue Reports/Spezialproben erstellen. Falls automatische Auswahl den neuen Pfad nicht abdeckt, Vollprüfung manuell anstoßen.
- Vollständige Regression aller Gruppen täglich um 02:15 UTC sowie per manuellem Workflow vor Release. Vor neuer Produktarbeit letzten abgeschlossenen Volltest prüfen; bei Fehlern zuerst Ursache beheben, keine weiteren Feature-Merges bis grün. Ein noch laufender planmäßiger Nightly blockiert nicht, wenn der letzte abgeschlossene Volltest grün ist.
- Status/Matrix im Feature-PR vorbereiten, nach Merge nur fehlende belegte Informationen ergänzen. Keine separaten Konsolidierungscommits ohne tatsächlichen Dokumentationsbedarf. Keine Pflichtgates umgehen.

## Workflow

1. Betroffene Dateien, Versionsgrenzen und passende Tests prüfen.
2. Code/Docs gezielt ändern; keine Platzhalter oder stillen Fallbacks.
3. Testen; nicht ausgeführte Tests explizit nennen.
4. Bei erfolgreicher Prüfung selbstständig über GitHub in `main`
   mergen, wenn dies innerhalb der erteilten Projektautorisierung
   möglich ist und keine Schutzregel blockiert.
5. `docs/PROJECT_STATUS.md` bei tatsächlichem Fortschritt aktualisieren;
   betroffene Matrixzeilen nur bei belegter Statusänderung. Roadmap nur bei
   Änderung der Produktreihenfolge oder ihres Meilensteinvertrags aktualisieren.
6. Jeden Entwicklungsbericht mit **Erledigt, Offen, Blocker, Danach**
   abschließen. Danach benennt die nächste konkrete Nutzerfunktion samt
   Abnahmebedingung, keine generische „nächste native Lücke“. Merge-Commit,
   Evidenz und 1–2 Zeilen zu übersprungenen/ungeprüften Arbeiten nennen.

## Dokumentationshygiene

- Produktziel und Status nicht in vielen abweichenden Kopien führen.
- Source-Audits sind Belege; sie sind keine ungeprüften To-do-Listen.
- Keine neuen Einzelanalysen ohne Verlinkung zu einer Capability
  oder einem priorisierten Paket.
- Keine voreiligen `[x]`: Teilnachweise und fehlende Test-Gates
  bleiben sichtbar.
- Der Projektstatus hat genau einen aktuellen Jetzt-/Offen-/Blocker-/Danach-
  Abschnitt; keine alten Köpfe anhängen. Historische Nachweise in den
  vorhandenen Archiven oder über unveränderliche Git-Links erhalten.
- Die ersten vier Dateien der Lesereihenfolge sind nach jedem Chat
  der Einstieg, auch wenn Chatverlauf oder Kontext verloren gingen.
