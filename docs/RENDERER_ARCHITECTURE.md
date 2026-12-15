# Nativer Rendering-Prototyp

Phase 1A enthält freestanding C99 für SH2 und einen kleinen 68000-Dienst. Kein PS1-Interpreter, keine Spiellogik. Der identische mathematische C-Kern wird auf dem Host mit Sanitizern und im Ziel-ROM benutzt. Hostbilder belegen keine Hardwareleistung.

## Bildpfad

1. `res_read` liest ein Quelldreieck; Quads werden offline gemäß Phase 0B in `(0,1,2)` und `(3,2,1)` zerlegt. Es erfolgt keine Polygonreduktion.
2. Translation und 3×3-Transformation: s16-Q0-Quelle, Q8.8-Sichtkoordinaten, Q1.14-Matrix, ganzzahlige Zwischenprodukte. Die Diagnosekamera hat einen begrenzten angenäherten Y-Schwenk; die Matrixschnittstelle erlaubt weitere Transformationen. Der Schwenk ist keine exakt orthonormale Sinusrotation.
3. Sechs Sutherland-Hodgman-Clip-Ebenen: near/far/left/right/top/bottom. Vollständig außerhalb liegende Polygone werden verworfen. UVs werden an Schnittpunkten interpoliert. Near=16, Far=30.000 Quelleinheiten. Kein zusätzliches Szenen-AABB-/PVS-Culling.
4. Perspektivische Projektion, Nullflächen-/Backface-Culling. Frontflächen haben nach der y-Invertierung positive Bildschirmfläche.
5. Heapsort von hinten nach vorn. Ein separater ursprünglicher Auftragsschlüssel stabilisiert gleiche Tiefen auch nach Dual-Transformation. Feste Kapazität 2.048 Clipdreiecke; Überschreitung führt zur Fehleranzeige.
6. Affiner Edge-Rasterizer: Q16-UV-Steigungen einmal pro Dreieck, inkrementelle Kanten/UVs pro Pixel. 64-Bit-UV-Zwischenwerte schützen schmale Clipdreiecke vor Überläufen. Materialmapping einmal pro Dreieck. Keine perspektivisch korrekte Texturierung, kein Z-Buffer, keine Verdeckungsauflösung zyklisch überlappender Polygone.
7. 4-bpp-Texturen: low nibble zuerst, lokale 16er-Palette auf gemeinsame RGB332-Ausgabepalette. 8-bpp: direkter RGB332-Index. Index 0 ist transparent, wird übersprungen. Statischer Lichtfaktor je Fläche wird in eine 256er-Lookup-Tabelle umgerechnet. Keine dynamischen Normalen-/Lichtberechnungen pro Pixel.
8. Rechteckige, skalierbare Sprites mit Transparenz und Bildschirmgrenzen. Sprites liegen nach den Polygonen als Overlay. Der Marker in den Originalausschnitten ist ausdrücklich synthetisch.
9. Master präsentiert erst nach dem Abschluss aller Schreiber. Wort-Clear schreibt auch Null; Byte-Pixelwrites schreiben ausschließlich von Null verschiedene Werte. Das berücksichtigt die Nullbyte-Transparenz des 32X-Framebuffers. [32X-Handbuch](https://consolemods.org/wiki/images/e/e9/32X_Hardware_Manual_1994_Sega_text.pdf).

## Profile

| Profil | Interne Fläche | maximale Ausgabeindizes | Texturabtastung |
|---|---|---|---|
| HIGH | 320×224 | 256 | jeder Texel der vorbereiteten Textur |
| MEDIUM | 256×224 | 256 | 2er-Raster |
| LOW | 256×192 | 128 | 4er-Raster, überwiegend 4 bpp |
| MINIMUM | 256×160 | 64 | 8er-Raster und reduzierte Farbmaske |

Hardwareausgabe immer 320×224 packed pixel / 8 bpp. Kleine Flächen werden zentriert mit schwarzen Rändern dargestellt, ohne horizontale Streckung. Jede Bank benötigt 512 Byte Linientabelle plus 71.680 Byte Bild = **72.192 Byte von 131.072 Byte**. Nach jedem Flip wird ausschließlich die nicht angezeigte Bank beschrieben.

Die vorbereiteten Originalseiten sind bereits auf 32×32 reduziert; HIGH verwendet somit eine deutlich vereinfachte Ausgangsressource. Die Profile reduzieren die effektive Texturauflösung durch gröbere Abtastung. Es gibt noch keine separaten Mip-Pakete und **keine zusätzliche Textur-RAM-Ersparnis beim Profilwechsel**. LOW/MINIMUM beschränken die Ausgabe durch Masken auf höchstens 128/64 Indizes. Das ist eine Funktionsgegenprobe; offline erzeugte kleinere Mips und bessere Paletten sind sinnvolle nächste Optimierungen.

## SH2-Aufteilungen

| Modus | Master | Slave | Bandbreitenfolge |
|---|---|---|---|
| SINGLE | Transform, Clip, Sort, Raster, Sprites | wartet mit gedrosseltem Polling | Referenz, kein zweiter Rasterleser |
| DUAL ROWS | komplette Vorbereitung, obere Bildhälfte | untere Bildhälfte | beide lesen dieselbe sortierte Liste und Texturen; disjunkte Ausgabezeilen |
| DUAL TRANSFORM | gerade Eingabedreiecke, Zusammenführen/Sort, kompletter Rasterpass | ungerade Eingabedreiecke | zwei getrennte Listenhälften, begrenzte zusätzliche Kopie nur dieser Liste |

Sprites liegen zunächst vollständig auf dem Master, auch im Zeilenmodus. Derselbe Ergebniszähler darf daher nicht als ideale parallele Spriteleistung interpretiert werden. Mailboxfelder und Nutzdaten sind cache-through; Sequenz wird zuletzt geschrieben, ACK erst nach Abschluss. `volatile` und Compilerbarrieren verhindern compilerseitige Umordnung. Es gibt keine Jobs über Flip, Reload oder Cachefreigabe hinweg. Dual-Transformation besitzt je CPU 1.024 Ausgabeeinträge und kann bei extremer Clipvermehrung früher kontrolliert abbrechen als SINGLE.

SDRAM, ROM und Framebufferbus bleiben gemeinsame Engpässe. Das Zeilenmodell liest jede Liste zweimal; ungleichmäßige Bildhälften erzeugen Wartezeit. Das Transformmodell hilft nur bei nennenswertem Vorbereitungsanteil. Ein Faktor 2 wird weder angenommen noch behauptet.

## Boot, Diagnose und Grenzen

Bootquellen stammen aus dem Marsdev/Chilly-Willy-Beispiel, fixiert auf `3318d3f39823154b24ce48bfa5d8fe6e3f6cde3f`. MIT-Hinweis unter `src/boot/LICENSE.marsdev`. Der unveränderte Standard-Initialisierungsblock wird übernommen; die Freigabe des zweiten SH2 lädt nach dem Initializer den COMM-Basiszeiger erneut. Geänderte BSS-/Stack-/RAM-Code-Links und der 68000-Datenkopierpfad sind projektspezifisch. Der konkrete Bootpfad besitzt **noch keine Hardwarequalifikation** für EverDrive V1 FW7/OS9. Im benachbarten RAM-Diagnoseprojekt ist native SH2-Qualifikation ebenfalls offen; dessen Mapperlogik wird nicht übernommen.

BIOS kopiert Vektoren und heißen Code ins SDRAM. Immutable Assetdaten bleiben im ROM. Der Reset-Kopierer liegt ebenfalls im ROM und kopiert die vollständige Payload, bevor die SH2 wieder starten. Masterstack und Slavestack erhalten je 16 KiB einschließlich unterer 64-Byte-Wächter; Guards für Drawliste und Texturcache werden nach Frames geprüft. Kein Heap, keine Rekursion im Sortierer. Die Linker begrenzen ROM und SDRAM. `fatal` stoppt mit rotem Bild und binärem Fehlercode; CPU-Ausnahmen halten an. Stackwächter erkennen Überschreitung nachträglich und sind kein Speicherschutz.

Der 68000 pollt VBlank und bedient Controller/VDP-Text aus Work RAM. Der 32-Bit-Zähler wird mit 16-Bit-Seqlock veröffentlicht. Es gibt keinen Audiotreiber und keine CD-Aktivität. HUD-Aktualisierung ist bewusst außerhalb des Benchmarkintervalls; der interaktive HUD-Durchsatz entspricht deshalb nicht der gemessenen reinen Renderkadenz.

Korrektheitsgrenzen: Painter-Artefakte, affine Verzerrung, keine Semitransparenz, keine Texture-Windows, keine originale Kamera-/Actorplatzierung. Diese Eigenschaften und Boot, PAL-Timing, Cache-/Mailboxverhalten, Flips und Controller sind auf echter Hardware noch zu prüfen.

## Phase 1B Zwischenstand

Primäre automatische Diagnose: 40 repräsentative Fälle; historische 1.440er
Dekodierung bleibt für Reproduktion erhalten. Dadurch schrumpft die persistente
Ergebnistabelle. Stackmarkierung erfolgt je CPU unterhalb des aktuellen SP mit
128-Byte-Marge, Abfrage über cache-through; kein Ersatz für Stackgrenzenwächter.
Region kommt vom Main68k-Versionsregister. Rendererquellen bleiben ROM/SDRAM.
Ein banklokaler Cartridge-Lease erfordert einen neuen Main68k-/SH2-Handshake,
bevor zusätzliche Quellen sicher in Renderaufträge eingebunden werden können.
