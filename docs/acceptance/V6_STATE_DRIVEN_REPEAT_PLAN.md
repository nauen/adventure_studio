# Wiederholen, bis das Spielziel erreicht ist

**2-V6, Vorbereitung; noch kein regulärer Autorenweg nachgewiesen.**
Eine Maschine soll einen Ablauf wiederholen, bis eine Spielmarke gesetzt
oder ein Rätselwert erreicht ist. Dann soll dieselbe normale Folge genau
einmal starten. Die Anzahl ist zur Autorenzeit unbekannt. „Ablauf nur
fortsetzen, wenn“ beendet den Aufruf per `return` und erreicht diese
Übergabe gerade nicht. Der ausdrückliche Stopp löst dagegen die
Abbruchaktionen aus. Beides bleibt unverändert.

## Kleinste vollständige Lösung

Die vorhandenen normalen Wiederholungsaktionen und den Wenn-Zweig
zusammensetzen: Bei einer Bedingung im offenen Wiederholungsmodus
„Wiederholung beenden“ oder „Nächster Durchlauf“ einsetzen. Steht die
Bedingung am Anfang, kann der erste Durchlauf ausfallen; am Ende läuft der
Körper mindestens einmal. Der Autor verwendet dieselben Namen, Spielmarken,
Spielwerte und realen Objektzustände wie bisher. Keine zweite
Bedingungsmaske und kein Rohscript. Hauptablauf ohne Wiederholung und
„Beim Stoppen“ bleiben davon getrennt.

Die vorbereitete Ausgabe nutzt den vorhandenen ScummC-While-Block mit
demselben Schleifenlabel wie die feste Wiederholung. Der Compiler
[verlegt break und continue](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_code.c#L976-L1050)
bei While an Ende bzw. Bedingung. Vor jedem offenen Continue muss der
Scheduler einmal freigegeben werden; ein normales Break hat nicht noch
einen künstlichen Warteschritt. Die Übergabe bleibt nach der Schleife.
Ohne neuen Pfad alte Daten und erzeugten Quellcode unverändert lassen.

Bei offener Wiederholung eine Übergabe erst nach dem Einfügen von
„Wiederholung beenden“ speichern. Die vorhandene Zyklusprüfung bewertet
ein mögliches frühes Ende vor einer Warteaktion weiterhin als unmittelbare
Übergabe. Nach der Kompilierung prüft der Export den Vorwärts- und
Rücksprung vor dem Übergabebefehl; ein übergelaufener 16-Bit-Sprung ist
kein gültiger Export. Editor- und Laufzeitprüfung bleiben getrennt von den
lokalen Modell- und Sprungtests.

## Abnahme vor Integration

In Station 7 dieselbe offene Wiederholung aus einem normalen Ereignis starten.
Bei bereits erfüllter Bedingung kein Durchlauf, genau eine Übergabe. In
einem zweiten Lauf im Körper mindestens einen Schritt ausführen, einen
Durchlauf per Bedingung überspringen, die echte Spielmarke bei laufender
Wiederholung ändern und danach genau einmal regulär übergeben. Im dritten
Lauf ausdrücklich stoppen: nur Abbruchaktion, keine Übergabe. Bei der
Endprüfung sollen beide bisherigen Spielenden und der Kontrollspielstand
erhalten sein. Desktop und 430 px wieder öffnen, dieselben Spieldateien
exportieren und dieses Paket in unverändertem ScummVM spielen. Vor allem
auch eine zu große native Sprungweite gezielt ablehnen.
