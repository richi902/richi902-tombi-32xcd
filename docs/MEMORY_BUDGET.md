# Speicherbudgets

**Phase-1A-Ergänzung:** tatsächliche native Linkerbelegung und feste Reservierungen stehen in [PHASE_1A_MEMORY](PHASE_1A_MEMORY.md) und [phase1a/memory_budget.json](../reports/phase1a/memory_budget.json). Die folgenden Phase-0-Modelle bleiben historische Architekturentwürfe und sind keine Belegung des jetzt gebauten Diagnose-ROMs.

## Aktualisierung durch Phase 0B

Stand: 10.12.2026. Die untenstehenden Phase-0-Allokationen bleiben als Vergleichsrahmen erhalten. Neu sind **tatsächlich serialisierte und verlustfrei rückgewandelte Geometriegrößen** und **simulierte gleichzeitige Sichtzellen-Arbeitssets**. Das ist weiterhin kein gemessener Ziel-RAM-Peak. [Phase-0B-Bericht](../reports/PHASE_0B_REPORT.md), [Geometrie-Metadaten](../reports/geometry/summary.json), [vollständige Poolvarianten](../reports/streaming/pool_scenarios.json).

227 WMD-Laderecords wurden in drei Layouts umgewandelt; jede Rückwandlung stimmt mit jedem Quellbyte überein. Über diese Records ergeben sich **berechnet** 8.424.760 B Original-WMD gegenüber 6.539.896 B `indexed`, 7.742.248 B `corner_indexed` beziehungsweise 6.173.439 B `packed`. Das sind Ladelistensummen einschließlich mehrfach referenzierter Modelle, keine gleichzeitige Belegung. Das auf vollständige Eckattribute deduplizierende Layout kann bei einzelnen Banken größer als die Quelle sein.

**Berechnet/simuliert:** AREA06/1 benötigt im gepackten Gesamtmodell 285.194 B statt 327.132 B; es bleibt größer als die gesamten 256 KiB SDRAM. Bei der Standardhülle 512/1024 Quellkoordinateneinheiten benötigen aktive und benachbarte Geometrie einschließlich aller gespeicherten dynamischen Basisbanken, Header/PVS und Cacheverwaltung maximal **342.446 B**. Selbst die engere 256/512-Hülle benötigt dort 220.501 B vor zusätzlicher Cacheverwaltung. Damit ist der zuvor nötige Faktor 7,99 für einen 40-KiB-Slot **nicht erreicht**. Keine Verdeckungsannahme oder Verluständerung an Kollision/Events wurde verwendet.

| Geometrieslot | Gruppen mit sämtlichen synthetischen Zellen im Slot | zusätzlich 16-KiB-Transform-/Sortierworkspace passend | Hybrid-SDRAM-Überlauf bei unveränderten übrigen Stressreservationen | CD-only-SDRAM-Überlauf |
|---:|---:|---:|---:|---:|
| 32 KiB | 87 / 134 | 84 / 134 | 0 | 16 KiB |
| 40 KiB | 90 / 134 | 84 / 134 | 0 | 24 KiB |
| 48 KiB | 90 / 134 | 84 / 134 | 8 KiB | 32 KiB |
| 64 KiB | 96 / 134 | 84 / 134 | 24 KiB | 48 KiB |

Alle Reserven zählen weiter mit. CD-only überschreitet unter denselben geschätzten Codeannahmen zusätzlich Program RAM um 48 KiB. 48/64 KiB Geometrie sind deshalb keine stillschweigend freigegebenen Hybridbudgets: Andere Kategorien einschließlich Reserve müssten ausdrücklich neu bemessen werden. Diese Szenarien widerlegen keinen denkbaren alternativen Code-/Streamingentwurf.

Der zusätzliche Workspace ist ein **geschätzter konkreter Entwurf** aus 12 B je transformiertem Kandidatenvertex und 8 B je Sortierpolygon. Für AREA06/1 erreicht er simuliert 115.428 B gegenüber reservierten 16.384 B. Er muss durch echte Auswahl, kleinere Verarbeitungspakete oder ein anderes Listenformat begrenzt werden. Gespeicherte dynamische Banken werden einmal gehalten; tatsächliche Modellinstanzen und Transformationszustände können mehr benötigen. Weder diese Bankensumme noch der geometrische Slot-Fit beweisen einen vollständigen Laufzeit-Maximalwert.

