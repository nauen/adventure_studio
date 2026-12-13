# Benannte Eigenschaften an einzelnen Objekten

Vorbereitung für 2-V6, kein umgesetzter Produktnachweis. Globale
Spielmarken helfen nicht, wenn mehrere Gegenstände dieselbe Eigenschaft
unabhängig voneinander besitzen. Die bestehenden Objektklassen-Aktionen
und Bedingungen wählen außer bei Anklickbarkeit numerische Klassen.
Der Export setzt für aufnehmbare Gegenstände bereits die Klasse
`Pickable`, bietet im Objekteditor aber keine Anzeige und Zuordnung
einer eigenen Starteigenschaft.

[ScummC deklariert Klassen als benannte Ressourcen](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_parse.y#L402-L424)
und [weist mehrere Klassen direkt in der Objektdefinition zu](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_parse.y#L817-L855).
[Engine-Klassen](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/object.h#L47-L54)
und vorhandene Projekt-/Compiler-Belegung vor der Vergabe prüfen.

## Kleinster vollständiger Autorenablauf

- Im vorhandenen Objekteditor eine benannte Eigenschaft wählen oder
  dort neu anlegen und für den Spielstart zuweisen. Kein zusätzlicher
  Expertenbereich. Anzeigename und stabiler nativer Platz bleiben getrennt.
- In den vorhandenen Klassen-Aktionen und Interaktionsbedingungen
  dieselbe Eigenschaft unter ihrem Namen wählen. Bestehende numerische
  Projekte und die Anklickbarkeit behalten ihre Bedeutung.
- Erst vorhandene native Klassennummern und Compilerdeklarationen aus
  einem echten Export ermitteln. Eine eigene Klasse darf keine reservierte
  oder bereits benutzte Nummer übernehmen; eine echte Kapazitätsgrenze
  verständlich erklären. Bestehendes Pickable und mehrere
  Starteigenschaften in derselben nativen Klassenliste erhalten.
- Starteigenschaften in der Objektdefinition, nicht als nachträgliche
  Initialisierungsbefehle exportieren. Sonst könnten Raumwechsel oder
  Laden den veränderten Spielzustand unbeabsichtigt zurücksetzen.

## Gezielte Abnahme

1. Im normalen Editor zwei unabhängigen Gegenständen „Prüfpflichtig“
   zuweisen. Eine bestehende Klassenaktion löscht sie nur beim ersten
   Gegenstand. Beim zweiten Gegenstand eine weitere Eigenschaft und die
   vorhandene Aufnahmefunktion unverändert lassen.
2. Speichern, bei 430 px öffnen, Eigenschaften sowie Aktion und
   Bedingung kontrollieren; beide Browser exportieren bytegleich.
   Native Objektklassen im gelinkten DOBJ für jeden Gegenstand vor
   Spielstart prüfen, nicht nur den generierten Text.
3. Im unveränderten ScummVM zeigt eine reguläre Interaktion zunächst
   beide Gegenstände als prüfpflichtig. Nach dem Ändern gilt die
   Eigenschaft nur für den zweiten, auch nach Raumwechsel und
   Speichern/Laden. Aufnehmen bleibt möglich und beide ursprünglichen
   Enden des Referenzspiels bleiben erreichbar.
