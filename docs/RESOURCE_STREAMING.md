# Ressourcenstreaming – experimentelles Phase-0B-Modell

Stand: 10.12.2026. **Simuliert**, kein Targetcode oder Hardware-Nachweis. Konkrete Ergebnisse und ihre Eingangsprüfsummen stehen im [Streamingbericht](../reports/streaming/STREAMING_REPORT.md) und in [summary.json](../reports/streaming/summary.json). Keine Original- oder konvertierten Spielressourcen werden versioniert.

## Eigentum und getrennte Adressräume

| Pool | Obergrenze | Modell und Lebenszeit | Nachweisart |
|---|---:|---|---|
| Modul-ROM | 4 MiB | Bootstrap, kalter Code, Tabellen, gemeinsame Textur-/Animationskandidaten; dauerhafte Referenzen nur innerhalb des ROM-Images | Kategorien geschätzt; fertige Linkermap unbekannt |
| 32X SDRAM | 256 KiB | Hotcode, Stacks, Simulationskopie, aktive + vorausgeladene Geometrie, Texturen, Animation, Renderlisten, Transfer, Dekompression und Reserve | allokierte Obergrenzen geschätzt, Summen berechnet |
| Mega-CD Program RAM | 512 KiB | gebietsbezogene Daten, Logik-/Codekandidaten, Kollision, Events, Audio-Staging, begrenztes Dekompressionsfenster | geschätzt; keine CPU-Festlegung |
| Mega-CD Word RAM | 256 KiB | zwei 128-KiB-Banken; je 112 KiB Payload, 4 KiB Kontrolle und 12 KiB Reserve | Modell berechnet; Ownership-/Busnachweis offen |
| Framebuffer | je 128 KiB | ausschließlich eigenes Displaybudget einschließlich Zeilentabelle und ungenutztem Rest | berechnet; kein SDRAM-Ersatz |

Das Modell übernimmt sämtliche übrigen physischen Pools aus dem bestehenden [Speicherbudget](MEMORY_BUDGET.md). RAM-Karte und ein zusammengelegter globaler Heap sind nicht vorgesehen. Die Namen einer Allokation legen keine endgültige CPU-Zuordnung fest. Der Program-RAM-Plan teilt die vorhandene 96-KiB-Reservation für kalte Daten in ein 64-KiB-Geometriefenster und 32 KiB andere kalte Daten. Ein größeres Gebiet wird auf Disc gehalten und in begrenzten Fragmenten transportiert.

## Chunk- und Lebenszeitprotokoll

1. Der Offline-Konverter erzeugt separat adressierbare, verlustfrei rekonstruierbare Geometriechunks. Kollision und Ereignisskripte werden nicht durch Rendergeometrie ersetzt. Datenformat: [GEOMETRY_FORMAT.md](GEOMETRY_FORMAT.md).
2. Der aktuelle synthetische Kamerazellenzustand referenziert aktive Chunks, gespeicherte dynamische Modellbanken und die als nächstes vorgeladenen Nachbarchunks. Zellheader und PVS zählen mit.
3. Vor dem Erwerb neuer Ressourcen wird jede alte Referenzmenge mit der neuen verglichen. Chunks ohne aktive, Prefetch- oder permanente Referenz werden freigegeben. Der Simulator prüft identitätsstabile Größen und verhindert die Akkumulation alter Gebiete.
4. Bei Gebietswechsel stoppt der hypothetische Renderverbraucher an einer Barriere. Erst nach Ende aller Verwendungen werden alte Gebietsressourcen freigegeben; danach werden neue Eigentumsrechte übertragen. Eine Ladepause ist erlaubt. Die Barriere selbst ist ein erforderliches Hardwareprotokoll, bislang kein implementierter Renderer.
5. Fragmentweise Datenbewegung nutzt maximal 32 KiB pro Transportstück auf der Program-/Word-RAM-Seite, danach maximal 8 KiB pro Teilkopie durch die separat reservierten 12 KiB SDRAM-Transferpuffer. Die Word-RAM-Bank darf erst nach bestätigter Übergabe vom anderen Teilnehmer verwendet werden. 1M/1M- und 2M-Betrieb dürfen nicht als zusätzliche gleichzeitig verfügbare Banken addiert werden.

Die synthetische Lifecycle-Ausgabe nutzt echte lokale Chunk-IDs. Sie behält referenzierte Prefetch-Chunks beim Weitergehen und entfernt alle Daten der alten Gruppe am Gruppenwechsel. Das beweist korrektes Verhalten dieses Modells; es beweist keine vollständige Referenzverfolgung aller Originalspielobjekte. Mehrfachinstanzen derselben Modellbank, dauerhaft gehaltene Events sowie aus dem Gebiet entnommene Gegenstände müssen in realen Traces erfasst werden.

## Vollständige Budgetprüfung

Die Varianten 32, 40, 48 und 64 KiB prüfen innerhalb des Geometrieslots gleichzeitig aktive und vorausgeladene serialisierte Chunks, dynamische Banken, Header/PVS und zusätzlich `64 + 16 × Zellzahl` Byte Cache-Verzeichnis. Dynamische Banken stehen bereits in den Konverterzahlen und werden nicht doppelt addiert. Der vollständige SDRAM-Plan zählt außerdem ausdrücklich Transfer, Dekompression, Texturen, Animation, Code, Stacks, Heap, Simulationskopie, Renderlisten und Reserve.

