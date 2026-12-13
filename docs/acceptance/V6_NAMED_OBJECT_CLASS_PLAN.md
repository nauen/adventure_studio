# Benannte Eigenschaften an einzelnen Objekten

Teilnachweis für 2-V6. Eigenschaften wie „Prüfpflichtig“ lassen sich
im normalen Objekteditor anlegen und mehreren Gegenständen für den
Spielstart zuweisen. Im Interaktionseditor dieselbe Eigenschaft namentlich
setzen, entfernen oder prüfen. Globale Spielmarken und „anklickbar /
unanklickbar“ bleiben davon getrennt.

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

## Nachweis im regulären Studio

[Browser und gelinkter Objektindex](https://github.com/nauen/adventure_studio/actions/runs/49132764444/artifacts/16684217042):
Im normalen Objekteditor erhält das Ersatzrelais „Prüfpflichtig“, das
Werkzeug „Prüfpflichtig“ und „Zerbrechlich“. Der Interaktionseditor
prüft und entfernt „Prüfpflichtig“ am Relais anhand des Namens.
Die gespeicherten Projekte und die Archive von Desktop und 430 px
sind jeweils bytegleich. Die beiden nativen Objektmasken erhalten
auch ihre bisherige Aufnehmbarkeit.

[Unverändertes ScummVM mit genau diesem Export](https://github.com/nauen/adventure_studio/actions/runs/49135945094/artifacts/16685766975):
Die Prüfung am Relais zeigt beim Start die aktive Eigenschaft
(8.064 Farb-Pixel im Sichttest). Nach dem Entfernen bleibt die Farbe
auch nach einem Raumwechsel aus. Laden des davor angelegten
Spielstands stellt die Eigenschaft wieder her (erneut 8.064 Pixel).
Beide bestehenden Station-7-Enden und der Kontrollspielstand
bleiben unverändert.

Der Werkzeugzustand ist im verlinkten Objektindex getrennt belegt;
er wurde nicht als zweite Laufzeitprüfung gespielt. Mehrfachbedingungen
für Objektklassen und native Sonderobjekte bleiben offene Fälle.
