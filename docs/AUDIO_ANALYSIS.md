# Audio und Spielstände

## Lokal gemessene Soundbanken und Sequenzen

Der unabhängige Standardbibliothek-Parser `python3 tools/analyze_audio.py` prüft alle `SOUND/*.WVD` und `*.SEQ` der extrahierten lokalen Rev-0-Disc. Er liest ausschließlich Metadaten; es werden keine WAV-Dateien oder Audioassets erzeugt. [Gesamtergebnis](../reports/audio/summary.json), [Dateien](../reports/audio/files.csv), [Banken](../reports/audio/banks.csv), [Samples](../reports/audio/samples.csv), [Sequenzheader](../reports/audio/sequences.csv).

| Merkmal | Ergebnis | Evidenz / Grenze |
|---|---:|---|
| WVD-Dateien / VAB-Banken | 52 / 83 | Gemessen: beide Offsettabellen und `pBAV`-Header mit Bereichsprüfung |
| SEQ-Dateien | 36 | Gemessen: `pQES`, Version 1, alle Header 480 PPQN |
| Samplevorkommen / verschiedene Sample-Hashes | 835 / 353 | Gemessen; wiederholte Samples über mehrere Banken mitgezählt, Hashgleichheit ist kein Nachweis identischer Instrumentparameter |
| WVD + SEQ insgesamt | 7.431.895 B | Gemessene Dateigröße; kein gemeinsamer Laufzeitbedarf |
| ADPCM-Zuweisungen über alle Banken | 6.858.768 B | Berechnet aus gemessenen VAB-Größentabellen; wiederholte Vorkommen enthalten |
| Größte einzelne Bank | `SND_INI.WVD`, Bank 0: 205.632 B | Gemessen: 38 Samples, 3 Programme, 40 Töne; das gesamte WVD weist 291.392 B ADPCM auf |
| PCM-Kapazität dieser Bank, 16 Bit / 8 Bit mono | 719.712 / 359.856 B | Berechnet: je 16-B-ADPCM-Block 28 Samples, vor Entfernen von End-/Paddingblöcken und vor Resampling |
| Anfängliche SEQ-Tempi | 190.476–722.891 µs/Viertelnote | Gemessene Headerwerte; berechnet etwa 83–315 BPM; keine Aussage über spätere Tempowechsel oder Stückdauer |
| Parserfehler | 0 | Alle 88 Dateien bestanden die implementierten Strukturprüfungen; SEQ-Ereignisströme und ADPCM-Wellenformen wurden nicht dekodiert |

Die WVD-Dateien enthalten je eine Offsettabelle für ADPCM-Bodies und eine für VAB-Header. Der VAB-Header enthält Programm-/Tonanzahl und 256 Größenwörter; Samplegrößen werden in 8-B-Einheiten gespeichert. Validiert wurden Dateigrenzen, Tabellengrößen/-reihenfolge, Bankanzahl, `pBAV`-Kennung, deklarierte Bankgröße, Programm-/Samplegrenzen und 16-B-ADPCM-Ausrichtung. Für alle 83 Banken stimmen die summierten Samplezuweisungen mit dem jeweiligen Body überein. Das begründet die Größenmessungen, bestätigt jedoch keine gehörte Klangtreue.

Die vollständige Allokationskapazität einer Bank kann den 64-KiB-PCM-RAM deutlich überschreiten. Ob Samples gekürzt, umgestimmt, resampelt, aufgeteilt oder vorab gemischt werden können, erfordert Instrument-/Laufzeitanalyse. Aus dem Header lässt sich keine ursprüngliche Samplefrequenz ableiten: SPU-Pitch, Noten und Instrumentparameter entscheiden über die Wiedergabe. Die angegebenen PCM-Größen sind deshalb **Kapazitätsrechnungen**, keine gemessenen Ausgabedateigrößen, Laufzeiten oder gleichzeitigen Ressourcenmengen. Aktive Bankkombinationen gehören zum separaten Loadgruppenbericht. Dreizehn synthetische Tests prüfen gültige und beschädigte Container, vertauschte Tabellen, Zuweisungsgrenzen, Endian und Fehlermeldungen (`python3 -m unittest discover -s tests -p test_audio.py`).


## Statische Audioabhängigkeiten der Gebiete

