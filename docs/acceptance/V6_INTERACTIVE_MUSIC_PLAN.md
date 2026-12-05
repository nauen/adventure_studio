# Station 7: Musik an der laufenden Szene ausrichten

Vorbereitung für **2-V6** (U02). Die vorhandenen Aktionen zum Starten und
Stoppen einer MIDI-Ressource bleiben unverändert. Im normalen Interaktionseditor
soll eine laufende Musikspur leiser werden, damit ein Funkhinweis über ihr
verständlich bleibt, und danach wieder lauter werden. Die Musik darf dabei
nicht neu starten. Kein allgemeines Befehlsfeld, keine Audio-Nachbearbeitung und
kein digitales iMUSE aus v7.

## Nativer Vertrag der festgelegten Laufzeit

- [ScummVM 2.8: soundKludge](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/sound.cpp#L1183-L1203)
  reiht MIDI-Befehle ein; das ist kein synchroner Pegelzugriff auf den Mixer.
- [iMUSE-Spieler](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/imuse/imuse.cpp#L855-L865)
  benötigt die bereits aktive Soundressource. 0x0102 setzt
  [die Lautstärke der Ressource](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/imuse/imuse.cpp#L907-L919),
  nicht einen globalen Menüwert. Der [zulässige Pegel](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/imuse/imuse_player.cpp#L795-L808)
  ist 0–127.
- 0x010D startet den
  [nativen Fader](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/imuse/imuse.cpp#L950-L954).
  Die [Dauer](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/imuse/imuse_player.cpp#L975-L983)
  wird in Hundertstelsekunden aufgelöst. Eine
  [Fahrt auf null](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/imuse/imuse_player.cpp#L1005-L1015)
  beendet den iMUSE-Spieler; sie ist kein still laufender Track. Daher
  „ausblenden und stoppen“ von „leiser und weiter“ unterscheiden.
  [Null mit Dauer null](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/imuse/imuse_player.cpp#L917-L929)
  ist wiederum ein nativer Sonderfall; nicht stillschweigend mit Stoppen
  gleichsetzen. Ein neuer Fader beginnt am bisherigen Faderziel, wenn er
  einen noch aktiven Fader ersetzt. Escape muss einen laufenden Fader
  nachweisbar beenden und den vorgesehenen Endpegel setzen; ein einfacher
  Pegelbefehl ist ohne Spielnachweis dafür nicht ausreichend.

## Beobachtbare Abnahme

1. Im vorhandenen Station-Projekt eine zusammenhängende Musikphase wählen.
   Wenn die kurze Melodie keinen vergleichbaren Messabschnitt erlaubt, eine
   eigene längere Original-MIDI-Datei normal im Studio importieren:
   wiederholte identische Töne mit konstantem Anschlag für den Pegel, dazu
   ein klar hörbarer Wechsel an einem bekannten Zeitpunkt, um einen
   unbeabsichtigten Neustart zu erkennen. Die [Testphrase](../../tests/station_imuse_fixture.py)
   verwendet 24 Sekunden identische Anschläge mit einem Oktavwechsel bei
   Sekunde 16; [der Strukturtest](../../tests/test_station_imuse_fixture.py)
   prüft die MIDI-Ereignisse unabhängig. Das ist noch kein Laufzeitnachweis.
2. Im regulären Editor während der Musik eine Pegelabsenkung mit Dauer
   einfügen, den Funkhinweis beibehalten, anschließend auf den Ausgangspegel
   zurückkehren. Die Szene speichern und frisch öffnen, dann verlinken.
3. In unverändertem ScummVM dasselbe Exportpaket spielen. In einer
   ungeschnittenen Tonaufnahme zuerst hohe und dann niedrige Musikintervalle
   vergleichen, einen vorhandenen Funkhinweis separat vom Musiksignal
   messen und den musikalischen Wechsel in ursprünglicher Abspielreihenfolge
   erkennen. Ein bloßer Pegelabfall (Musik könnte gestoppt sein) reicht nicht.
   Ein Kontrolllauf derselben Tondatei mit unverändertem Pegel dient der
   Unterscheidung vom natürlichen Abklingen einzelner Instrumente.
   Das [Messwerkzeug](../../tests/station_imuse_level_oracle.py) vergleicht
   den Tonanteil in deckungsgleichen Fenstern statt globaler Lautstärke. Es
   richtet einen Lauf nur am ersten Noteinsatz aus, nicht am späten Marker,
   und prüft die Rückkehr über zwei aufeinanderfolgende Messfenster.
   [Negativtests](../../tests/test_station_imuse_level_oracle.py) verwerfen
   unveränderten Pegel, Stummschalten trotz Nebenton, Neustart und eine nur
   vorübergehende Wiederherstellung. Diese Tests sind noch keine Spielabnahme.
4. Normale Fortsetzung und Escape mitten in der Absenkung müssen denselben
   vorgesehenen Endpegel erreichen. Nach Escape noch mehrere Sekunden prüfen,
   damit ein weiterlaufender alter Fader nicht nur zufällig kurz passt.
   Beide bisherigen Spielenden müssen erreichbar bleiben.

Noch offen: Autorenweg, genaue Endzustandsbehandlung und realer Audiobeleg.
Weitere iMUSE-Befehle bleiben im Umfang, zählen aber nicht über diese Probe
als umgesetzt.

## Engster Laufzeitversuch vor der UI-Integration

Für einen **positiven** Endpegel den laufenden Lautstärkefader mit
`soundKludge(269, RaumMusik, Endpegel, 0)` ersetzen. Der [Parameter-Slot](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/imuse/imuse_player.cpp#L961-L983)
wird für denselben Parameter wiederverwendet; Dauer null setzt bei positivem
Ziel einen Ein-Tick-Fader. Anders als „alle Fader löschen“ lässt das
andere Musikparameter unangetastet. Der Audiotest muss bestätigen, dass
der Endpegel tatsächlich bleibt und kein Wiedereinstieg am Anfang entsteht.
Nicht auf das Sonderverhalten für Zielpegel null übertragen.

Für den ersten Lauf den Endpegel beim normalen Abschluss und bei Escape
explizit gleich definieren. Prüfen, ob ein langer Fader mehr als ein
Zeitfenster sicher unterstützt: [die Interpolation](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/imuse/imuse_player.cpp#L997-L1006)
multipliziert die Pegeldifferenz mit Mikrosekunden in einem vorzeichenbehafteten
32-Bit-Zwischenwert. Keine ungetestete Grenze aus der UI ableiten.

## Implementierter Kandidat, Abnahme ausstehend

Der normale Interaktionseditor bietet „Musiklautstärke ändern“ mit Zielpegel
in Prozent und Dauer in Sekunden. Das gespeicherte Format unterscheidet den
Pegel von den vorhandenen Start-/Stopp-Aktionen. Der feste
[ScummC-Primitive `imPlayerFade`](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h)
setzt den Pegel ausschließlich für die dem Raum zugewiesene aktive MIDI-Ressource.
0 Sekunden lassen einen alten Fader auf den neuen positiven Endpegel
umschalten. Eine eigene Stille-/Stop- und Wiederanlaufsemantik bleibt getrennt.
Die sichere Dauergrenze ergibt sich aus der größtmöglichen Pegeldifferenz
zum ausgewählten Ziel und der 32-Bit-Interpolation, nicht aus einem Testlimit.

[Chrome-Probe](../../tests/gradio_browser_station_music_level.py): Im regulären
Station-Projekt im Kontrollraum MIDI und einen unabhängigen Funksignalton
zuweisen; „Ziehen“ am vorhandenen Werkzeug senkt die Musik, lässt den Funk
hörbar und stellt den Ausgangspegel wieder her. Speichern, frisch öffnen
und den Export in unverändertem ScummVM [hören und messen](../../tests/replay_station_music_level.py).
Die ursprünglichen Station-Spielpfade bleiben eine getrennte Regression im
selben exakten Export. Bis Browserverlauf und Spieltest grün sind, ist diese
Funktion nicht abgenommen.

## Browser-Export und Korrektur des Audio-Maßstabs

Der [Chrome-Lauf](https://github.com/nauen/adventure_studio/actions/runs/47506018329/artifacts/15926743672)
hat die Wirkung als 30 % für 2,75 Sekunden gespeichert, exakt wieder geöffnet
und verlinkt. Der Prozentwert bezeichnet den nativen iMUSE-Regler, nicht
lineare PCM-Amplitude. [ScummVM](https://github.com/scummvm/scummvm/blob/v2.8.1/engines/scumm/imuse/imuse_player.cpp#L795-L805)
skaliert mit (Pegel + 1) / 128. [FluidSynths CC7-Standardmodulator](https://github.com/FluidSynth/fluidsynth/blob/v2.3.4/src/synth/fluid_synth.c)
und [Pegelkurve](https://github.com/FluidSynth/fluidsynth/blob/v2.3.4/src/gentables/gen_conv.c)
ergeben im verwendeten SoundFont-Profil etwa 9,3 % Amplitude bei nativem
Pegel 38. Die Testprobe prüft dieses Ziel von beiden Seiten, nicht nur
„leiser“. Auch der späte Ton wird mit dem Spektrum am selben Zeitpunkt
im unveränderten Kontrolllauf verglichen: Die Orgel hat schon am Anfang
Obertöne und im Markerton einen tiefen Anteil. Unveränderte Musik,
Stummschalten, falscher Pegel, Neustart und instabile Rückkehr bleiben rot.

Die vorhandene Aufnahme misst 9,23 % und bestätigt die spätere Rückkehr
zur ursprünglichen Lautstärke. Die Neuprüfung nutzt denselben
Chrome-Export ohne erneutes Kompilieren; die ursprünglichen Station-Enden
aus demselben Spiel sind weiterhin Pflicht.

## Für Station 7 nachgewiesen

[Regulärer Chrome-Autorenablauf](https://github.com/nauen/adventure_studio/actions/runs/47506018329/artifacts/15926743672) und
[Wiedergabe in unverändertem ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47508500054/artifacts/15928595073) stimmen bei beiden
verlinkten Spieldateien überein. Nach dem Absenken auf den nativen
Reglerwert 30 % läuft die Musik hörbar weiter und kehrt auf den
Ausgangspegel zurück; der späte Ton setzt im selben Takt ein.
Escape stoppt den Funk und stellt die Musik wieder her, ohne sie neu
zu starten. Beide bisherigen Station-Endläufe bestanden im selben Export.

Konkrete Messung relativ zum unveränderten Kontrolllauf: 0,963 vor der
Aktion, 0,076 beim abgesenkten Ton, 0,966 nach Rückkehr und 0,995 beim
späten Ton. Escape: 0,997 beim ersten Fenster, 0,975 mehrere Sekunden
später und 0,995 beim späten Ton. Funk nach Escape: 34 statt rund 9041.
Andere Spielerparameter, globale Kanalsteuerung, positive Fader für
weitere Geräteprofile und der Sonderfall Pegel null sind nicht belegt.