Im Program RAM werden die bestehenden 96 KiB kalten Daten in ein **64-KiB-Geometriefenster und 32 KiB sonstige kalte Daten** unterteilt. Daten bleiben in getrennten physischen Adressräumen. Word RAM hält zwei 128-KiB-Banken mit getrenntem Eigentum. Transportfragmente bis 32 KiB auf der CD-Seite werden in höchstens 8-KiB-Teilkopien durch den reservierten 12-KiB-SDRAM-Transferbereich geführt. Auch die Dekompressionspuffer bleiben gesondert allokiert. Originalcontainer, die größer expandieren, müssen für den Zielport vorab unabhängig neu gepackt werden.

**Berechnet:** Die GRPX-Rechteckunion von Basis + AREA09/2 berührt 647.168 B PS1-VRAM statt 688.128 B kumulierter Uploads. Sie ersetzt nicht die noch unbekannte tatsächlich abgetastete und gleichzeitig benötigte Zieltextur-/Palettenmenge. SYSTEM- sowie dynamische Sprite/WPP-Writes sind nicht vollständig enthalten; 56 KiB Zieltexturen sind dadurch nicht nachgewiesen.

320×224×8 bpp einschließlich Zeilentabelle benötigt 72.192 B je Framebufferbank; 256×224 benötigt 57.856 B. **14.336 B weniger je Bank und 20 % weniger Pixel** sind berechnet. Die Einsparung erzeugt keine SDRAM-Reserve; ein Geschwindigkeitsgewinn ist unbekannt. Ausgangsprofil bleibt 320×224, PAL-Ausgabe 50 Hz, Renderziel 25 FPS, vorläufige Untergrenze 20 FPS. Die Simulation soll die originale Schritt-/VBlank-Semantik erhalten: nominell ein Schritt pro 50-Hz-Hauptschleife, bei langsamen Originalframes kein nachgewiesener fester Catch-up. Kein CPU-Eigentümer ist damit entschieden.

**Entscheidung:** Die großen priorisierten Geometriezellen passen weiterhin nicht in 32–64 KiB. Hybrid bleibt ein Kandidat für begrenzte Hardwaretests, ohne Freigabe zur Vollportierung. Zuerst reale Kamera-/Eventhüllen, dynamische Instanzen, Texturkonvertierung, tatsächlich gelinkten Code, Stacks und fragmentierte Transferkosten nachweisen. [Streamingmodell und Audio-/Disc-Konflikte](RESOURCE_STREAMING.md).

## Aussagegrenze

**Alle Ressourcenallokationen sind geschätzt.** Kapazitäts- und Pixelsummen sind **berechnet**. „Referenzziel“ ist ein handhabbarer Entwurf für ein typisches Gebiet; „Stressziel“ ist ein bewusst größerer Entwurf. Es handelt sich weder um einen gemessenen Mittelwert noch um den nachgewiesenen Bedarf des größten Originalgebiets. Das reale Worst-Case-Arbeitsset bleibt offen, bis gleichzeitige Lade-/Freigabezeiten und die Zielkonvertierung aller Gebiete vorliegen.

Die Zahlen definieren einen nachprüfbaren Kapazitätsrahmen, keine Aussage „das Spiel passt“. Eine kleine komprimierte Datei kann beim Entpacken diesen Rahmen überschreiten. Summe der Discdaten, Summe entpackter Ressourcen und gleichzeitig lebende Runtime-Daten sind drei unterschiedliche Messgrößen.

## Getrennte Pools

Alle Angaben KiB = 1.024 B; Reserven sind bereits in der Summe enthalten. H = Modul+CD, C = reine 32XCD. Es gibt keine verrechenbare Gesamtreserve zwischen den Pools.

