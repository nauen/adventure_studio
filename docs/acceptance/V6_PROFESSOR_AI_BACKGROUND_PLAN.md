# Professor: Bild und Dialog vor der Übernahme prüfen

Vorarbeit für die KI-Phase, noch nicht in `main` integriert und keine
Phasenabnahme. Der Test verwendet einen lokalen, reproduzierbaren
Testanbieter statt eines Kredits oder API-Zugriffs.

- [Chrome](https://github.com/nauen/adventure_studio/actions/runs/47863840262/artifacts/16077824418)
  zeigt das alte und vorgeschlagene Office-Bild. Ein gleichnamiger
  Bildtausch mit anderen Bytes entwertet den Vorschlag; der nach dem
  abgewiesenen Versuch gespeicherte Stand ist bytegleich zum Original.
  Das gebundene Bild und die geprüfte Dialogzeile werden gemeinsam
  übernommen, gespeichert und im normalen Studio neu geöffnet.
- [Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47864613627/artifacts/16081585453)
  spielt genau .000/.001 und Projekt-JSON aus diesem Studio-Export.
  Die genehmigte Bildstelle umfasst 4096 sichtbare Pixel bei zweifacher
  Darstellung. Die neue Antwort bleibt ohne Notizbuch gesperrt,
  erscheint mit Notizbuch, und dieses bleibt erhalten. Beide bekannten
  Endwege bestehen, einschließlich des geladenen Entscheidungswegs.

Der Geltungsbereich ist ein gebundener Raumhintergrund mit einem
begleitenden Dialogvorschlag. Weitere Ressourcentypen, Anbietergrenzen
und Vorarbeiten der gesamten KI-Phase bleiben getrennt. Integration
nach den vorausgehenden Produktphasen.
