# Laufbox-Bedingung: veraltete Auswahl nicht übernehmen

Prüfvertrag für den Produktkandidaten, noch keine Abnahme.

Bei drei Boxen kann eine Person Box 2 wählen, dann Box 1 entfernen und
anschließend speichern. Die alte Zahl 2 ist immer noch gültig, meint nun
aber die bisherige Box 3. Die reine Raum-ID im Formular schützt nicht davor.
Ein bereits gespeicherter Verweis wird bei explizitem Entfernen korrekt
umgerechnet; eine noch nicht gespeicherte Auswahl braucht einen eigenen
Schutz. Der [Vertragstest](../../tests/test_walkbox_predicate_selection_freshness.py)
bildet dies auf dem regulären Station-Projekt nach.

Die Boxauswahl im Formular trägt vorübergehend die Revision der ausgewählten
geordneten Raumgeometrie. Bei Übernehmen, Duplizieren und atomarer
Verb-Anlage mit Box-Bedingung dieselbe gespeicherte Revision prüfen. Bei
Änderungen die Auswahl neu laden oder verständlich neu wählen lassen, nicht
still auf die jetzt gleiche Nummer umstellen. Persistiert wird nur die
validierte Raumnummer/Boxnummer wie bisher, kein Sitzungstoken im Projekt.
Gespeicherte Regeln weiterhin korrekt bei Undo/Redo remappen. Bei
übereinanderliegenden, gleich geformten Boxen Importänderungen an
Masken/Flags/Identität nicht allein auf Basis identischer Ecken als
unverändert einstufen.

Der [lokale Auswahlentwurf](../../tests/station_assigned_walkbox_selection_draft.py)
liegt getrennt. Nach Auswertung des eingefrorenen Browser-Kandidaten vor
Integration die tatsächlichen Handlers für Speichern/Duplizieren/Anlegen
damit verbinden und die echte Chrome-Abnahme erneut prüfen, falls sich
Produktcode ändert.