[Rev-0-Abhängigkeiten als JSON](../reports/audio/area_dependencies.json), [CSV](../reports/audio/area_dependencies.csv) und [52 Sound-Loadsets](../reports/audio/sound_sets.csv) ergänzen die allgemeinen Ressourcenberichte. Der Parser akzeptiert für diese Zuordnung ausschließlich `MAIN0.EXE` SHA-1 `118459cef9b3747f57b13a498c475ffb8ab512ec`. Vier geprüfte MIPS-Operanden binden die Tabellen an genau diese Revision: Gebietsauswahl-Zeigertabelle `0x80077738`, Sound-Loadset-Zeigertabelle `0x8007CCA0`; die CD-Dateitabelle wird gegen die gemessene Disc-Dateiliste aufgelöst. Alle Soundset-Dateigrößen werden gegen die lokalen Dateien geprüft.

**Gemessen:** 52 Loadsets und 130 statisch auswertbare Selektorzeilen in 19 Gebieten; etwa AREA00 Selektor 0–2 → `SND0000.WVD`/`S_AR000.SEQ`, Selektor 3 → `SND0003.WVD`/`S_AR003.SEQ`. Das sind Lade-Kandidaten nach Tabellen und Code, kein beobachteter Spielverlauf. Der Code ersetzt die Grundsets 9/11 abhängig von gespeicherten Gebietsflags durch 10/12. AREA01/07, AREA10 und AREA12 laden zusätzliche Effektsets, die belegte VAB-Slots ersetzen können. Diese Kandidaten dürfen nicht als gleichzeitig nötige Summe behandelt werden.

**Unbekannt:** AREA15 besitzt keinen unabhängigen Gebietslader. Ein hinterer Loadgruppenindex von AREA11 und drei von AREA17 überschreiten die unabhängig begrenzten Sound-Auswahltabellen; sie werden ausdrücklich nicht durch Lesen in die Nachbartabelle zugeordnet. Ihre Bedeutung als tatsächliche spielbare Abschnitte ist ebenfalls nicht erwiesen. BGM-Fortsetzung, Skript-/Jingle-Aufrufe und Zwischensequenzen können die aktuelle Audioauswahl zusätzlich ändern. Das vollständige Laufzeit-Audio-Working-Set bleibt offen.

Quellpfad: `loadAreaSectionResources` → `loadSoundSet` → `SOUND_SET_LOAD_LISTS` → `queueLoadList`/`cdLoadTask` für WVD und SEQ. `startAreaBgm` → `openAreaBgm` (Alias `FUN_8001ec80`) verbindet `SEQ_DATA` mit `VAB_IDS` und setzt Lautstärke/Fade/Reverb. **Namenskorrektur:** Die historische Funktion `loadAreaSoundBank` lädt tatsächlich WSS-Ereignisskripte über `loadWssFile(15,N)`; sie wurde daher aus den Audio-Einstiegspunkten entfernt. `queueLoadList.c` ordnet `0x90` den `WVD_BODIES` und `0xA0` den `WVD_HEADERS` zu; das ist eine Quellenbeobachtung, kein Nachweis zusätzlicher `0xA0`-Datensätze auf dieser Disc.

## Originalsystem und Quellenbeobachtung

Die Quellcodebasis `Tombi-Decomp`, Commit `354570dd193441a81a77d1f9b83fe32743942b02`, enthält `SoundInit`, `loadSoundSet`, `loadAreaSectionResources`, `openAreaBgm`, `cdLoadTask` und `SfxPlay2`. Der native Port bildet eine **512-KiB-SPU mit 24 Stimmen** nach. `SOUND/*.WVD` enthält Soundbänke mit VAB-Headern (`pBAV`) und PS1-SPU-ADPCM; `*.SEQ` enthält Sony-Sequenzen (`pQES`). Filmdateien enthalten XA-Audio neben MDEC-Video. Das ist ein belegtes Formatmodell; konkrete Dateianzahlen und Größen der bereitgestellten Revision sind oben und in den verlinkten Berichten gemessen.