| Pool | Kapazität | H Referenz: Nutzdaten + Reserve | H Stress: Nutzdaten + Reserve | C Stress: Anforderung | C Stress: Überlauf |
|---|---:|---:|---:|---:|---:|
| `sdram` | 256 | 208 + 48 | 236 + 20 | 280 | 24 |
| `cd_program_ram` | 512 | 416 + 96 | 488 + 24 | 560 | 48 |
| `md_work_ram` | 64 | 46 + 18 | 54 + 10 | 64 | 0 |
| `md_vram` | 64 | 56 + 8 | 60 + 4 | 64 | 0 |
| `cd_word_ram` | 256 | 136 + 120 | 232 + 24 | 256 | 0 |
| `cd_pcm_ram` | 64 | 56 + 8 | 60 + 4 | 64 | 0 |
| `z80_ram` | 8 | 6 + 2 | 6 + 2 | 8 | 0 |
| `cartridge_rom` | 4096 | 3136 + 960 | 3136 + 960 | 0 | 0 |
| `framebuffer_bank0` | 128 | 70.5 + 57.5 | 70.5 + 57.5 | 128 | 0 |
| `framebuffer_bank1` | 128 | 70.5 + 57.5 | 70.5 + 57.5 | 128 | 0 |

Das C-Stressziel hat zusätzlich geschätzte Code-Residenz: SDRAM-Hotcode 80 statt 56 KiB; CD Program RAM +16 KiB Code und +32 KiB SH2-Overlayablage. Daraus folgen rechnerisch 24/48 KiB Überlauf. Diese Annahmen zeigen die Empfindlichkeit gegenüber Codegröße, **keinen bewiesenen grundsätzlichen Ausschluss von C**. Ein gemessener kleinerer Build, anderes Overlaying oder andere Logikaufteilung kann die Differenz verändern. C-Referenzziel passt mit 32 KiB SDRAM- und 48 KiB Program-RAM-Reserve.

## 32X SDRAM: beide SH2 zusammen

| Verwendung | Referenzziel KiB | Stressziel KiB |
|---|---:|---:|
| `hot_code` | 48 | 56 |
| `stacks` | 8 | 8 |
| `heap` | 8 | 8 |
| `simulation_snapshot` | 8 | 8 |
| `geometry` | 32 | 40 |
| `textures` | 48 | 56 |
| `animation` | 24 | 24 |
| `render_lists` | 16 | 16 |
| `transfer` | 8 | 12 |
| `decompression` | 8 | 8 |
| `reserve` | 48 | 20 |
| **Summe einschließlich Reserve** | **256** | **256** |

`simulation_snapshot` ist eine bewusste Kopie des Logikzustands für das Rendern, nicht der gesamte Sub-CPU-Spielzustand. `hot_code` enthält beide SH2-Programme; `stacks` beide Stacks. Kein zusätzlicher Z-Puffer und kein vollständiges PS1-VRAM-Abbild ist eingeplant. Geometrie/Texturen müssen als Sichtzellen/Chunks eintreffen. Der PC-Konverter muss Grenzen pro Chunk und pro gleichzeitig sichtbarer Ressourcengruppe erzwingen. Reserve darf nicht stillschweigend zu permanentem Heap werden.

## Mega-CD Program RAM: Logik-/I/O-Kandidat

| Verwendung | Referenzziel KiB | Stressziel KiB |
|---|---:|---:|
| `sub_code` | 48 | 64 |
| `stacks` | 8 | 8 |
| `heap` | 8 | 8 |
| `game_state` | 24 | 32 |
| `collision` | 48 | 64 |
| `events` | 16 | 24 |
| `ai` | 16 | 24 |
| `cold_area_data` | 96 | 96 |
| `cd_read_queue` | 32 | 32 |
| `decompression` | 64 | 64 |
| `audio_staging` | 32 | 48 |
| `bios_and_vectors_reservation` | 16 | 16 |
| `save_staging` | 8 | 8 |
| `reserve` | 96 | 24 |
| **Summe einschließlich Reserve** | **512** | **512** |

Dieser Entwurf setzt eine Variante voraus, in der wesentliche Simulation auf dem Sub-68000 lebt. `bios_and_vectors_reservation` ist eine 16-KiB-Planungsreservation, **keine verifizierte vollständige BIOS-Belegung**; tatsächliche reservierte Adressen, Vektoren und Subprogramm-Header müssen der gewählten BIOS/API-Version entsprechen. `cold_area_data` sind CD-seitig gehaltene Daten und keine gratis SH2-Texturquelle. Dekompression 64 KiB meint begrenzte Chunks; ein monolithischer Entpacker mit größerem Ziel würde nicht passen. 8 KiB `save_staging` sind temporär; persistente Backup-Kapazität ist separat.

## MD Work RAM und VRAM

