# Prüfprotokoll

Stand: 10.12.2026. **Gemessen** sind die tatsächlich ausgeführten lokalen Programme und deren Ergebnisse. Die Tests enthalten ausschließlich synthetische Daten, keine Originalassets.

| Prüfung | Ausgeführt / Ergebnis | Grenze |
|---|---|---|
| `make test` | 51 Tests erfolgreich | ISO/BIN/CUE, Trackoffsets, beschädigte Eingaben, Pfade, GAM/WPP/SPR/WMD/WHM/TIM, CD-Tabellenanker, Hashbindung, Audioheader, XA-Metadaten, Übergangsfields und Speicherpools; keine Gameplaytests |
| `make analyze` | Exitcode 0; vollständige lokale Analysepipeline erfolgreich | Liest vorhandene Extraktion, keine erneute Assetextraktion |
| Originaldisc | 2.287 Dateien, 30 Form-2-Dateien; Trägerhash unverändert | Kein EDC/ECC-Check |
| Ressourcen | 816 GAM; 17.199 Laderecords; 2.232 Gruppen; null Decoderfehler über neun Varianten | Nur implementierte Strukturdecoder; nicht sämtliche dynamische Ressourcenbindungen |
| Sound | 52 WVD, 83 Banken, 36 SEQ; null Strukturfehler; 52 Sound-Loadsets / 130 Selektorzeilen | Header-/Allokationsanalyse, kein Referenzaudio gerendert |
| Streams | 30 Rohsektor-Extents, 13.443 Form-2-Sektoren | ADPCM/MDEC nicht dekodiert |
| Übergänge | 322 begrenzte Tabelleneinträge gelesen | Teilabdeckung, Erreichbarkeit unbekannt; ein Ziel außerhalb statischer Abschnittsgrenzen explizit dokumentiert |
| Ressourcenverteilung | 134 Abschnitte; Quell-CSV-Hashes im Verteilungsreport gebunden | Keine gewichtete Gameplayverteilung, kein Runtime-Peak |
| Speicherrahmen | 40 Pool-/Varianten-/Szenariobudgets validiert | Geschätzte Allokationen, zwei absichtlich ausgewiesene CD-only-Stressüberläufe |
| Quellen | Drei lokale Git-Bäume/Commits inventarisiert | Kein unabhängiger Matchingbuild; Submodule nicht vollständig initialisiert |
| Syntax | `python3 -m py_compile tools/*.py tests/*.py` erfolgreich | Kein Zielhardware-Compilerlauf |
| Git-Schutz | `tools/check_repository.py` PASS; Original-/Referenz-/Generatpfade ignoriert | Prüft Git-Kandidaten, Pfade, binäre Präfixe und erreichbare Objektpfade; keine juristische Herkunftsklassifikation |

Der Budgetvalidator nennt im normalen Modus die rechnerischen Überläufe von **24.576 B SDRAM** und **49.152 B CD Program RAM** für den CD-only-Stressentwurf. Das ist erwartetes Modellverhalten. `--strict` muss dafür Exitcode 1 liefern; die Einheitsprüfung kontrolliert die exakten Überläufe. Ein normaler Exitcode 0 bedeutet nur gültiges Budgetmodell, keine reale Speicherpassung.

[ENVIRONMENT.json](ENVIRONMENT.json) hält Python-/Hostarchitektur und die tatsächlich im PATH gefundenen Werkzeuge fest. Python-Analysetools liefen unter macOS ARM64. MIPS-/SH2-Compiler, wasm2c/wasm-opt und Docker wurden im PATH nicht gefunden; außerhalb des PATH wurde kein vollständiges SDK-Inventar behauptet. Kein fremder Spielcode wurde ausgeführt.

## Reproduzierbarkeit

Nach `make analyze` wurden die Metadatenwerkzeuge erneut in einen ignorierten Prüfbereich ausgeführt und die deterministischen JSON-/CSV-/Markdown-Ergebnisse byteweise verglichen; Einzelheiten des tatsächlichen Vergleichs werden in [REPRODUCIBILITY.json](REPRODUCIBILITY.json) protokolliert. [PROVENANCE.json](PROVENANCE.json) bindet Berichte an Werkzeug-, Test- und Konfigurationshashes sowie die Disc-/Referenzidentität.

Kein SH2-/68000-Spielbuild, kein unabhängiger MIPS-Matchingbuild und kein Test auf Original-Sega-Hardware wurde ausgeführt. Deshalb bleiben 25/20 FPS, vollständige Spielbarkeit, echte gleichzeitige Speicherpeaks, Klangtreue und Flashmodul-Kompatibilität offen. Erfolgreiche Parsertests werden nicht als Ersatz dafür ausgegeben.

Der abschließende Testlauf umfasst **51 bestandene Tests**. Der anschließende Reproduktionslauf bestand **acht Werkzeuge und 42 byteweise Dateivergleiche ohne Abweichung**, einschließlich der ergänzten gebietsbezogenen Audio-Abhängigkeiten. Die fünf offenen Audioselektorzuordnungen und der unvollständige Übergangsgraph sind in den Metadaten erhalten; ein erfolgreicher Vergleich macht diese Unbekannten nicht zu geprüften Laufzeitbefunden.
