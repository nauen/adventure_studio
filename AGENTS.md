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

**Arbeitsregel:** Vor jeder Entwicklungsrunde den **verbindlichen Ladevertrag**
der zentralen `AGENTS.md` aus einem aktuellen autorisierten Commit anwenden.
Kernregeln, Profilindex und
[Adventure-Studio-Profil](https://github.com/nauen/ai-development-guidelines/blob/main/projects/adventure_studio/CHATGPT_PROJECT_INSTRUCTIONS.md)
laden; Detailverträge vor der jeweils betroffenen Arbeit nach ihren Auslösern
lesen. Bereits gelesene Regeln desselben Stands wiederverwenden. Setup und
Release-Vorgaben nur bei entsprechendem Anlass laden. Ein privates
Repository wird nicht automatisch in den Arbeitskontext geladen; ein
fehlender Zugriff ist kein Anlass, Berechtigungen zu umgehen oder die
Produktarbeit zu blockieren. In diesem Fall gelten mindestens diese lokalen
Regeln: Produktziel zuerst, bestehende Änderungen respektieren, fachliche
0/1/2/N-Fälle statt Demo-Limits modellieren, Versionen/Regressionen schützen,
keine stillen Fallbacks, konkrete technische Schulden bewerten,
Abnahmekriterien und die tägliche CI-Evidenz getrennt führen sowie Teilaufgaben nicht als
fertige Arbeitspakete ausgeben.

**Priorität:** Nutzer- und Sicherheitsvorgaben sowie die folgenden
Adventure-Studio-spezifischen SCUMM-v6-Verträge haben bei Konflikten Vorrang.
Die zentrale Sammlung ist der allgemeine Qualitätsstandard, **nicht** eine
zweite Produkt-Roadmap. Allgemeine Regeln im zentralen Repository pflegen;
projektspezifische Entscheidungen hier dokumentieren.

## Verbindlicher Entwicklungsskill

Vor jeder Entwicklungsrunde (auch „Weiter“, Chatwechsel, CI-Fehler und
Automatisierung) [continuous-development](.agents/skills/continuous-development/SKILL.md)
anwenden bzw. bei GitHub-only-Zugriff ausdrücklich lesen. Codex kann ihn aus
`.agents/skills/` entdecken; der explizite Einstieg gilt auch ohne Skill-Lader.
Die lokale Kopie des Skills basiert auf dem geprüften zentralen
[Commit ae29b4a](https://github.com/nauen/ai-development-guidelines/commit/ae29b4ad3614e44cd5c8b4b1855173c1359e5ba3);
das Prüfskript wurde mit dem geprüften zentralen
[Commit f3b2700](https://github.com/nauen/ai-development-guidelines/commit/f3b27002205abaf883447846f9a0357455257a63) synchronisiert. Für die Auswahl der zu lesenden Regeln gilt der aktuelle
zentrale Ladevertrag, nicht der Stand der lokalen Skill-Kopie.
Vor einer Aktualisierung Diff und Herkunft prüfen. Die zentrale AGENTS.md
und die lokalen Produktverträge bleiben maßgeblich; der Skill ersetzt sie nicht.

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

**Prioritätsprüfung vor jedem neuen Produktpaket und bei jeder Übergabe:**
Ein „Danach“ im Projektstatus, ein Audit-Eintrag, ein offener PR oder ein
gespeicherter Arbeitsauftrag ist kein Vorrang vor der Roadmap. Bevor ein
neues Paket begonnen wird, den fehlenden normalen Autorenweg und seinen
Bezug zur ersten offenen Pflichtabnahme belegen. Konkret festhalten, was
Autoren heute nicht durchgehend bearbeiten, speichern, erneut öffnen und
spielbar exportieren können, und warum vorhandene Funktionen dafür nicht
reichen. Ist nur ein weiterer Parameter, eine Spezialvariante oder eine
zusätzliche Probe eines bereits nutzbaren Wegs offen, bleibt sie zurückgestellt,
solange grundlegende Wege fehlen. Bei Widerspruch das alte „Danach“ und
betroffene Übergaben ausdrücklich ersetzen, statt den Detail-PR weiterzuführen.
Die Begründung zur Paketauswahl gehört in den bestehenden Projektstatus;
sie ist kein separates Produktpaket und keine zusätzliche Releaseprüfung.

Vor Änderungen außerdem `git status`, aktuelle PRs und betroffene
Testverträge prüfen; die tägliche CI nicht als Wartebedingung verwenden. Vorhandene Änderungen respektieren; keinen fremden
Worktree-Zustand zurücksetzen.

**2-V6-Abnahme (Nutzerentscheidung 17.12.2026):** Pro Grundfunktion
getrennt festhalten, ob ein regulärer Studio-Weg implementiert ist und
ob ein repräsentativer Test für die Grundfunktion bestanden ist. Bei
einer implementierten ScummC-Funktion wird nicht jede Parameterkombination,
Ausprägung oder Variante separat nachgewiesen. Varianten zurückstellen;
nur ein konkreter Fehler oder eine fehlende Variante, ohne die der
vereinbarte Grundablauf nicht funktioniert, bleibt ein Blocker. Bestehende
gültige Grundbelege weiterverwenden.

## Verbindliches Gesamtziel und technische Produktgrenze

**Nutzerpräzisierung 02.12.2026:** Der dauerhafte Entwicklungsauftrag ist
die vollständige Fertigstellung von Adventure Studio gemäß
[Produktvision](docs/PRODUCT_VISION.md) und allen Produktphasen der
[Roadmap](docs/roadmap.md). Teilaufträge (Referenzspiele, CI-Abnahme,
Limit-Bereinigung, einzelne native Fähigkeiten) ändern das Endziel nicht.
Nach Abschluss eines Pakets oder einer Phase selbstständig das nächste
offene Produktpaket gemäß Roadmap und Live-Status auswählen. Nicht wegen
eines grünen Tests, einer abgearbeiteten Auditliste, fehlender offener
Issues oder einer erledigten Referenzdemo die Produktentwicklung beenden.
Auch Automatisierungen und Chat-Übergaben an diesem Gesamtziel ausrichten;
eine echte Blockade konkret benennen und nicht als Fertigstellung behandeln.

Erstes technisches Ziel ist ein **vollständiger originaler SCUMM-v6-Generator** für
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
  Spielerblocker des aktuellen Referenzszenarios oder eine konkrete noch
  offene Produktfähigkeit der späteren Roadmap-Phasen beseitigen.
- Keine neuen isolierten Actor-Posen, Chore-Bindungen, Opcode-Varianten oder
  zusätzlichen Kombinationsproben als Selbstzweck. Nur dann aufnehmen, wenn
  eine konkrete benötigte Spielmechanik ohne sie nicht funktioniert.
- Verbindliche Reihenfolge: vorhandenen Stand konsolidieren, dann native
  Lücken priorisieren, genau eine Fähigkeit vollständig Modell → Export →
  stock ScummVM implementieren; ausstehende native Evidenz im Status führen.
  Keine parallelen Produktpakete; vorhandene Branches und Nachweise erhalten.
  Integration nach der untenstehenden täglichen CI-Regel, ohne Wartepflicht.
- NPC-Komfort nach #190 beendet. Nach der Konsolidierung haben Raumgrafik,
  Z-Masken und Walkboxen Vorrang vor weiteren isolierten Actor-Details.
  Tests und Dokumentation dienen der konkreten Produktabnahme. Befunde aus
  der täglichen CI nach Produktrelevanz und Risiko einordnen, nicht pollen.

## Vollständiger ScummC-Umfang (Nutzerpräzisierung 03.12.2026)

- Jede ScummC-Funktion für das v6-Ziel über Adventure Studio nutzbar machen.
  Referenzspiele bestimmen die Reihenfolge, nicht die Grenze. Ausschließlich
  SCUMM v6; bewegte Szenen nativ im Spiel inszenieren, nicht von Video oder
  v7 abhängig machen. Maßgeblich sind
  [ScummC-Inventur und Abnahmevertrag](docs/scumm-v6-reference/SCUMMC_COVERAGE.md).
- Upstream-Zuordnung, Studio-Zugang, Persistenz und beobachtbaren Export- oder
  Laufzeittest getrennt führen. Kein externes Nachbearbeiten als fertige Lösung.

## Referenzspielgetriebene Entwicklung (Nutzerentscheidung 30.11.2026)

- Verbindliche fachliche Abnahme des ersten Meilensteins: [drei Referenzadventures](docs/REFERENCE_ADVENTURES.md).
  Zuerst Leuchtturm, dann Professor, dann Station 7; bekannte Anforderungen
  aller drei berücksichtigen. Nach diesem Meilenstein weitere konkrete
  Szenarien aus den noch offenen Produktfähigkeiten ableiten; nicht auf
  den Scope der drei Spiele begrenzen. Keine parallelen Produktpakete.
- Erst vorhandenen regulären Projektpfad gegen die nächste konkrete
  Referenzanforderung prüfen. Bereits grün/belegt wiederverwenden.
  Fehlendes Verhalten vor Implementierung als RED-Akzeptanztest formulieren
  und erwarteten fachlichen Fehlschlag beschreiben; GREEN kleinste allgemeine
  Lösung; REFACTOR nur bei tatsächlicher Vereinfachung. RED/GREEN erst nach
  tatsächlichem Testlauf behaupten. Native End-to-End-Abnahme bleibt erforderlich,
  wird aber zeitlich von der Implementierung getrennt.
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
  Keine Fehlschläge als bestanden deklarieren; Release-Gates bleiben verbindlich.

## Wahl des Arbeitspakets

- Vor jeder Iteration im einen aktiven Paket eine offene Nutzerfähigkeit
  oder blockierende Regression samt Abnahmekriterium benennen. Erst nach
  Abnahme des aktiven Pakets die nächste konkrete Nutzerfunktion aus der
  Produktreihenfolge auswählen.
  In Phase 2 den nächsten durchgängigen Autorenpfad aus der Roadmap umsetzen;
  künstliche Grenzen nach konkretem Produktblocker oder Daten-/Kompatibilitätsrisiko
  priorisieren und alle verbleibenden vor Gesamtabnahme klären. Danach
  cineastischen Editor, KI-Authoring und
  Produktreife/Distribution gemäß Roadmap. Nur bei erfüllter Definition der
  Gesamtfertigstellung oder ausdrücklich geänderter Nutzerentscheidung
  endet der Entwicklungsauftrag. Ausstehende tägliche Testevidenz ist kein
  Grund zu warten, wenn ein gezielter Nachweis möglich ist. Ohne erforderlichen
  Nachweis das Paket offen halten und den konkreten Abnahmeblocker beheben.
- Repo-Hygiene zuerst: vollständige offene PR-/Issue-Listen prüfen; geprüfte,
  mergeable PRs gemäß täglicher CI-Regel squash-mergen, redundante/veraltete PRs mit Begründung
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

## Tägliche Vollregression und gezielte Paketabnahme

- Die automatische vollständige Regression bleibt einmal täglich um 02:15 UTC
  auf main. Keine automatischen Volltests pro Push/PR und kein CI-Polling als
  Taktgeber. Relevante fehlende Abnahmen und blockierende Regressionen im
  aktiven Paket gezielt prüfen: lokal oder über den passenden autorisierten
  Actions-Workflow auf dem konkreten Stand. Keine Vollregression pro Fix.
- Abnahmetest für fehlendes Verhalten zuerst formulieren und, wo möglich,
  auf dem Ausgangsstand fehlschlagen lassen. GREEN am korrigierten Stand
  belegen. Für Gameplay den regulären Studio-/Speicher-/Exportpfad bis zum
  beobachteten Ergebnis in unverändertem ScummVM prüfen; für Werkzeuge den
  beobachtbaren Werkzeugausgang prüfen. Commit und Nachweis verlinken;
  falls die Prüfung auf einem Diagnose-Ref lief, Übereinstimmung der
  relevanten Produkt- und Testdateien mit dem integrierten Stand prüfen.
- Normale kleine PRs nach Diff-/Vertragsreview selbstständig squash-mergen,
  auch wenn CI aussteht oder noch alte Testbefunde offen sind. Keine
  GitHub-Schutzregeln umgehen. Keine neuen bekannten Produktdefekte,
  Sicherheits-/Datenverlustrisiken oder unvollständigen Verträge integrieren.
  Ohne erforderlichen Nachweis bleibt der Stand „integriert, nicht
  abgenommen“ und die Abnahme Teil desselben Pakets. Testinfrastrukturfehler
  und ungeprüfte Pfade sichtbar dokumentieren.
- Tägliche Ergebnisse einmal auswerten, konkrete Regressionen nach
  Schwere priorisieren; unabhängige Test-/Forschungsfehler zurückstellen.
  Keine künstliche Wartephase, keine erneute Vollprüfung je Fix.
- Die tägliche Core-CI prüft die Produktphasen-Dokumentation und neue
  literale Python-Mengenbeschränkungen gegen die dokumentierte Baseline.
  Neue Treffer begründen oder beseitigen; Klassifikation nicht erfinden.
  Die Heuristik ersetzt keine fachliche Grenzprüfung. Bei Gesamtprodukt-
  Freigabe zusätzlich `python .github/scripts/check_completion.py --release`
  ausführen und verlinkte tatsächliche Abnahmen prüfen; ein grüner
  Dokumentencheck beweist keine Produktreife.
- Releases bleiben gesondert prüfpflichtig; keine ungeprüften
  Kompatibilitäts- oder Fertigstellungsbehauptungen. Status und Matrix nur
  anhand tatsächlich vorliegender Evidenz fortschreiben.

## Workflow

1. Betroffene Dateien, Versionsgrenzen und passende Tests prüfen.
2. Code/Docs gezielt ändern; keine Platzhalter oder stillen Fallbacks.
3. Abnahmetests formulieren, Diff/Verträge prüfen und gezielte Nachweise
   auf dem konkreten Stand ausführen; nicht ausgeführte Prüfungen nennen.
4. Soweit autorisiert und keine Schutzregel blockiert in `main` integrieren;
   kein Warten auf die tägliche Vollregression. Für einen Paketabschluss
   ist der erforderliche gezielte Nachweis verbindlich.
5. `docs/PROJECT_STATUS.md` bei tatsächlichem Fortschritt aktualisieren;
   den Abnahmeschritt mit Commit und Nachweis in der bestehenden Matrix
   verlinken, sofern eine Fähigkeit betroffen ist. Roadmap nur bei
   Änderung der Produktreihenfolge oder ihres Meilensteinvertrags aktualisieren.
6. Jeden Entwicklungsbericht mit **Erledigt, Offen, Blocker, Danach**
   abschließen. Danach benennt die nächste konkrete Nutzerfunktion samt
   Abnahmebedingung aus der noch offenen Produktphase; nicht nur eine
   generische „nächste native Lücke“. Merge-Commit,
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