| Verwendung | Referenzziel KiB | Stressziel KiB |
|---|---:|---:|
| `code` | 16 | 20 |
| `stacks` | 4 | 4 |
| `input_and_io` | 4 | 4 |
| `mailboxes` | 2 | 2 |
| `scene_snapshot` | 8 | 12 |
| `vdp_queue` | 4 | 4 |
| `save_staging` | 4 | 4 |
| `heap` | 4 | 4 |
| `reserve` | 18 | 10 |
| **Summe einschließlich Reserve** | **64** | **64** |

| Verwendung | Referenzziel KiB | Stressziel KiB |
|---|---:|---:|
| `background_tiles` | 40 | 44 |
| `maps` | 8 | 8 |
| `sprite_tiles` | 4 | 4 |
| `hud_tiles` | 4 | 4 |
| `reserve` | 8 | 4 |
| **Summe einschließlich Reserve** | **64** | **64** |

VRAM enthält Tiles, Maps und Spritedaten. CPU-Transferqueues liegen im Work RAM. CRAM/VSRAM sind eigene kleine Hardwarebereiche, in diesem Entwurf nicht als Assetablage mitgerechnet. Die gemeinsame Farbpalette und der verfügbare VBlank-DMA-Durchsatz müssen zum Tilebudget passen.

## Word RAM, PCM und ROM

| Verwendung | Referenzziel KiB | Stressziel KiB |
|---|---:|---:|
| `bank0_payload` | 64 | 112 |
| `bank0_control` | 4 | 4 |
| `bank0_reserve` | 60 | 12 |
| `bank1_payload` | 64 | 112 |
| `bank1_control` | 4 | 4 |
| `bank1_reserve` | 60 | 12 |
| **Summe einschließlich Reserve** | **256** | **256** |

| Verwendung | Referenzziel KiB | Stressziel KiB |
|---|---:|---:|
| `resident_effects` | 40 | 48 |
| `speech_stream_buffers` | 16 | 12 |
| `reserve` | 8 | 4 |
| **Summe einschließlich Reserve** | **64** | **64** |

| Verwendung | Referenzziel KiB | Stressziel KiB |
|---|---:|---:|
| `bootstrap_68k_z80` | 64 | 64 |
| `sh2_cold_code` | 512 | 512 |
| `static_tables` | 256 | 256 |
| `common_textures` | 1024 | 1024 |
| `common_animation` | 512 | 512 |
| `menu_fonts_languages` | 640 | 640 |
| `codec_tables` | 64 | 64 |
| `manifest` | 64 | 64 |
| `reserve` | 960 | 960 |
| **Summe einschließlich Reserve** | **4096** | **4096** |

Im 1M/1M-Modus hat jede CPU zu einem Zeitpunkt nur ihre 128-KiB-Bank. Der Stressplan hält pro Bank 112 KiB Payload, 4 KiB Verwaltung und 12 KiB Reserve. Im 2M-Modus wird die ganze Bank übergeben; dieser alternative Betriebsmodus macht keine weitere gleichzeitige Bank verfügbar. Keine verdeckte Aliasierung mit SDRAM- oder Program-RAM-Puffern.

Die ROM-Aufteilung ist ein maximaler Buildplan. Tatsächliche Code-, Font- und Assetgrößen sind unbekannt. Sprachen und Gebietsressourcen dürfen bei Bedarf von Disc geladen werden, alle Sprachvarianten müssen im Gesamtprodukt erhalten bleiben. Das Modul darf inklusive Auffüllung 4.194.304 B nicht überschreiten.

## Framebuffer-Nachweis

