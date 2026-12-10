# Experimentelles Geometrieformat G0B1

Stand: 10.12.2026. **Implementiert und an lokalen PAL-Rev.-0-Ressourcen geprüft**, kein endgültiges 32X-Format. `tools/phase0b_geometry.py` liest die in Phase 0 validierten WMD-Slices, erzeugt drei tatsächlich serialisierte Layouts und dekodiert jedes wieder. Die Rückwandlung muss mit sämtlichen ursprünglichen WMD-Bytes übereinstimmen. `reports/geometry/blocks.json` enthält Größen, Hashes und Prüfergebnisse, keine Modellkoordinaten.

## Erhaltungsregeln

WMD besitzt Objektzeiger und vier oder acht Primitive-Batches. Der Konverter erhält Objektidentität, Batch, Polygonreihenfolge und Eckreihenfolge. Er dedupliziert gespeicherte Koordinaten; dadurch werden keine Objekte, Draw-Aufrufe oder Transformationsräume zusammengelegt. Identische Positionen mit verschiedenen UVs oder Farben bleiben verschieden attributiert. Alle Farb-/Kommandowörter, UVs, Paddingbytes, Normalen und unbekannten Schlusswörter bleiben bytegenau erhalten. Materialreferenzen zeigen auf ein Wörterbuch aus vollständigem Präfix und Trailer eines Quellpolygons. Dieses sichere erste Materialmodell bietet weniger Reduktion als ein späteres getrenntes Farb-/Normalenwörterbuch.

Koordinaten bleiben **vorzeichenbehaftete s16 in ursprünglichen Q0-Einheiten**. Es gibt keine Rundung oder Skalierungsänderung. Das gepackte Layout speichert einen exakten ganzzahligen Ursprung und positive Differenzen mit individuell berechneter Bitbreite je Achse. UVs und Farben bleiben 8 Bit. Indexüberläufe werden abgewiesen; dann muss ein Chunk geteilt werden. Quads behalten vier Ecken; ein Viewer darf sie in `0,1,2` und `3,2,1` zerlegen, die Datei trianguliert sie nicht.

WHM-Kollision, APD, WSS, FOUR-Morphdaten, Animationen, Eventlogik, Texturen und Audio werden **nicht umgeschrieben**. Für ein künftiges Zielsystem sind FOUR-Eckbindungen über die erhaltene Quellreihenfolge aufzulösen. Eine unveränderte WMD-Bank ist noch kein Beleg, dass sämtliche externen Zeiger bereits auf ein neues Format zeigen. Eine vorberechnete Beleuchtung wurde bewusst nicht eingebrannt: Sie würde den vollständigen Byte-Roundtrip und möglicherweise dynamische Lichtzustände verändern.

## Binärstruktur

Alle Mehrbytefelder sind Little Endian. Der Header hat 64 Byte. Das ist eine Offline-Entscheidung; ein SH2-Consumer muss Endianness und nicht ausgerichtete Zugriffe ausdrücklich behandeln. Ein solcher Consumer wurde hier nicht implementiert.

| Offset | Feld | Format |
|---:|---|---|
| 0 | Magic | vier Bytes `G0B1` |
| 4 | Version | u16, derzeit 1 |
| 6 | Layout | u8: 0 indexed, 1 corner_indexed, 2 packed |
| 7 | Zahl der Quell-Batches pro Objekt | u8: 4 oder 8 |
| 8 | Objektanzahl | u32, praktisches Indexlimit 65.535 |
| 12 | Polygonanzahl | u32 |
| 16 | Vertexpoolanzahl | u32, maximal 65.536 |
| 20 | Materialanzahl | u32, maximal 65.536 |
| 24 | Ursprung xyz | drei s32 |
| 36 | Bitbreiten xyz | drei u8, je 1 bis 16 |
| 39 | Padding | null |
| 40 | Vertexdatenlänge | u32 |
| 44 | Materialdatenlänge | u32 |
| 48 | Polygondatenlänge | u32 |
| 52 | rekonstruierte WMD-Größe | u32 |
| 56 | CRC32 über alle Daten nach dem Header | u32 |
| 60 | reserviert | u32, null |

Danach folgen Vertexpool, Materialwörterbuch und Polygonrecords, jeweils ohne implizite Auffüllung. Der Decoder prüft Gesamtlänge, CRC, Domänen, Referenzen, Reihenfolge, Koordinatenbereich und die Struktur der rekonstruierten WMD-Datei. CRC dient der Fehlererkennung; SHA-256 im Bericht bindet die vollständige Ausgabe.

| Layout | Vertexpool | Polygonrecord nach dem gemeinsamen Header |
|---|---|---|
| `indexed` | eindeutige xyz, je 6 Byte | u16-Positionsindizes, dann je Ecke zwei originale UV-/Paddingbytes |
| `corner_indexed` | eindeutige xyz plus zwei UV-/Paddingbytes, je 8 Byte | u16-Eckindizes |
| `packed` | eindeutige xyz als exakte Differenzen zum Ursprung, bitweise LSB zuerst | wie indexed |

