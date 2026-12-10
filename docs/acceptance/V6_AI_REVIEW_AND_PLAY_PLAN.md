# KI-Vorschlag kontrolliert übernehmen und spielen

**Konfliktfreie Vorbereitung für Phase 4; 4-KI und 4-PLAY bleiben offen.**
Der Arbeitsablauf soll ohne JSON- oder Skriptbearbeitung im normalen
Studio funktionieren. Die Reihenfolge der Phasen und die bestehenden
Freigaberegeln ändern sich nicht.

Kleinster sichtbarer Prüffall: Die Kellertür im kleinen Hafenhaus soll
statt des verrosteten einen neuen Kupferschlüssel brauchen. Der alte
Schlüssel bleibt auffindbar. Die KI schlägt gemeinsam neuen
Gegenstand, seine Position und die geänderte Rätselbedingung vor.
Bei einer unvollständigen oder unlösbaren Änderung bleibt die Story
unberührt, auch wenn Teile des Vorschlags gültig sind.

## Bestehender Pfad und nachgewiesene Lücke

- `story_ai.propose_story_change` projiziert den Wunsch und die
  kanonische Story zum Provider. `preview_ai_response` verarbeitet
  ausschließlich deklarative Operationen, prüft Modell und Spielbarkeit
  und liefert eine gebundene Vorschau. Die normale Schaltfläche verwendet
  diesen Pfad; Daten werden erst durch `accept_proposal` übernommen.
- Die Ausgangsvorschau nennt bei den meisten Änderungen nur Typ und
  ID. „geändert: puzzle Unlock“ reicht nicht für eine bewusste Freigabe.
  Auf diesem Plan-Branch zeigt der bestehende Bericht für Rätsel,
  Objekt und Position die betroffenen alten und neuen Werte als Text.
  Der lokale Vertrag belegt die konkrete Anforderung und Position,
  kein Browser- oder Spielnachweis. „Vorschlag verwerfen“ leert
  in diesem Vorbereitungsstand nur die Vorschau; ein ungültiger
  neuer Vorschlag oder Import leert denselben Platz und erklärt, dass
  die Story unverändert bleibt. So kann der Autor nicht aus Versehen
  den alten Vorschlag unter einem fehlgeschlagenen neuen Wunsch übernehmen.
  Browser-Spielablauf und Überarbeitung der Vorgaben bleiben offen.
- Bei einer zwischenzeitlichen Storyänderung wird ein alter Vorschlag
  bereits abgewiesen. Vor dem neuen Vorschau-/Änderungsablauf auch
  normales Speichern, Fehler und Projektwechsel mit anhängigem Vorschlag
  im Browser prüfen. Eine geänderte Vorschau muss vollständig neu
  validiert werden. Eine valide, aber im Zielprofil nicht exportierbare
  Story braucht den konkreten Warnhinweis vor der Freigabe.
- Herkunft und Hash eines Assets belegen keine erzeugte oder
  eingebundene Datei. Die unten beschriebene Probe verwendet ein neues
  spielbares Objekt der normalen vorhandenen Ressourcenerzeugung.
  Eigenständigen Ressourcenimport und optionale Bildgenerierung später
  separat nachweisen; keine kostenpflichtige Anfrage im Test.

## Reproduzierbare Abnahme

1. Festes Provider-Ergebnis am vorhandenen Adapter einspeisen. Echter
   Studio-Autorenablauf: eine fachliche Anfrage stellen, Vorher/Nachher
   prüfen. Vor der Bestätigung ist der Ausgangszustand identisch.
2. Vorschlag verwerfen, speichern und Wiederöffnen bestätigt den
   Ausgangszustand. Gültigen Vorschlag erneut erstellen, die sichtbare
   Änderung prüfen und übernehmen. Ein ungültiger Versuch muss
   insbesondere keinen früheren Vorschlag unter neuem Text freigeben.
3. Reguläres Studio-Projekt am Desktop speichern und in frischen 430 px
   wieder öffnen. Beide Exporte bytegleich; das Projekt enthält die
   übernommenen Werte ohne externen Zwischenschritt.
4. In unverändertem ScummVM bleibt die Kellertür mit dem alten Schlüssel
   geschlossen. Den neuen Schlüssel an der geänderten Position aufnehmen;
   er öffnet die Tür, Wechsel in den Keller gelingt. Abspielen aus
   exakt dem Browser-Paket; kein handbearbeitetes Testspiel.
5. Die deterministische Probe prüft Review und Übernahme, nicht
   Modellqualität oder eine direkte Verbindung zum echten Provider.