[`port2/shims/sound.c`](https://github.com/afsenovilla/Tombi-Decomp/blob/354570dd193441a81a77d1f9b83fe32743942b02/port2/shims/sound.c#L1) unterscheidet Software-SPU, libsnd-Sequencer, XA und Reverb. Sein Sequencer läuft mit 60 Hz auch bei PAL. Ein Umstellen aller Timer auf 50 oder 25 Hz würde Musiktempo/Timing verändern. Der vollständige Softwaremixer ist wegen RAM- und Rechenbedarf kein ungeprüft übernehmbarer SH2-Treiber.

**Lokal gemessen:** [XA-Kanalbericht](../reports/streams/channels.csv) erfasst 30 STR-Dateien und 13.443 Form-2-Sektoren. Die Audiosubheader weisen `coding=0x01` aus: 37.800 Hz, 4-Bit-XA-ADPCM, Stereo. Gemessen wurden Sektor-/Headerfelder; ADPCM wurde nicht dekodiert, Filmframes nicht vollständig rekonstruiert. Laufzeiten und tatsächlicher Sprachinhalt sind deshalb noch unbekannt; 30 Dateien bedeuten keine 30 unabhängigen Sprachaufnahmen. [Messgrenzen](../reports/streams/summary.json).

Die bereitgestellte Disc ist nach lokaler Identifikation PAL **Rev 0**. Die genannten Quellfunktionsnamen sind Referenzpunkte; Standard-PAL-Adressen im Upstream beziehen sich teilweise auf Rev 1. Revisionen nicht durch identische Dateinamen oder Save-Kennungen gleichsetzen.

## Zielvarianten

| Verfahren | Wiedergabetreue (geschätzt) | Laufzeit-/Speicherlast | Einschränkung |
|---|---|---|---|
| CDDA, auf PC aus SEQ/SPU gerendert | hohe Klangtreue bei korrekten Instrumenten, ADSR, Effekten und Schleifen | nahezu keine SH2-Mischlast; CD-Laufwerk belegt | Loop-/Seek-Lücken; Hintergrunddaten können nicht unabhängig gleichzeitig gelesen werden |
| Mega-CD PCM | Originalsamples nach Konvertierung wiedererkennbar | Sub steuert bis zu 8 Stimmen; 64 KiB Wave RAM | 8-Bit-Sampleformat, kleinere Bänke und Voice-Priorisierung; SPU-ADPCM nicht direkt spielbar |
| FM/PSG-Konvertierung | deutliche Instrument-/Klangänderung | kleiner Z80/Main-Treiber, kompakte Sequenzen | eigenständige musikalische Umsetzung; keine originalgetreue automatische SPU-Abbildung |
| 32X PWM | flexible Sampleausgabe/Mischung | Samplezufuhr und evtl. Mischen kosten CPU/DMA/RAM | konkurriert mit SH2-Rendering; nur nach belegtem Mehrwert |

PCM-Eigenschaften: [Mega-CD Hardware Manual, PCM Sound Source, Features](https://segaretro.org/images/5/51/Mega-CD_Hardware_Manual.pdf#page=76). Der RF5C164 verwendet Sign-Magnitude-Samples und `0xFF` als Loopmarker; der Konverter muss das berücksichtigen und darf gewöhnliches 8-Bit-WAV nicht roh übernehmen. [RF5C164 Format-/Registerbeschreibung](https://md.railgun.works/index.php?title=RF5C68A).

**Vorläufige Empfehlung:** CDDA für weitgehend unveränderliche Gebietsmusik, PCM für Effekte und erforderliche Sprache. Music-/Disc-Wechsel an erlaubte Ladepausen binden. Falls innerhalb eines Gebiets häufig Daten nachgeladen werden müssen oder Musik interaktiv in kurzen Abständen wechselt, PCM-Musikstreaming bzw. ein kleiner Sequencer als Gegenprobe. Die aktuelle Ressourcenresidenz entscheidet, ob CDDA praktikabel ist; sie ist noch nicht durch Hardwaretraces belegt.

## Konvertierung und Lebenszeiten

PC-Pipeline: WVD/VAB-Sample/Loop/ADSR-Metadaten lesen; SEQ mit korrektem 60-Hz-Sequencertiming rendern; Reverb, Voice-Limit, Pan und program-/notenabhängige Parameter gegen eine Originalaufnahme vergleichen. Der Offline-Renderer `tools/audio.py` im Upstream dokumentiert eigene Vereinfachungen; sein WAV-Ergebnis ist deshalb kein automatisch originalgetreuer Master. Effekte einzeln nach Pegel, Rate und Format konvertieren und pro gleichzeitig nötiger Bank planen. Sprachspuren aus XA dürfen nicht aus Sprachdateinamen als vollständig/identisch angenommen werden.

**Berechnet:** Mono 22.050 Hz × 1 B = 22.050 B/s. Ein 12-KiB-Sprachpuffer umfasst nur **0,557 s** gesamte Samplezeit; bei zwei 6-KiB-Hälften bleiben **0,279 s** bis zur nächsten Nachfüllung. PCM-RAM-Puffer sind deshalb keine Absicherung gegen beliebige Disc-Seeks. CDDA plus nachzuladende Sprache ist ein Laufwerkskonflikt; Sprache muss vorher resident sein, Musik unterbrochen werden oder beide Audiodaten müssen gemeinsam als Datenstrom organisiert werden.

CDDA benötigt 44.100 × 2 Kanäle × 2 B = **176.400 B/s**, etwa 10,584 MB/min Audio auf Disc. Anzahl, Länge und Wiederholungsstrategie aller Tracks sowie die Gesamt-Disc-Kapazität müssen vor Festlegung gerechnet werden. Nicht jede Gebietsvariante benötigt einen eigenen Track. Präzise Loops und Musikfortsetzung nach Datenlesen sind messpflichtig. Gemeldete Ladeunterbrechungen sollen auch Audioüberblendung und Wiedereinsetzen spezifizieren.

8 statt 24 Hardwarestimmen bedeutet Stimmenpriorität, Vorabmischung bestimmter Effekte oder hörbare Einschränkungen. 24→8 ist keine verlustfreie Anpassung. Auf Sub-68000 darf PCM-Nachfüllen durch Dekompression/AI nicht blockiert werden; SH2-PWM bleibt eine optionale, separat zu messende Ausweichroute.

## Spielstand → Mega-CD Backup RAM

Quellenbeobachtung: [`memCardFileListStep.c`](https://github.com/afsenovilla/Tombi-Decomp/blob/354570dd193441a81a77d1f9b83fe32743942b02/src/d0spsub2/memCardFileListStep.c#L240) schreibt **0xC00 = 3.072 B**. Das enthält einen 0x200-B-PS1-Titel-/Iconbereich sowie 0xA00-B-Prüfsummenbereich; der eigentliche kopierte `GAME`-Zustand umfasst **0x988 = 2.440 B**. Die Reservierung eines PS1-Kartenblocks von 8 KiB ist nicht die Länge der Nutzdaten. [Upstream SAVE_FORMAT](https://github.com/afsenovilla/Tombi-Decomp/blob/354570dd193441a81a77d1f9b83fe32743942b02/docs/SAVE_FORMAT.md).

Das Mega-CD besitzt physisch 8 KiB Backup RAM; nutzbarer Platz hängt vom BIOS-Dateisystem und vorhandenen Saves ab. Lesen/Schreiben über BIOS-Backupfunktionen mit Status-/Freiplatzprüfung; niemals ungefragt formatieren oder andere Dateien überschreiben. [Mega-CD BIOS Manual, Backup RAM Access, BRMSTAT/BRMREAD/BRMWRITE](https://segaretro.org/images/archive/4/44/20190509114241%21MCDBios.pdf#page=40).

**Geschätztes Dateiformat:** 32-B-Header (Magic, Version, Revision, Sprache, Sequenz, Payloadlänge, CRC32 und reservierte Felder) + 2.440 B kanonischer Originalzustand = **2.472 B** vor BIOS-Dateiallokation. Alle Original-Event-/Quest-/Inventarflags erhalten; PS1-Icon entfällt oder wird separat umgesetzt. Nicht native Sega-C-Strukturen serialisieren: Feldbreiten/Endian explizit, Saveimport auf originaler PAL-Zeitbasis. Die bestehende XOR-Prüfung beim Import prüfen; neue Datei zusätzlich mit stärkerer Integritätsprüfung schützen.

Ein Slot erscheint kapazitiv möglich; mehrere Slots, vollständiger Original-Slotumfang und zwei atomare Kopien sind ohne Kenntnis der freien BIOS-Nutzblöcke **unbekannt**. Zwei 2.472-B-Kopien wären 4.944 B vor Dateisystem-Overhead. Bei Platzmangel keine stillschweigende Beschädigung: Speichern ablehnen oder Zahl der Slots ausdrücklich festlegen. Stromausfallverhalten, volle/defekte Batterie, Versionsmigration und Import/Export müssen mit echten BIOS-Dateien getestet werden. Kein solcher Ziel-Speichertest wurde bereits ausgeführt.