**Berechnet pro 128-KiB-Bank:** 256 Line-Table-Wörter = 512 B. 320 × 224 × 1 B + 512 = **72.192 B**, Rest **58.880 B**; das passt im 8-bpp-Modus. Beide Banken werden separat gerechnet. Bei 16 bpp ergeben 320 × 224 × 2 + 512 = **143.872 B**, Überlauf **12.800 B pro Bank**. 320 × 204 × 2 + 512 = 131.072 B ist die vollständige Bank. Ein 320×200-16bpp-Bild hätte 2.560 B Rest; 224 sichtbare Zeilen erfordern dann Wiederholung/Ränder. Es wird keine automatische Bildbreitenskalierung durch die Line Table angenommen. [32X Hardware Manual, Line Table und Direct Color, S. 45–47](https://consolemods.org/wiki/images/e/e9/32X_Hardware_Manual_1994_Sega_text.pdf#page=46).

Der 8-bpp-Rest wird als ungenutzte Reservation ausgewiesen. Er steht nicht beiden SH2 wie normaler SDRAM zur Verfügung; Nutzung als Zusatzablage würde Bus- und Displayregeln sowie Lebenszeiten benötigen und ist nicht vorausgesetzt.

## Messwerte aller Abschnitte und daraus folgende Zielschranken

Die Population umfasst **134 Abschnittsgruppen der 19 unabhängigen Ladegebiete**, Sprachindex 0; `SYSTEM` und Basisgruppe 0 sind für „Abschnitt allein“ ausgeschlossen. `AREA15` ist ein Eventverzeichnis ohne unabhängige Ladegruppe. Alle Abschnitte zählen gleich, unabhängig von Verweildauer/Renderframes. 227 WMD-, 334 SPR-, 123 WHM- und 63 WPP-Blöcke dieses Sprachindex wurden formatseitig validiert; 20 verschachtelte TIM-Bilder erkannt. Decoderfehler: 0. Das ist statische Formatvalidierung, keine Laufzeiterfassung.

**Berechnet aus Messwerten**, Bytes auf ganze Bytes gerundet, Zählmittelwerte auf zwei Stellen:

| Statische Metrik | Mittelwert | Median | Maximum | Extremabschnitt |
|---|---:|---:|---:|---|
| Entpackte Quelldateien eines Abschnitts | 416.115 B | 406.232 B | 1.218.500 B | AREA05 / 1 |
| Nicht-GRPX-Ressourcenslices eines Abschnitts | 176.590 B | 101.040 B | 743.364 B | AREA05 / 1 |
| GRPX-Uploadbytes eines Abschnitts | 239.524 B | 212.992 B | 638.976 B | AREA09 / 2 |
| WMD-Geometriebytes eines Abschnitts | 60.958 B | 13.834 B | 327.132 B | AREA06 / 1 |
| Polygone eines Abschnitts | 1.252,28 | 305 | 6.910 | AREA06 / 1 |
| Polygon-Vertexreferenzen eines Abschnitts | 4.756,22 | 1.116 | 25.046 | AREA06 / 1 |
| WMD-blockweise eindeutige Koordinaten, aufsummiert | 1.255,09 | 244,5 | 6.112 | AREA09 / 1 |
| Basis + Abschnitt: Nicht-GRPX-Slices | 626.819 B | 632.790 B | 1.065.088 B | AREA00 / 1–3 |
| Basis + Abschnitt: GRPX-Uploadbytes | 428.796 B | 491.520 B | 688.128 B | AREA09 / 2 |

Die vollständigen Zahlen und Gleichstände stehen in [resource_pressure.json](../reports/resource_pressure.json) / [CSV](../reports/resource_pressure.csv); Eingangsdigests binden sie an die analysierten Tabellen. Diese Verteilungen beziehen sich auf Originalformate. GRPX-Uploads sind Schreibmengen/Rechtecke; wiederholtes Überschreiben bedeutet nicht entsprechend mehr belegtes VRAM. WMD-blockweise eindeutige Koordinaten sind keine globale Vertex-Deduplizierung. Polygone in Ladegruppen sind keine gleichzeitig sichtbaren Polygone.

### Gemessener Geometriestress → Zielbudget

`AREA06 / Gruppe 1` hat **327.132 B WMD-Geometrie**, **6.910 Polygone**, **25.046 Vertexreferenzen** und **5.819 WMD-blockweise eindeutige Koordinaten**. Schon diese Geometrieslices übersteigen 262.144 B SDRAM um **64.988 B**, ohne Code, Texturen oder Listen. Ein vollständiges unverändertes WMD-Abbild dieses Abschnitts kann deshalb nicht allein im SDRAM liegen. Das bedeutet **keine Unmöglichkeit über getrennte Speicher hinweg**: kalte Geometrie kann auf CD-seitigem RAM/ROM liegen und in kleinere sichtbare Chunks konvertiert werden; deren Zugriffskosten sind separat zu messen.

Der geschätzte H-Stressplan reserviert **40 KiB = 40.960 B** für aktuell verarbeitete Geometrie. Das erfordert gegenüber dem genannten Originalabschnitt rechnerisch einen Faktor **7,99** durch Sichtzellen, Chunking, kompakteres Zielindexformat und/oder zulässige Detailreduktion. **7,99 ist ein nötiges Größenverhältnis, keine bereits erreichte Kompressionsrate.** Das 32-KiB-Referenzziel liegt unter dem Abschnittsmittel 60.958 B; bereits durchschnittliche Abschnitte benötigen im Mittel Faktor **1,86** gegenüber den ursprünglichen WMD-Slices, während der Median von 13.834 B hineinpasst. Basisdaten, dynamische Figurengeometrie und Laufzeitarrays müssen zusätzlich in den vorgesehenen Kategorien bleiben.

Als weiterer Stressfall enthält `AREA05 / Gruppe 1` **1.218.500 B entpackte Quelldateien**, davon **743.364 B Nicht-GRPX-Slices** und **475.136 B GRPX-Uploads**. Dateien, Slices und Uploads dürfen nicht addiert werden: sie sind verschiedene Sichten auf teilweise dieselben Daten. Die größte Uploadmenge hat ein anderer Abschnitt, `AREA09 / 2`; der größte ganze Gebietsbestand liegt wiederum in `AREA19` mit **8.895.405 B gespeichert / 9.253.074 B containerexpandiert**. Ein einziger Test im Startgebiet würde diese unterschiedlichen Extrema verfehlen.

### Was damit noch nicht bewiesen ist

Der Worst-Case-Kapazitätsplan ist nun an beobachtete Extremressourcen gebunden, bleibt für den **Zielport geschätzt**. Für eine belastbare Passform fehlen die konvertierten Sichtzellen und gleichzeitigen Lebenszeiten. Insbesondere dürfen ein Original-MIPS-Overlay, mehrfach referenzierte Slices und ein neuer SH2-/68000-Codeblock nicht als dieselbe Speichergröße behandelt werden. Reserven und geplante Chunkgrößen sind harte Prüfkriterien für die spätere Konvertierung; sie sind noch kein Nachweis, dass alle Kamera-/Eventzustände diese erfüllen.

## Reproduzierbarkeit und weitere Schranken

```sh
python3 tools/summarize_resource_pressure.py
python3 tools/check_memory_budget.py --csv reports/memory_budget.csv
python3 tools/check_memory_budget.py --strict
```

[JSON](../reports/memory_budget.json) ist die Quelle der Zahlen; [CSV](../reports/memory_budget.csv) listet die Summen. Der Validator prüft 40 getrennte Pool-Szenarien, korrekte physische Kapazitäten, nichtnegative Allokationen und Vollständigkeit. `--strict` liefert erwartungsgemäß Exitcode 1 für den noch nicht passenden C-Stressentwurf. Das ist eine Planungsschranke, kein fehlgeschlagener Hardwaretest.

Vor Architekturfreigabe fehlen: Linkermap beider Varianten, Stack-Höchststände beider SH2/68000, Heap-Lebenszeiten, echte Texturkonvertierung einschließlich Paletten, größtes Sichtzellen-Arbeitsset, gleichzeitig aktive Animationen, Nachrichtenpuffer unter Last sowie maximaler Audiowechsel. Ladepausen ermöglichen Freigabe alter Gebiete; für übergreifende Animation/Events sind permanente Referenzen zuerst aufzulösen.

Aktueller Phase-1B-Zielbuild und getrennte Laufzeitgrenzen: [PHASE_1B_MEMORY](PHASE_1B_MEMORY.md).

## Phase 1B.3 – tatsächliche native Integration

Der aktuelle Integrationsbuild hat eigene physische Budgets in
[PHASE_1B3_MEMORY.md](PHASE_1B3_MEMORY.md) und
[reports/phase1b3/memory_budget.json](../reports/phase1b3/memory_budget.json).
CARTRAM/CDRAM: 219.472 B SDRAM einschließlich Stacks; 1 MiB tatsächliches ROM;
bis zu 7 MiB konfigurierbarer Cartridge-RAM, ohne individuelle Banksperre.
Nur `initialized_bytes` ist ein Laufzeitbudget. Die alten Phase-0/1A/1B-Zahlen
oben beschreiben ihre jeweiligen Stände und sind keine Freigabe zusätzlicher
Hardwarekapazität. Reale Hardwarepeaks und Performancewerte stehen noch aus.
