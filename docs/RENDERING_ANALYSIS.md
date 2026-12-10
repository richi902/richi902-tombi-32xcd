# Renderinganalyse

**Status:** Quellcodebeobachtungen und berechnete Schranken; Qualitäts-/CPU-Bewertungen sind Schätzungen. Keine Sega-FPS-Messung, kein fertiger Renderer. Polygonzahlen auf Disc ergeben noch keine gleichzeitig sichtbaren Polygone oder Pixelkosten.

## Ausgangspunkt und Wiederverwendung

Der native Referenzport enthält tatsächlich einen Software-GPU-Backend: [`port2/shims/gpu.c`](https://github.com/afsenovilla/Tombi-Decomp/blob/354570dd193441a81a77d1f9b83fe32743942b02/port2/shims/gpu.c#L1), Commit `354570dd193441a81a77d1f9b83fe32743942b02`. `soft_tri`, `soft_rect`, `soft_line`, `texel`, `blend` und der GP0-/Ordering-Table-Decoder bieten eine prüfbare Funktionsreferenz. `vram_store[512][1024]` belegt rechnerisch **1.048.576 B** allein für das PS1-VRAM-Abbild. Zusätzliche Host-/Widescreen-/Ausgabepuffer kommen hinzu. Unveränderte Übernahme passt nicht in 256 KiB 32X-SDRAM und ist keine realistische erste Implementierung.

Wiederverwendbar nach Lizenzprüfung: Paketbedeutung, Blend-/Texelregeln, Vergleichsbilder und ausgewählte Festkommaarithmetik. Ersetzt werden müssen Speicherlayout, Texturverwaltung, Ausgabepuffer, GTE-Anbindung, Jobaufteilung und Host-APIs. OpenGL-/SDL-Code ist keine SH2-Rasterlösung. Die umfassende Quellcode-/Lizenzprüfung steht in [SOURCE_ANALYSIS.md](SOURCE_ANALYSIS.md).

## Varianten A–D

| Ansatz | Grafikqualität (geschätzt) | RAM/Datenträger (geschätzt) | CPU und Grenzen (geschätzt) |
|---|---|---|---|
| A: vollständige Polygon-Softwarepipeline | flexibelste Kamera; Originalgeometrie am ehesten darstellbar | sichtbare Geometrie, Texturcache, Renderlisten; kein Voll-VRAM | höchstes Transform-/Raster-/Blendrisiko; fehlende Hardware-GTE/GPU |
| B: statische Geometrie vorberechnen + dynamisch rendern | nahe Original bei konservativem Culling und identischen Kamerapfaden | Zellen, Cluster, Kamera-/Sichttabellen zusätzlich; kleinere aktive Mengen | spart Setup/Sichtbarkeit; Textur-/Pixelarbeit bleibt |
| C: Hintergrundebenen vorberechnen + Polygone/Sprites | gut für begrenzte Kamerabewegungen; Fehler an Ebenenwechseln möglich | große Hintergrund-/Maskenmenge; Chunkwechsel nötig | weniger statische Rasterarbeit; Blend, Masken und dynamische Figuren bleiben |
| D: 32X + MD-VDP | HUD/geeignete Parallaxe günstig; begrenzte Paletten/Kacheln | verteilt auf SDRAM, Framebuffer und separate 64-KiB-VRAM | Entlastung nur bei weniger 32X-Pixeln; VDP-DMA/Tilewechsel kosten Main-Zeit |

**Vorläufige Empfehlung:** B als Basiskandidat, C und D pro Kamerasegment erproben. A dient als Qualitäts-/Kostenreferenz. Eine pauschal vorgerenderte Welt ohne Prüfung aller Kamerapfade ist nicht begründet. Ein D-Hintergrund spart nur dann Füllarbeit, wenn die 32X-Pipeline die verdeckten Pixel auch auslässt.

## Kamera, Sichtbarkeit und Bildoperationen

| Eigenschaft | PC-Konvertierung | Laufzeit / verbleibendes Risiko |
|---|---|---|
| Kamerapfade | Segmentieren; konservative Sichtmengen über **alle** Positionen/Winkel eines Segments | tatsächliche Kamera, Sonderevents und freie Korrekturen berücksichtigen |
| Tiefenebenenwechsel | statische Ebenen in Vorder-/Hintergrundteile und Sichtzellen zerlegen | dynamische Z-/Sortierreihenfolge; Figurenwechsel darf Masken nicht falsch schneiden |
| Figurenverdeckung | statische Tiefen-/Occlusionmasken für feste Ansichten erzeugen | bewegte Plattformen, Türen, Gegner und Kamerafahrten benötigen dynamische Behandlung |
| Transparenz | feste Layer vorverrechnen, Material-/Blendklassen bündeln | originale PS1-Halbtransparenz ist keine einfache binäre Transparenz; Reihenfolge beachten |
| Gouraud/Beleuchtung | statisches Licht in Texturen backen, Palettencluster oder Lichtstufen vorberechnen | dynamische Licht-/Farbänderung, Figurenlicht und Übergänge bleiben dynamisch |
| Texturierung | Atlanten, kleinere Texturen, gemeinsame Paletten, lokales UV-Remapping | Cachemisses, UV-Nähte, Alpha/Maskbit und Qualitätsvergleich |
| Sortierung | statische Teilordnung/Cluster vorberechnen | Kamera und dynamische Objekte ändern die Ordnung; kein pauschal gültiges einmaliges Sortieren |
| Clipping | Weltzellen und konservative Bounds vorberechnen | Near-Plane und Screen-Clipping weiterhin nötig; Überläufe testen |
| Perspektive | Materialweise Subdivision-/Affine-Fehlergrenzen bestimmen | Original-PS1-Texturen sind affin; perspektivische Korrektur ist für Originaltreue nicht überall nötig |
| Parallaxe | MD-Tileebenen dort backen, wo Scrollmodell passt | freie Perspektivrotation passt nicht automatisch auf zwei Scrollplanes |

Sichtmengen dürfen zu viel enthalten, aber keine später sichtbaren Polygone ausschließen. Jede veränderte Event-/Tür-/Weltvariante braucht eine Zustandsklasse oder eine sichere Vereinigung. Präberechnete Lichttexturen erhöhen Datenträger- und Texturcachebedarf; identische Geometrie darf dadurch nicht in zu viele Varianten vervielfacht werden.

Das 32X/MD-Compositing bietet Priorität und Transparenzregeln, keine gemeinsame frei verwendbare Tiefenebene. Die Zielpipeline muss diese als ausdrückliche Bildoperation abbilden. Die MD-Seite hat Tiles/Scrollplanes/Sprites mit eigener Palette; dadurch wird ein beliebiger PS1-Hintergrund nicht direkt VDP-tauglich. [32X Hardware Manual, Priority, S. 46](https://consolemods.org/wiki/images/e/e9/32X_Hardware_Manual_1994_Sega_text.pdf#page=47), [Genesis Software Manual, VDP/Color Palette](https://segaretro.org/images/9/95/GenesisSoftwareManual.pdf#page=18).

## Berechnete Untergrenzen, keine Geschwindigkeitsprognose

Nominale PAL-SH2-Frequenz aus 53,203424 MHz × 3/7 = **22,801467 MHz**; pro SH2 bei 25 FPS rund **912.059 Takte pro Bild**. Beide CPUs ergeben höchstens 1.824.117 Taktschritte, vor Synchronisation und Buswartezeiten. Die gemeinsame Busarchitektur verhindert die Annahme einer garantierten Verdopplung. [32X Hardware Manual, Clock Used by the 32X, S. 52](https://consolemods.org/wiki/images/e/e9/32X_Hardware_Manual_1994_Sega_text.pdf#page=53).

320 × 224 = **71.680 Bildpixel**; bei 25 FPS sind das **1.792.000 ausgegebene Pixel/s**. Beide nominalen SH2-Taktbudgets zusammen ergeben rechnerisch nur **25,45 Takte pro ausgegebenem Pixel**, bei zweifachem Overdraw 12,72 Takte pro Fragment – noch ohne Logik, Transformation, Clears, Texturmisses oder Kopieren. Das ist eine optimistische Obergrenze des verfügbaren Zeitbudgets, kein gemessener Rasterpreis.

Ein unkomprimierter 8-bpp-Hintergrund von 71.680 B benötigt bei nominal 150 KiB/s mindestens **0,467 s** reine sequenzielle Lesezeit; Disc-Seek und Protokoll kommen hinzu. Selbst 25 verschiedene Bilder/s wären 1,792 MB/s. C muss deshalb scrollbare Chunks, Bildwiederverwendung und lokale Puffer nutzen; kontinuierliches Nachladen ganzer neuer Bilder ist ohne Kompression nicht tragfähig.

320×224 in 16 bpp passt nicht in eine 128-KiB-Framebufferbank. 8 bpp passt; genaue Rechnung in [MEMORY_BUDGET.md](MEMORY_BUDGET.md). Erst prüfen, ob 256 Farben inklusive Figuren, HUD-Abgrenzung und Beleuchtung ausreichen. Alternativen mit 16 bpp benötigen geringere einzigartige Zeilen, Wiederholung oder sichtbare Ränder; Qualitätsfolgen ausdrücklich vergleichen.

## Statische Extremfälle aus allen Gebieten

**Gemessen/berechnet:** Über 134 Abschnittsgruppen (Sprache 0; `SYSTEM` und Basisgruppen ausgeschlossen) liegen im Mittel 1.252,28 Polygone und 4.756,22 Vertexreferenzen vor; Mediane 305 bzw. 1.116. `AREA06 / 1` enthält maximal **6.910 Polygone / 25.046 Vertexreferenzen / 327.132 B WMD-Geometrie**. Diese Zahlen wurden vollständig formatvalidiert, sagen aber nichts über die pro Bild sichtbare Teilmenge. Ein Benchmark muss Kamera und Sichtbarkeit dieses Abschnitts erfassen, bevor daraus ein Dreiecksziel abgeleitet wird.

`AREA09 / 2` ist mit **638.976 B GRPX-Abschnittsuploads** ein anderer Stressfall. `AREA05 / 1` hat mit **1.218.500 B entpackten Quelldateien** den höchsten Abschnittsbestand. Der höchste ganze Disc-Gebietsbestand ist `AREA19`; die Gebietsgröße allein bestimmt keine Renderlast. [Reproduzierbare Verteilung](../reports/resource_pressure.json), [Ressourcen- und Budgetvergleich](MEMORY_BUDGET.md#messwerte-aller-abschnitte-und-daraus-folgende-zielschranken).

Das geschätzte 40-KiB-Geometrieziel verlangt beim AREA06-Extrem einen Größenfaktor **7,99**. Sichtzellen/Indexierung und Detailreduktion sind dafür Kandidaten; weder dieser Faktor noch 25 FPS wurden bereits erreicht. Über mehrere Speicher gehaltene kalte Daten vermeiden nicht die Kosten für deren Bereitstellung im aktiven SH2-Arbeitsset.

## Benötigte Messmatrix vor Implementierungsfreigabe

Alle identifizierten Gebiete nach geladenen Bytes, entpackten Bytes, geometrischer Komplexität und tatsächlichem Sicht-/Asset-Arbeitsset ordnen. Danach jeweils ein Extremfall für Texturmenge, Overdraw/Transparenz, Anzahl aktiver Figuren, Kamerafahrt und Ebenenwechsel wählen; diese müssen nicht dasselbe Gebiet sein.

Pro A/B/C/D: gleiche Kamera-/Eingabetraces; 8-/16-bpp-Zielauflösung nennen; Linkermap, Peak-RAM je Pool, sichtbare Dreiecke, transformierte Vertices, gezeichnete Fragmente, Texturmisses, FIFO-Zeit und Frameperzentile protokollieren. Für C/D zusätzlich Masken-/Tilefehler beim Wechsel der Tiefenebene visuell prüfen. Die Zielwerte 25 FPS und vorläufig mindestens 20 FPS bleiben bis zu diesen Benchmarks **unbekannt**.
