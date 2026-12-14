# Mehrere sichtbare Bildzustände eines Raumobjekts

**2-V6: vier sichtbare Zustände im regulären Studio und in unverändertem ScummVM nachgewiesen.** Eine Tür, Anzeige oder Maschine kann mehr als drei
unterschiedliche Bilder zeigen, ohne sie durch mehrere überlagernde Objekte
nachzubauen. Der normale Objektbildeditor verwaltet die Zustandsliste.

## Grenze des unveränderten Exportwegs

- Der [gepinnte Parser](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_parse.y#L859-L896)
  liest eine Liste von Bildern mit optional jeweils eigenen Masken.
  Der [Writer](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_roobj.c#L1194-L1243)
  schreibt die Anzahl und iteriert über die Bildblöcke. Der [Bild-Tag](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_roobj.c#L1259-L1266) verwendet allerdings `0 + Index` als einzelnes ASCII-Zeichen. Ab zehn entstehen Zeichen wie `:` statt der von ScummVM erwarteten Hex-Ziffer. Der [Linker](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_ld.c#L669-L694) schreibt diese Bild-Tags unverändert weiter.
- Die [feste klassische ScummVM-Bildtabelle](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/object.cpp#L1377-L1425)
  reicht von IM00 bis IM10 (hexadezimal, Zustand 16). Ein 8-Bit-Zustandswert
  bedeutet nicht, dass der Interpreter 255 sichtbare Bilder adressieren kann.
  Zustand 0 bleibt ausgeblendet. Der gepinnte, unveränderte ScummC-Exportweg ist daher auf sichtbare Zustände 1–9 begrenzt, obwohl der Interpreter mehr Tags kennt. Die obere exportierbare Grenze noch mit echten Linkerdaten und ScummVM bestätigen.
- Die Grenze auf drei sichtbare Bilder lag in Studio-Speicherung, Editor,
  Uploadprüfung und Writer; eine vierte Sonderbehandlung würde nur die
  künstliche Grenze verschieben. Masken je Bild bleiben von der Anzahl
  der Bilder getrennt.

## Kleinste vollständige Lösung

Die vorhandene Objektbildbearbeitung als eine Liste zugänglicher
Bildzustände verwenden. Bilder hinzufügen, einzeln ersetzen und für
Interaktion oder Bedingung wie bisher einen Zustand wählen. Beim Entfernen
eines verwendeten Zustands auf die Referenz hinweisen, statt die Logik
durch stilles Umnummerieren zu ändern. Keine neue Expertenansicht und
keine weitere Uploadbox pro Bild. Vorhandene Größen-, Paletten- und
Maskenprüfung auf die Liste anwenden. Alte Projekte und Exportdateinamen
für die ersten drei Zustände unverändert lassen. Zahlencodes und
Rätselbedingungen nicht mit der Menge vorhandener Bilddateien verwechseln:
Vorhandene rein logische Zustandswerte auf Verträglichkeit separat prüfen.

## Nachweis im regulären Studio

[Browser- und Stock-ScummVM-Lauf 49148732994](https://github.com/nauen/adventure_studio/actions/runs/49148732994)
mit [Projekt, beiden Exporten, Bildern und Laufzeitbericht](https://github.com/nauen/adventure_studio/actions/runs/49148732994/artifacts/16690712969).

- Die Statusanzeige in Station 7 erhielt im normalen Editor drei zusätzliche
  Bilder. `Open` setzt Bild 4; `Close` stellt das Grundbild nur wieder her,
  wenn Bild 4 aktiv ist. Nach dem Wiederöffnen bei 430 px ließ sich Bild 4
  auch dort in den Bild- und Maskenauswahlen wählen.
- Gespeichertes Projekt und verlinktes Exportarchiv sind bei 1440 und 430 px
  jeweils bytegleich. SHA-256 des Projekts:
  `40c2c884ff51b9e2ce43a686a63541eeeae8550c18f794b5a35e97177c45bf24`.
  SHA-256 des Archivs:
  `f691f49fbb6a9392d8be4649d0f651d969bd6ee03032dd01c86dc8115867cef9`.
- Stock ScummVM spielte die unveränderten verlinkten Dateien aus diesem
  Export. Die Bildfarbe erschien in 932 Pixeln der Statusanzeige (vorher
  und nach dem bedingten Zurückschalten: 0). Beide bisherigen Enden und
  der unveränderte Kontrollspielstand sind im Bericht bestätigt.

Lokale Tests prüfen unter anderem Masken je zusätzlichem Zustand,
bestehende Exporte, ungültige Verweise und Quellcode für Zustand 9.
Eigene zusätzliche Masken, das Entfernen über die Oberfläche sowie das
höchste sichtbare Bild sind mit diesem ScummVM-Lauf nicht separat abgenommen.
Die Pflichtabnahme 2-V6 bleibt offen.
