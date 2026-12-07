# Phase 5: Reproduzierbarer Export eines vertonten Spiels

**Vorbereitung für 5-BUILD, keine Produktabnahme oder Veröffentlichung.**
Mit dem normalen Studio und der verwalteten ScummC-Installation wurde
dasselbe gespeicherte Professor-Projekt unabhängig in einer Desktop- und
einer mobilen Sitzung geöffnet und exportiert. Die beiden
[Studio-Downloads](https://github.com/nauen/adventure_studio/actions/runs/47778960257/artifacts/16041379560)
sind bytegleich. Die drei Spieldateien stimmen exakt mit denen überein,
die [unverändertes ScummVM im reinen Spielerordner](https://github.com/nauen/adventure_studio/actions/runs/47770358882/artifacts/16037762680)
mit Sprache, Untertiteln, Escape und beiden Enden geprüft hat.
Das gespeicherte Projekt blieb dabei unverändert.

Nächster vorbereiteter Negativtest: Nach einem gültigen Download einen
nicht vorhandenen Compilerordner wählen. Der Export soll den Fehler
anzeigen, der alte Download darf nicht wie ein neuer erscheinen.
Anschließend den ursprünglichen Pfad wiederherstellen und denselben
Download neu erzeugen. Das ist noch nicht abgenommen.