Der gemeinsame Polygonheader ist `u16 object, u8 batch, u8 corner_count, u16 material`. Danach folgen drei oder vier Indizes und gegebenenfalls die zwei Eckbytes. Farben und Normalen bleiben im Materialeintrag, weshalb auch farbliche Nähte erhalten bleiben. Ein Materialeintrag ist `u16 prefix_length, u16 trailer_length`, gefolgt von genau diesen Bytefolgen. Die Bedeutung der Präfixlänge ergibt sich aus Batch und Eckzahl; die wiederhergestellte WMD-Prüfung validiert auch die Kommandofamilie.

## Statische Chunks und Sichtzellen

`kind == 0x50` wird als **statischer Kandidat** behandelt; andere WMD-Banken sind dynamisch oder semantisch ungeklärt. Das ist eine konservativ dokumentierte Klassifikation, kein Nachweis unveränderlicher Weltgeometrie in jedem Eventzustand. Dynamische Banken werden nicht anhand ihrer lokalen Modellkoordinaten ausgeblendet. Für das Arbeitsset wird jede byteidentische Basis-/Abschnittsbank einmal vollständig gehalten. Mehrfach instanziierte Modelle, Transformationen, Animation und Skriptbindungen sind zusätzlich zu messen; die Summe gespeicherter Banken ist kein echter Laufzeit-Maximalwert.

Statische Polygone gehören anhand ihres x-Schwerpunkts genau einem Chunk. Ein Chunk enthält eine unabhängig dekodierbare G0B1-Datei und einen Quellpolygonindex von vier Byte pro Polygon. Objekte und Polygonreihenfolge bleiben rekonstruierbar. Der Chunk wird vollständig geladen, wenn seine AABB einen Kamerabereich berührt; lange Polygone werden niemals nur nach ihrem Schwerpunkt verworfen.

Die Kameraexperimente sind **simulierte orthographische x-Fahrten**. Sie behalten sämtliche y-/z-Tiefen und verwenden keine Verdeckungs- oder Rückseitenelimination. Pro Kamerazelle wird der Bereich um das vollständige Intervall möglicher Kamera-x-Positionen erweitert. Deshalb ist die Kandidatenmenge für jeden Punkt innerhalb dieses beschriebenen Bereichs konservativ. Es ist **keine konservative Sichtbarkeitsgarantie für die unbekannten Originalfrusta**, Rotationen, Cutscenes oder Skriptdeformationen.

Vier Paare aus Zellschritt/Sichtfenster werden verglichen: 256/512, 512/1024, 1024/2048 und 2048/4096 ursprüngliche Koordinateneinheiten. Kein Paar ist auf Basis realer Kameraprojektion kalibriert. Die Standardauswertung nutzt 512/1024. Beide Nachbarzellen werden vorausgeladen, wobei aktive Chunks nicht doppelt zählen. Die Zahl der Zellen ist auf 256 begrenzt; bei größeren Bereichen wird der Schritt vergrößert und die tatsächliche Zelle im privaten Payload gespeichert.

Das Arbeitsset zählt aktive Chunks, benachbarte Prefetch-Chunks, vollständige dynamische Banken, jeden G0B1-Header, Quellindexmaps sowie Zellheader (32 Byte), zwei Bitsets und 32 Byte je Chunkverzeichniseintrag. Der Streaming-Simulator ergänzt eine eigene Cacheverwaltung; Transfer-, Dekompressions-, Transformations-/Sortierarrays, Texturen, Animation und Code liegen in getrennt ausgewiesenen Kategorien. Das Offline-JSON ist kein Ziel-RAM-Layout.

Die private Datei `chunks.json` hält Chunkgrenzen, Polygonzuordnung und Größen. `viewer.json` enthält Original- sowie aus tatsächlich dekodierten Chunks zusammengesetzte Geometrie, Zellen und den synthetischen Pfad. Die Dateien werden außerhalb des Repositories gespeichert. Reports enthalten ausschließlich Aggregate, Identitäten und Hashes.

## Reproduktion

```sh
python3 tools/phase0b_geometry.py \
  --disc generated/disc \
  --private-out /Volumes/Privat/Projects/tombi-phase0b-private/geometry-neuer-lauf
python3 tools/geometry_viewer.py \
  --root /Volumes/Privat/Projects/tombi-phase0b-private/geometry-neuer-lauf \
  --output /Volumes/Privat/Projects/tombi-phase0b-private/viewer-neuer-lauf \
  --report reports/geometry/viewer.json
python3 -m unittest discover -s tests -p test_phase0b_geometry.py -v
```

Der Konverter verlangt einen frischen privaten Ausgabepfad und prüft die SHA-256-Werte der Quelldateien gegen Phase 0. Konvertierte Geometrie, PVS, Quellindexmaps und Vergleichsbilder dürfen nicht in Git aufgenommen werden. Eine Layoutgröße ist **berechnet aus tatsächlich geschriebenen Bytes**; Zell-/Prefetch-Arbeitssets sind **simuliert**; tatsächliche Gameplay-Sichtbarkeit und Zielrendererleistung bleiben **unbekannt**.
