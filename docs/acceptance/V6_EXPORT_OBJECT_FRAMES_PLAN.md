# Objektbilder eines vorhandenen Spielpakets weiterverwenden

Der normale Inspektor eines gebauten Spielpakets kann bereits den
originalen Objektbildblock (OBIM) entnehmen. Den Block kann man jedoch
nicht als bearbeitbares Bild in das vorhandene Objektwerkzeug
übernehmen. Das ist ein anderes Problem als der bereits belegte
Raumhintergrund. Für eine ausgewählte Objektgrafik soll der Inspektor
die tatsächlich vorhandenen Zustände als indizierte PNGs anbieten.

- Normalen Ressourcenfilter und Einzelauswahl beibehalten, nur die
  tatsächlich enthaltenen Bildzustände zur Wahl stellen. Kein
  neuer Importbereich, keine externe Umwandlung. Der bisherige
  Originalblock-Download behält alle Bytes und bleibt verfügbar.
- Der gepinnte [ScummC-Objektschreiber](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_roobj.c#L907-L919)
  erzeugt diese Bilder mit denselben **undurchsichtigen** SMAP-Familien
  wie der Raumhintergrund. [IMHD](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/write.c#L503-L520)
  führt die native Objekt-ID und eigene Breite/Höhe; ein Zustand ist
  IM01, IM02 usw., kein neuer Raum. Den vorhandenen Decoder nutzen.
  Die erste native Palette **dieses** Raums verwenden, gleiche RGB-
  Werte auf unterschiedlichen Indizes nicht zusammenfassen und Index
  null für diese undurchsichtigen Blöcke nicht transparent machen.
- Eine nicht vorhandene Bildnummer, eine ungültige Geometrie oder
  eine nicht unterstützte Kodierung klar ablehnen. Masken/Z-Ebenen,
  fremde transparente Kodierungen und Verblogik nicht als Teil des
  PNG ausgeben oder als übernommen kennzeichnen.

**Gezielte Abnahme:** Das [vorhandene Station-7-Archiv](https://github.com/nauen/adventure_studio/actions/runs/48795667899/artifacts/16528506574)
enthält 25 OBIM-Blöcke und 27 Zustandsbilder. Zwei Objekte haben jeweils
IM01 und IM02; Räume enthalten mehrere gleichartige Blöcke. Einen
passenden Zweizustandsgegenstand mit unterschiedlichen Indizes im
normalen Inspektor auf Desktop und Handy wählen, beide PNGs gegen
echte Objektgröße, Pixel und Palette vergleichen. Einen Zustand im
etablierten indizierten Objektimport wieder einsetzen und speichern,
mobil neu öffnen. Der Export soll die beiden nativen Originaldateien
bytegleich wieder erzeugen, wenn wirklich dieselben Indizes übernommen
wurden; in diesem Fall den vorhandenen originalen Spielnachweis
wiederverwenden. Den erstmaligen Browserpfad und den Vergleich
nach einem Ressourcen- oder Zustandswechsel getrennt prüfen.

## Nachweis im regulären Studio

[Browser, PNGs und Exportvergleich](https://github.com/nauen/adventure_studio/actions/runs/48806078012/artifacts/16532923236):
Desktop und Handy laden vom Fensterpult in der Schleuse dieselben zwei
indizierten PNGs mit unterschiedlichen Bildern und exakten Palettenplätzen
herunter. Bei einem Zustands- oder Filterwechsel wird die alte Datei
entfernt. IM02 im etablierten Objekteditor wieder einsetzen, speichern
und bei 430 px frisch öffnen. Beide neuen Spielpakete sind bytegleich
(`194ca8757732baaf1876e08e2d3b8f480fa48a132ed7cfaffcf28ec83f85619e`).
Die beiden nativen Spieldateien sind zusätzlich bytegleich mit dem
[bereits in unverändertem ScummVM gespielten Original](https://github.com/nauen/adventure_studio/actions/runs/48795667899/artifacts/16528506574):
Seine beiden Enden und der Kontrollspielstand gelten für dieselben
Spielbytes. Keine erneute Laufzeitprobe für die unveränderten Dateien.
