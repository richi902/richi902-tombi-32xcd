# Originaldaten und Ressourcenformate

Stand: 10. Dezember 2026. **Gemessen** bezeichnet die lokal gelesenen Bytes und validierten Strukturen; **berechnet** bezeichnet daraus gebildete Summen; **geschätzt** bezeichnet Planungsannahmen; **unbekannt** bezeichnet fehlende Nachweise. Die Metadaten enthalten keine Originalgrafiken, Texte, Audio- oder Programmbytes.

## Identität und Dateisystem

Die bereitgestellte Disc ist ein BIN/CUE mit einem `MODE2/2352`-Datentrack. Die ISO9660-Verzeichnisse enthalten 2.287 Dateien und `AREA00` bis `AREA19`. Der Bootname ist `SCES_013.30`; `EXE/MAIN0.EXE` hat SHA-1 `118459cef9b3747f57b13a498c475ffb8ab512ec` (**gemessen**). Dieser Hash entspricht der in [Tombi-Decomp, REV0.md](https://github.com/afsenovilla/Tombi-Decomp/blob/354570dd193441a81a77d1f9b83fe32743942b02/docs/REV0.md) dokumentierten PAL-Revision 0 (**berechnet durch Hashabgleich**, keine unabhängige Redump-Verifikation). Die Referenz nennt den Build vom 31. Juli 1998. Das Projektziel „PlayStation, 1997“ bezeichnet daher nicht das Baujahr dieser europäischen Disc.

Vollständige Trägerprüfsummen, Trackstruktur und Dateiliste stehen in [disc.json](../reports/disc/disc.json), [files.csv](../reports/disc/files.csv) und [DISC_REPORT.md](../reports/disc/DISC_REPORT.md). Der ISO-Inhalt umfasst 426.091.607 Bytes (**berechnet**). Ein Dateiname oder die Boot-ID allein beweist weder Pressungsrevision noch Sprachumfang.

`MAIN0.EXE` bis `MAIN8.EXE` und die zugehörigen neun Loaderfamilien sind vorhanden (**gemessen**). Die im Referenzcode zugeordneten neun Sprachindizes sind Englisch, Französisch, Deutsch, Italienisch, Niederländisch, Spanisch, Portugiesisch, Schwedisch und Dänisch (**quellenbasiert/berechnet**). Diese neun gespeicherten Varianten sind von der Auswahl des konkreten Bootstrap-Menüs zu unterscheiden: `SCES_013.30` bietet laut versionsgebundener Quellanalyse die ersten fünf an. Die Vollständigkeit jeder Übersetzung und deren konkrete Auswahl im Bootmenü sind durch diese statische Analyse noch **unbekannt**. Keine Sprachressource wird bei der Analyse verworfen.

## Sektoransichten und Extraktion

`tools/analyze_disc.py` unterstützt ISO mit 2048-Byte-Sektoren, rohe Mode1/Mode2-BIN-Dateien, BIN/CUE sowie bereits extrahierte Verzeichnisse. Mehrere Audiotracks werden inventarisiert; mehr als ein Datentrack und nicht unterstützte CUE-Layouts werden mit Fehler abgewiesen. Es validiert ISO-Verzeichnisse, Sektorgrenzen und Mode2-Subheaderkopien. EDC/ECC-Reparatur, Joliet, UDF und interleaved ISO-Dateiextents sind nicht implementiert.

Die Datei-Prüfsummen `sha256_logical2048` und `sha1_logical2048` beziehen sich auf die logische ISO-Dateiansicht. Bei Mode2 Form2 reicht diese Ansicht für Audio/Video nicht aus: 276 zusätzliche Nutzbytes pro Sektor würden fehlen. Deshalb schreibt `--extract generated/disc` für diese Dateien zusätzlich vollständige `.sectors2352`-Begleitdateien. 30 ISO-Dateien enthalten Form2-Sektoren (**gemessen**). Audio-/Videoanalyse muss diese Begleitdateien nutzen; eine gekochte ISO kann verlorene XA-Bytes nicht rekonstruieren. Details: [Streamberichte](../reports/streams/).

Extraktion ist ausschließlich unter dem ignorierten `generated/` erlaubt, vorhandene Ausgabedateien werden nicht überschrieben. `original/`, `generated/` und `reference/` sind vollständig ignoriert. Originaldateien bleiben unverändert.

## Ressourcencontainer und Ladeabhängigkeiten

Die eigene Implementierung in `tools/analyze_resources.py` nutzt die öffentlich dokumentierten Dateiformate und führt weder MIPS-Code noch Referenz-Interpreter aus. [FORMATS.md](https://github.com/afsenovilla/Tombi-Decomp/blob/354570dd193441a81a77d1f9b83fe32743942b02/docs/FORMATS.md) ist eine Forschungsreferenz, kein Beweis für identische lokale Daten. Insbesondere ist deren vereinfachte LDAR-Feldbeschreibung widersprüchlich zur konkreten `LoadRecord`-Definition. Verwendet und anhand der Disc verifiziert werden:

- CD-Dateitabelle: 8-Byte-Einträge aus BCD-Minute/Sekunde/Sektor und LE-Dateigröße. Das Werkzeug prüft jeden Eintrag gegen den lokalen ISO-Datei-LBA und die Größe. Bei `MAIN0` dieser Rev0 beginnt die Tabelle bei Dateioffset `0x6E1DC`, nicht beim häufig zitierten Rev1-Offset `0x6E6F0`. Varianten `MAIN4/5` beginnen drei Einträge früher; das Werkzeug sucht vor dem Anker zurück, solange LBA und Größe exakt passen, damit die Dateinummern nicht verschoben werden. Filmgrößen werden in der Tabelle mit 2336 Bytes pro Sektor angegeben.
- LDAR: zunächst ein 32-Bit-Headerwort, danach 20-Byte-Datensätze `<hBBIIhhI`: Dateinummer, Slot, Ressourcenfamilie, Zieladresse, Bytezahl beziehungsweise VRAM-XY, Breite, Höhe, Ladetyp. Dateinummer `-1` beendet eine Ladegruppe. Ladetyp `0xFFFFFFFF` setzt die vorherige Quelldatei fort; die nächste Quelle beginnt sonst wieder bei Offset null. Ressourcenschnitte werden auf vier Bytes ausgerichtet.
- GAM: `GAM\0` und eine LE32-Ausgabegröße, dann LE16-Steuerwörter LSB zuerst. Nullbit: Literal. Einsbit: Abstand und Anzahl als je ein Byte. Überlappende Rückreferenzen sind erlaubt; Abstand null, ungültige Rückreferenzen, abgeschnittene Eingaben und zu große Ausgaben werden abgewiesen. Ein letzter Lauf kann über die deklarierte Ausgabegröße reichen; nur die deklarierte Länge wird als Containerinhalt ausgewiesen.
- `.000` ist kein eigenständiger Codec. Diese Dateien sind unkomprimierte Daten derselben Familien, häufig mit mehreren aneinandergehängten Ressourcenschnitten.

Die Dateitabelle und die Ladegruppen werden für alle neun ausführbaren Sprachvarianten ausgewertet. [load_groups.csv](../reports/resources/load_groups.csv) enthält die Quelldateien und Ressourcenfamilien je Gruppe; [resource_blocks.csv](../reports/resources/resource_blocks.csv) die einzelnen Schnitte und Decoderergebnisse. `AREA15` enthält Ereignisskripte, besitzt jedoch keine eigene `LD?AR15.BIN`; sein fehlendes Ladebudget ist kein Nachweis für ein leeres Spielgebiet.

## Familien und Grenzen der Decoder

| Familie | Erfasste Eigenschaften | Noch offen |
|---|---|---|
| GRPX `0x10` | Uploadbytes, VRAM-XY, Breite in 16-Bit-Worten, Höhe | Tatsächliche 4-/8-/16-bpp-Nutzung ist drawabhängig; Atlasgröße ist keine sichtbare Hintergrundgröße |
| SPR `0x30` | Validierte Frame-/Part-Tabellen, 16-Byte-Parts | Animationsschritte, Objektbindung, zur Laufzeit ersetzte CLUT/Page |
| FOUR `0x40` | Byteumfang und Laderelation | Morph-/Animationssemantik |
| WMD `0x50` | Exakt passende Modelle, Polygone, Vertexecken, eindeutige xyz-Koordinaten je WMD-Block, Texturmodi und CLUT-Referenzanzahl | Nicht passende Varianten bleiben unbekannt; Vertexecken sind keine deduplizierte Vertexliste; sichtbare Polygone pro Bild fehlen |
| WPP `0x60` | Validierte RLE-Pixelframes, volle expandierte Framebytes, größter Frame | Aktive Frame-/VRAM-Residency; Slot `0x63` wird gesondert als bloße Offsettabelle mit GAM-komprimierten TIM-Bildern validiert |
| WHM `0x70` | Ebenen, Spalten, deduplizierte Grenzdatensätze bei passendem Header | Endgültige Kollisionskosten und aktuelle Auswahl der Bank |
| APD/CLM `0x80` | Byteumfang und Abhängigkeiten | Spawns, dynamische Child-Objekte, vollständige Übergangsgraphen |
| WVD-Bodies / WVD-Header / SEQ `0x90`/`0xA0`/`0xB0` | Geladene Bank-/Sequenzressourcen und Schnittgrößen | Stimmenbelegung und gleichzeitiger Sample-Working-Set |
| WSS `0xC0` | Dateimagic und deklarierte Größe | Vollständiger Ereignis- und Übergangsgraph; Opcodevarianten müssen versionsgebunden bleiben |
| WFM `0xD0` | Version sowie Dialog-/Glyphenzähler | Textinhalt, Sprachqualität, dynamische Glyphenpuffer |
| Overlay `0xF0` | Ladequellen, Zieladressen und Byteumfang | Native Sega-Codegröße und transiente Relokations-/Ladepuffer |

Der WMD-Decoder prüft acht Primitive-Batches einschließlich untexturierter F3/F4/G3/G4 mit den aus `modelDrawF3/F4/G3/G4.c` bestätigten Strides 40/48/64/84 Bytes; die Textur-Batches verwenden 32/40/40/52 Bytes. Er akzeptiert keine lediglich teilweise passenden Modelle. Alle Fehler werden in [errors.csv](../reports/resources/errors.csv) ausgewiesen. Für komplexeste Gruppen zählen nur Gruppen, deren sämtliche WMD-Blöcke validiert sind. Fehlende Daten werden nicht als null Polygone interpretiert.

## Größen und tatsächlicher Speicherbedarf

[RESOURCE_REPORT.md](../reports/resources/RESOURCE_REPORT.md) und [areas.csv](../reports/resources/areas.csv) erfassen alle 20 Verzeichnisse. `stored_bytes` ist die Dateigröße. `expanded_container_bytes` ersetzt GAM-Dateien durch ihre vollständig dekodierten Container und lässt andere Dateien in ihrer gespeicherten Form; dies ist keine vollständige Dekompression aller darin enthaltenen WPP-Pixelframes. Letztere werden als eigene Frame-Statistik ausgewiesen. Keine dieser Summen ist ein Laufzeit-RAM-Budget.

Ladegruppen null enthalten Basisdaten; weitere Gruppen sind abschnittsbezogen. Die Summe Basis plus Abschnitt liefert zunächst einen Ressourcenbestand, keine belegte Speichermenge: Ziele können überlappen, VRAM wird überschrieben, systemweite Ressourcen kommen hinzu, und leere Listen können Daten des vorherigen Nachbarraums behalten. Dauerhafte Objektpools, Heap-Highwater, Stackgrößen und transiente gleichzeitige Dekompressions-/Transferbelegung sind **unbekannt**. Ihre Ermittlung braucht versionsgebundene Lader- und Allocatortraces. Der statische Bericht veröffentlicht deshalb keine erfundenen Worst-Case-Laufzeitwerte.

Statische Ladenachbarschaft ist kein Gebietsübergang: Die vollständigen Übergänge müssen aus Kamera-/Objekt-/Eventtabellen und ausgeführten Übergängen bestätigt werden. Felder `neighbors`, `runtime_permanent_bytes`, `runtime_temporary_bytes` und `runtime_peak_bytes` bleiben bis dahin leer/null.

## Lokale Ergebnisse der vollständigen statischen Erfassung

**Gemessen beziehungsweise aus validierten Datensätzen berechnet:** Alle 816 GAM-Container dekodieren erfolgreich. Über neun Varianten werden 17.199 Ressourcenrecords in 2.232 Ladegruppen ausgewertet; Decoderfehler: null. Für Sprachindex 0 validieren 227 WMD-Blöcke, 334 SPR-Blöcke, 123 WHM-Blöcke und 63 WPP-Familienblöcke einschließlich eingebetteter TIM-Bänke. Alle 180 Loaderdateien besitzen validierte abschließende Gruppenzeiger. Erfolgreiche Strukturprüfung beweist noch keine vollständige semantische Rekonstruktion aller Familien.

Der größte gespeicherte Gebiets-Dateibestand ist `AREA19` mit 8.895.405 Bytes. Die geometrisch größte einzelne Ladegruppe ist dagegen `AREA06`, Gruppe 1: 6.910 Polygone, 25.046 Vertexecken und 5.819 über WMD-Blöcke summierte eindeutige xyz-Koordinaten bei 327.132 WMD-Bytes. Danach folgen `AREA09` Gruppe 1 mit 5.521 und `AREA03` Gruppe 5 mit 5.329 Polygonen. Das sind gespeicherte Modelle, keine gemessenen sichtbaren Polygone pro Bild.

Die größte expandierte Quelldateisumme einer einzelnen Gruppe liegt in `AREA05`, Gruppe 1, bei 1.218.500 Bytes; darin sind 475.136 Bytes VRAM-Uploads enthalten. Der größte Basis-plus-Abschnitt-Bestand nicht-GRPX-Ressourcenschnitte liegt in `AREA00`, Gruppe 3, bei 1.065.088 Bytes. Diese Bestände schließen weder alle Systeme noch die tatsächlichen Lebensdauern ein. Ihre Portierung erfordert Auswahl, Konvertierung, Streaming oder Speicherumorganisation; ein direkter Fit in 256 KiB 32X-SDRAM ist daraus nicht ableitbar.

## Reproduktion

```sh
python3 tools/analyze_disc.py original/TOMBI.CUE --out reports/disc --extract generated/disc
python3 tools/analyze_resources.py generated/disc --manifest reports/disc/files.json --out reports/resources
python3 -m unittest discover -s tests -p test_resources.py -v
```

Für eine zweite Extraktion einen neuen Zielordner verwenden oder den vorhandenen lokalen Ordner bewusst außerhalb des Werkzeugs entfernen. Eine erneute Ressourcenanalyse liest nur vorhandene lokale Daten und überschreibt die Metadatenberichte deterministisch.

## Kamera-/Ausgangstabellen: ergänzende Teilabdeckung

`python3 tools/analyze_transitions.py generated/disc` erfasst zusätzlich **322 Datensätze** über die gebiets-/abschnittsbezogenen Kamera-/Ausgangstabellen der lokalen Rev. 0. [Nachbarkandidaten in Markdown](../reports/transitions/TRANSITION_REPORT.md), [CSV](../reports/transitions/neighbors.csv), [Einzelrecords](../reports/transitions/entries.csv) und [Grenzen](../reports/transitions/summary.json) sind separat verfügbar. Der Parser bindet sich an den exakten MAIN0-SHA-1 und überprüft die Instruktionswörter, mit denen der lokale Handler die Tabelle bei `0x80079534` adressiert; die in älteren Werkzeugen genannte Rev.-1-Adresse `0x80079A48` wird nicht verwendet.

Die Datensatzfelder sind gemessen, die Tabellenenden werden aus dem nächsten unterschiedlichen Abschnittsstart beziehungsweise dem Beginn der übergeordneten Zeigertabelle berechnet. AREA07 und AREA12 verwenden ihre tatsächlich geladenen X001-/X004-Images. Die Tabellen sind kein vollständiger Weltgraph: Spezialtüren, Skriptreisen, Bedingungen und Erreichbarkeit bleiben unbestätigt. AREA13/1 hat keine derart begrenzte Tabelle, AREA15 keinen eigenständigen Gebietsloader. Ein gelesener Kandidat AREA18/0→AREA01/5 liegt außerhalb der statisch erfassten Zielabschnitte; er wird ausdrücklich als ungeklärt erhalten und nicht als funktionierender Weg ausgegeben. Deshalb bleiben die allgemeinen `neighbors`-Felder im Ressourcenbericht unbekannt; der separate Bericht nennt nur Kandidaten.

Die Audio-Loadsets im MAIN0 sind separat von den LD-Dateigruppen ausgewertet: [area_dependencies.csv](../reports/audio/area_dependencies.csv) ordnet 130 statische Selektorzeilen 52 verifizierten Sound-Loadsets zu. Diese Tabelle ergänzt die lokalen Audio-Deskriptorschnitte im Ressourcenbericht; sie beweist keine gleichzeitige Aktivität aller Kandidaten. Details und verbleibende Selektorgrenzen stehen in [AUDIO_ANALYSIS.md](AUDIO_ANALYSIS.md). Die Familiennamen 0x90/0xA0 folgen den Zuweisungen an `WVD_BODIES`/`WVD_HEADERS` in `queueLoadList.c`, nicht einer aus Dateiendungen vermuteten Semantik.
