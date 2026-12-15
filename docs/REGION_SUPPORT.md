# Verbindliche Regionsstrategie

PAL ist Entwicklungs- und Abnahmeplattform. NTSC-Hardwaretests beginnen erst nach
weitgehend abgeschlossener Spielportierung. Keine NTSC-Hardwarekompatibilität
wird behauptet. Gemeinsames ROM und gleiche Daten-CD bleiben das Ziel.

Main68k liest Bit 6 des Versionsregisters 0xA10001 und liefert über Befehl 0x0400
50 beziehungsweise 60 nominale VBlank-Hz. Die FPS-Anzeige verwendet diesen Wert.
FRT bleibt CPU/128 in rohen Ticks; Tickumrechnung muss nach Region und gemessener
Kalibrierung erfolgen. Planungswerte: PAL SH2 ca. 23,0 MHz, NTSC ca. 23,01 MHz;
keine Genauigkeitsbehauptung aus diesen gerundeten Werten. Gemessene
VBlank-Zeiten ersetzen nominale 20 beziehungsweise 16,67 ms bei der Abnahme.

Spätere Simulation: feste PAL-Originalsemantik mit 50 Simulationsschritten/s,
Zeitakkumulator unabhängig von Präsentation und ausgelassenen Frames. Noch keine
Spiellogik implementiert. Audio verwendet Samplepositionen, Video rationale
Zeitstempel; beide werden auf eine gemeinsame regionsunabhängige Zeitbasis
abgebildet. Keine Kopplung der Abspielgeschwindigkeit an VBlank. Spielstände
speichern logische Simulationszustände und versionsgebundene Ressourcen-IDs,
keine regionalen Tickzahlen oder Hardwareadressen. MCR1 ist big-endian und
regionsunabhängig. Audio, Video und Spielstände sind Architekturvorgaben, keine
bereits implementierten Subsysteme.
