# Projektziele und Nachweisregeln

Stand: 10.12.2026. Phase 0 untersucht die Grundlage einer originalgetreuen PAL-Portierung von Tombi! auf Mega Drive + 32X + Mega-CD. Ein vollständiger Renderer und die eigentliche Spielportierung sind nicht Bestandteil dieser Phase. Phase 1 beginnt erst nach Auswertung der Ergebnisse.

## Verbindlicher Rahmen

- PAL-Hardware und 50-Hz-Ausgabe; Ziel 25 Bilder/s, vorläufige Untergrenze 20 Bilder/s. Die Simulation darf dadurch nicht ungeprüft verlangsamt werden.
- Lokale Originaldisc als Grundlage. Gemessen ist `SCES_013.30`; Hash-/Quellenabgleich ordnet sie Rev. 0 und dem Sprachset Englisch, Französisch, Deutsch, Italienisch, Niederländisch zu. Andere PAL-Discsets bleiben getrennte Varianten.
- Modul + Mega-CD ist bevorzugter Untersuchungskandidat. Reine 32XCD ist ausdrücklich als Vergleich enthalten; die endgültige Entscheidung bleibt messungsabhängig.
- Moduldatei maximal 4.194.304 B inklusive Header und Padding. Keine zusätzliche RAM-Erweiterung und kein unbestätigter Mapper. Kompatibilität zum konkreten älteren EverDrive ist noch zu testen.
- Spiellogik, Levelstruktur, Ereignisse und vorhandene Sprachen erhalten. Gebietswechsel mit Ladepausen erlaubt. Grafik darf vereinfacht werden, solange Spielbarkeit und Wiedererkennung gewahrt bleiben.
- Originale sowie entpackte/konvertierte Ableitungen bleiben ausschließlich lokal in ignorierten Verzeichnissen. Das Repository erhält Werkzeuge, Metadaten und Dokumentation.

## Bedeutung der Ergebnisarten

| Kennzeichnung | Bedeutung | Beispiel |
|---|---|---|
| **gemessen** | aus lokalen Bytes oder tatsächlich gelesenen Quell-/Handbuchstellen festgestellt | SHA-256, Dateilänge, validierter Polygonbestand; Quellcodebefund bedeutet keine beobachtete Ausführung |
| **berechnet** | explizite Ableitung aus angegebenen Werten | Summe expandierter Container; Bytes je Framebuffer |
| **geschätzt** | Entwurfsannahme mit noch fehlendem Messnachweis | Texturbudget, CPU-Zuordnung, Konvertierungsqualität |
| **unbekannt** | mit vorhandenen Nachweisen nicht entschieden | tatsächlich gleichzeitiges Laufzeitmaximum, SH2-FPS, exaktes EverDrive-Modell |

Leere CSV-Felder und JSON `null` bedeuten **unbekannt**, niemals null Byte oder null Polygone. Eine überprüfte Formatquelle und eine erfolgreiche Dekodierung werden getrennt von einem Hardwarebenchmark behandelt. Upstream-Fortschrittsangaben sind als solche zu lesen.

## Abnahme

Quellenprüfung, systematische Ressourcenerfassung, Architekturvergleich, getrennte Speicherbudgets, Risiken, Empfehlung und getestete Werkzeuge müssen vorliegen. Offene Decoder, fehlende Laufzeitbelegung und nicht gemessene Leistung sind ausdrücklich auszuweisen. Der [Phase-0-Bericht](../reports/PHASE_0_REPORT.md) enthält den tatsächlichen Erfüllungsstand; Dokumente allein ersetzen keine fehlenden Nachweise.
