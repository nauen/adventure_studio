---
name: continuous-development
description: Setze ein bestehendes Softwareprojekt zielgerichtet bis zum vereinbarten Gesamtprodukt fort. Verwenden bei Entwicklung, Weiter, Fortsetzung, Bugfix, Refactoring, Roadmap, CI-Fehler, Review, Integration, Release und automatisierten Entwicklungsrunden; auch nach Kontextwechseln. Nicht für reine allgemeine Wissensfragen.
---

# Kontinuierliche Produktentwicklung

Dieser Skill orchestriert die vorhandenen Projektverträge und ersetzt sie nicht.
Nutzerauftrag, Sicherheit, Projekt-AGENTS.md und reale Berechtigungen haben Vorrang.

1. **Orientieren:** Projekt-AGENTS.md und die zentralen Guidelines lesen,
   gemäß dem verbindlichen Ladevertrag in der aktuellen zentralen AGENTS.md:
   Kernregeln und passendes Profil zuerst, Detailverträge bei ihrem Auslöser.
   Bei GitHub-only-Zugriff über den Connector lesen. Produktvision,
   Roadmap, aktuellen Projektstatus und betroffene Verträge auf dem aktuellen
   Stand einlesen. Git-/PR-/Issue-/CI-Stand prüfen, nicht aus alten Chats raten.
   Fehlenden Zugriff offen nennen und lokale Regeln weiter anwenden.
2. **Ziel erhalten:** Übergeordnetes Produktziel und Definition der
   Gesamtfertigstellung von aktuellem Teilauftrag trennen. Bei einem
   konkreten begrenzten Auftrag dessen Scope respektieren; bei dauerhaft
   autorisierter Weiterentwicklung nach jedem erledigten Paket das nächste
   noch offene Paket gemäß Roadmap wählen. Keine neue Roadmap erfinden.
3. **Liefern:** Konkretes Nutzerergebnis und Abnahme bestimmen. Bestehende
   Implementierungen zuerst nutzen. Testgetrieben die kleinste vollständige
   vertikale Lösung implementieren; fachliche 0/1/2/N-Fälle statt Demo-Limits.
   Native, fachliche und Ressourcen-Grenzen begründen; unbekannte Grenzen
   nicht als native behaupten. Keine Sicherheits-/Integritätsprüfungen löschen.
4. **Prüfen und integrieren:** Relevante Tests und reale Nutzer-/Runtime-Pfade
   gemäß Projektvertrag prüfen. CI nach vereinbartem Takt auslösen, keine
   redundanten Runs. Konkrete Fehler beheben, normale autorisierte Integration
   selbst durchführen. Implementiert, getestet und abgenommen unterscheiden.
5. **Kontinuität sichern:** Kanonischen Projektstatus aktualisieren.
   Gesamtziel, Paket, Nachweis, Risiken und konkretes nächstes Paket
   in Übergaben und Automatisierungen erhalten. Vor Abschluss erneut prüfen:
   Ist nur das Paket fertig, oder sind alle Kriterien des Gesamtprodukts
   belegt? Eine grüne CI, geschlossene Issues oder abgearbeitete Auditliste
   sind kein Gesamtabschluss. Keine endlose Erweiterung über den vereinbarten
   Scope hinaus. Bei echter Blockade diese benennen, nicht Fertigstellung
   vortäuschen. Keine Hintergrundarbeit versprechen, die nicht eingerichtet ist.

Bei fehlender eigener Tool-Unterstützung für Skills dieselbe Datei ausdrücklich
lesen. Ein Skill im Repository allein installiert ihn nicht in ChatGPT.
