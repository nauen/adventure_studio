# Wiederholen, bis das Spielziel erreicht ist

**2-V6, Teilnachweis im regulären Studio und in unverändertem ScummVM.**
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

## Nachweis im regulären Studio

[Browser- und Stock-ScummVM-Lauf 49158260534](https://github.com/nauen/adventure_studio/actions/runs/49158260534)
mit [Projekt, Exporten und Laufzeitbericht](https://github.com/nauen/adventure_studio/actions/runs/49158260534/artifacts/16695780030).

Im Station-7-Editor wurden die offene Wiederholung, die zwei
Wiederholungsaktionen in ihren Zweigen und die Übergabe eingestellt.
Die bei 430 px wieder geöffnete Projektdatei und das Spielarchiv sind
jeweils bytegleich mit der Desktop-Fassung. SHA-256 des Projekts:
`38d130a8fcca5d28da2f100ec2152d1d8fa6c86d6bc66ccc557138ff3caf3527`;
des Archivs: `5a7980f2a883786bbb14fb27fbe6afcce75f847e5d6c2a24693f60fda0430283`.

Im unveränderten ScummVM blieb die Schleife bei bereits erfüllter Bedingung
bei null Durchläufen und übergab einmal. Beim Ändern des Spielwerts im
laufenden Spiel wurde der Rest des ersten Durchlaufs übersprungen; die
Schleife endete beim erneuten Prüfen und übergab genau einmal. Ein
ausdrücklicher Stopp führte nur die Aufräumaktion aus. Beide bisherigen
Enden und der Kontrollspielstand blieben erhalten. Verschachtelte
Schleifen wurden nicht geprüft. Die Pflichtabnahme 2-V6 bleibt offen.