Als getrennte Workspace-Gegenprobe werden **geschätzt** 12 Byte pro transformiertem Kandidatenvertex plus 8 Byte pro Polygon-Sortierrecord angesetzt und gegen 16 KiB Renderlistenbudget geprüft. Das ist ein bewusst konkreter Arrayentwurf. Ein mehrstufiger Renderer kann einen anderen Speicherbedarf haben; er benötigt dafür einen eigenen Nachweis. Ein Geometrieslot kann passen, während Workspace, andere physische Pools oder dynamische Instanzen noch nicht passen.

Die konservativen Sichtzellen decken nur ihre dokumentierte synthetische Kamerahülle ab. Eine passend gemeldete Zelle bestätigt keine anderen Kamerawinkel, Script-Kameras oder Spielerzustände. Die priorisierten großen Abschnitte werden getrennt ausgewiesen. `group` bezeichnet stets die Ladegruppe; die nullbasierte Laufzeitsection ist `group - 1`.

## Texturen und Audio

`vram_footprints.csv` berechnet die exakte Union der von Basis + Abschnitt beschriebenen GRPX-Rechtecke in PS1-VRAM-Wörtern. Überschreibungen werden nur einmal gezählt. SYSTEM-Writes, dynamische WPP-/Sprite-Uploads und abgetastete Texel sind darin nicht vollständig erfasst. Die Union ist deshalb ein besser begrenzter statischer Schreibfußabdruck, **keine gemessene tatsächliche Textur-/Paletten-Liveness** und kein automatisch passender 32X-Atlas. 4/8/16-Bit-PS1-Texturen und 8-Bit-Zielpaletten brauchen gesonderte Konvertierung.

I/O-Szenarien verwenden ausdrücklich geschätzte 100 KiB/s effektiv beziehungsweise idealisierte 150 KiB/s, 24 KiB/s konkurrierenden PCM-Strom, 500/150 ms Seek und beim CDDA-Szenario zusätzlich 500 ms Wiedereinstieg. Die zweite Rate ist die theoretische 1x-Mode-1-Obergrenze aus 75 Sektoren/s × 2048 B, kein gemessener nachhaltiger Durchsatz ([Mode-1-Datenrate](https://en.wikipedia.org/wiki/CD-ROM), [Mega-CD-Laufwerk](https://www.vgmuseum.com/systems/megacd/)). Datenzugriffe unterbrechen CDDA in diesem Modell. Eine alternative gepufferte/PCM-Audiostrategie muss gemessen werden.

Die Ausgabe trennt Originaldatei-Ladevolumen, konvertierte Geometrie und inkrementelle Chunktransfers. Originaldateien sind teilweise größer als die reservierten Decode-Fenster. Sie müssen für den Zielport mit unabhängig dekodierbaren Grenzen neu gepackt werden; die Geometriekonvertierung löst das nicht automatisch für Texturen, Sound, Schriften oder Events. Die tatsächlich verfügbare Vorladezeit bleibt ohne Kamera-Traces unbekannt.

## Entscheidungstore für Hardwaretests

Hybrid-ROM + CD bleibt Versuchskandidat. 320 × 224 bei 8 Bit und 50-Hz-PAL passt rechnerisch je Framebufferbank; 256 × 224 spart berechnet 14.336 Byte und 20 % Pixelarbeit je Bank. Daraus folgt weder mehr SDRAM noch eine gemessene Bildrate. Reine CD bleibt Gegenprobe mit eigener zusätzlicher Code-Residenz; die übernommenen Stressannahmen zeigen ihre Überläufe ausdrücklich.

Vor einer belastbaren Freigabe müssen reale PAL-Rev0-Objekt-/Kameratraces, maximale dynamische Instanzen, vollständige Texturkonvertierung, tatsächlich gelinkte Code-/Stackgrößen, Word-RAM-Ownership und Transferkosten unter gleichzeitigem Audio-/CD-Betrieb vorliegen. Hardwaretests sollen 4/8/16/32-KiB-Fragmente, Bankwechsel, kalte und warme ROM-Zugriffe sowie 320/256-Breite bei gleicher Szene vergleichen. Renderziel 25 FPS und Mindestziel 20 FPS entsprechen berechnet 40/50 ms; Simulation folgt der Originalrate. Eine endgültige CPU-Aufteilung wird daraus noch nicht abgeleitet.

## Reproduktion

```sh
python3 tools/phase0b_geometry.py --help
python3 tools/phase0b_streaming.py
python3 -m unittest discover -s tests -p 'test_streaming_phase0b.py' -v
```

Der Streaminglauf benötigt die zuvor erzeugten Metadaten in `reports/resources/` und `reports/geometry/` sowie lokal extrahierte Originaldateien nur für die hashgebundenen offenen Übergangsproben. Er kopiert keine Originalspieldaten in Berichte. Maschinenlesbare Grenzen, Quellenhashes und Unsicherheiten bleiben in den JSON-/CSV-Dateien erhalten.
