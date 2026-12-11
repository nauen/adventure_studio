# Laufender Hintergrundablauf: je nach Spielzustand anders handeln

**Nächstes Grundpaket für 2-V6, noch nicht umgesetzt oder abgenommen.**
Ein Autor soll nach einer Warteaktion zwischen zwei Folgen wählen können
und danach zur gemeinsamen Fortsetzung zurückkehren. Beispielsweise löst
Station 7 nach demselben Drucktest entweder die Freigabe oder eine Warnung
aus; beide Wege aktualisieren danach dieselbe Anzeige. Die vorhandene
Aktion „Ablauf nur fortsetzen, wenn“ endet bei einem falschen Ergebnis
dagegen vollständig. Eine Bedingung an der auslösenden Interaktion wird
zu früh gelesen, wenn sich der Druck während des Wartens ändern kann.

## Normaler Autorenweg

Im vorhandenen Hintergrundablauf eine Aktion „Wenn …, sonst …“ hinzufügen.
Den bekannten Spielwertvergleich wiederverwenden. Beide Zweige sollen ihre
normalen Schritte in der vorhandenen Aktionsansicht bearbeiten können;
der gemeinsame nächste Schritt steht weiterhin unterhalb der Entscheidung.
Ein Zweig darf leer sein. Die Bedingung wird einmal beim Erreichen geprüft,
nicht beim Start oder nach jeder Zweigaktion erneut. Keine Rohskripte und
kein Expertenmodus. „Nur fortsetzen, wenn“, explizites Stoppen und die
terminale Übergabe bleiben eigene Werkzeuge mit unveränderter Semantik.

**Implementierungsgrenze:** Eine echte ScummC-`if/else`-Verzweigung
erzeugen und die bereits vorhandenen Schritt-Emitter wiederverwenden.
Ein bloßer Start zweier alternativer, unabhängig weiterlaufender Skripte
ist kein Ersatz, weil danach der gemeinsame Schritt zu früh laufen
könnte. Bei Persistenz und Modellvalidierung auch Zweigschritte durch
Variablen-, Raum- und Ressourcenprüfung führen; kein Sonderweg für
Station 7. Nicht mit vollständiger Switch-/Schleifenabdeckung verrechnen.

## Abnahme vor dem Merge

1. Im unveränderten Station-Projekt eine normale Druckprüfung nach einem
   Wartepunkt in beide Zweige verzweigen. Den Wert in einem zweiten
   Lauf während des Wartens ändern. Jede Richtung erzeugt ein anderes
   sichtbares Ergebnis. Ein kurzer Wait im gewählten Zweig liegt vor
   der gemeinsamen Fortsetzung; der ungewählte Zweig hat keine Wirkung.
2. Speichern und frisch öffnen (1440 und 430 Pixel); beide Zweige und
   der gemeinsame Schritt sind weiterhin editierbar. Beide ZIPs müssen
   bytegleich sein. Keine manuelle Änderung an exportierten Dateien.
3. Im unveränderten ScummVM beide Entscheidungen, erst danach die
   gemeinsame Fortsetzung und einen Abbruch während der Zweigwartezeit
   beobachten. Nach einem expliziten Stopp bleibt die Fortsetzung aus.
   Beide Station-7-Enden und der Kontrollspielstand bleiben erhalten.

Vorhandene Belege: [Bedingung mit vorzeitigem Ende](V6_CUE_CONDITION_PLAN.md)
prüft bereits den aktuellen Wert nach einem Wartepunkt;
[terminale Übergabe](V6_CUE_HANDOFF_PLAN.md) belegt absichtliches
Verlassen ohne Rückkehr. Diese Nachweise belegen keine echte
Wenn-/Sonst-Fortsetzung. Die Quellinventur führt `ifblock` und
`switchblock` getrennt.

## Vorbereiteter Nachweispfad

Der Modelltest speichert zwei Zweiglisten über denselben Editorvertrag.
Er prüft den wirklichen Lesepunkt nach dem ursprünglichen Warten und
den gemeinsamen Folgeauftrag nach der nativen Verzweigung. Verschachtelte
Zweige benutzen dieselbe Aktionsliste; deren Referenzen werden ebenfalls
geprüft, etwa beim Verweis auf einen Ton aus einem anderen Raum.
Der sichtbare Editor lässt Hauptablauf, Dann und Sonst auswählen.
Ein eigenständiger Browserlauf bearbeitet beide Zweige und prüft das
exportierte Paket. Der native Spieltest folgt mit genau diesem ZIP.

## Nachweis im regulären Studio

[Chrome-Nachweis](https://github.com/nauen/adventure_studio/actions/runs/48700613111/artifacts/16481397009):
Beide Zweige im regulären Editor bearbeitet, gespeichert und frisch
geöffnet. Der Export vom Desktop und aus der 430-Pixel-Ansicht ist
bytegleich (SHA-256 `c7dc8d073c771cb28cdbc7d856bd6dba20c5f26fee2b34e17415b06629447cfb`).

[Wiederholung in unverändertem ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48704299533/artifacts/16482693226)
mit genau diesem Archiv: Geänderte Druckwerte wählen nach dem anfänglichen
Warten die richtige Aktion. Der gemeinsame Schritt folgt jeweils erst
nach der Zweigwartezeit. Bei Stopp in dieser Wartezeit entfällt er.
Beide Station-7-Enden und der Kontrollspielstand bleiben erhalten.
