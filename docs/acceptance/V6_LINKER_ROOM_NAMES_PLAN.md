# Räume im verlinkten SCUMM-Spielpaket namentlich finden

**Vorbereitung; kein Nachweis eines Studio-Exports mit Raumnamen.**
Der Inspektor ordnet bereits alle Ressourcen verlässlich einer nativen
Raum-ID zu. Ein Projekt mit mehreren Räumen soll nicht anhand dieser
Ziffern oder der Reihenfolge im Quellprojekt erraten werden müssen.

- Im vorhandenen Export-Inspektor Namen nur dann anzeigen, wenn sie das
  geladene Paket selbst im nativen v6-Verzeichnis `RNAM` enthält. Die
  numerische Raum-ID bleibt sichtbar und bleibt der Filterschlüssel;
  Ressourcendateien oder Download-Namen ändern sich nicht. Bei einem alten
  Paket ohne Namen weiterhin nur die reale ID verwenden.
- [ScummC-Linker](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_ld.c#L1227-L1250):
  `-write-room-names` schreibt je Raum ein ID-Byte und neun mit FF
  codierte Namensbytes. Das verkürzt längere interne Namen; ID
  und Name zusammen zeigen, nicht als eindeutigen Projekt-/Dateinamen
  darstellen. `-rooms` ist **eine andere Fähigkeit** und schreibt
  separate LFLF-Dateien, keine Namenstabelle.
- Nächste Produktabnahme: vorhandenen Export um eine normale Option
  „Raumnamen im Paket mitgeben“ ergänzen. Unveränderte bisherige Exporte
  ohne Namen beibehalten, nur den echten Linkerschalter aktivieren.
  Beim Desktop-/Handy-Export gleichen Namen und IDs prüfen, bei längerem
  Raum den tatsächlich geschriebenen Namen zeigen. Ein .000-Diff muss
  auf RNAM beschränkt bleiben; .001 muss bytegleich sein. Exakt das
  benannte Paket ohne Nachbearbeitung in stock ScummVM starten. Beim
  Wechsel zu älterem Paket keine alten Label übernehmen.
