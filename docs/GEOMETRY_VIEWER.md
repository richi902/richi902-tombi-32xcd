# Offline-Geometrieviewer – Phase 0B

`tools/geometry_viewer.py` erzeugt einen lokal ohne Server nutzbaren HTML-Canvas-Viewer und ein PNG-Vergleichsbild je Ladegruppe. Python benötigt ausschließlich die Standardbibliothek; der Viewer läuft in einem Browser. Die Ausgangsdaten liefert der experimentelle Geometriekonverter. **Ladegruppe 1 entspricht der Debug-Section 0 des Referenzports**; die im Bericht verwendete Gruppennummer wird unverändert übernommen.

```sh
python3 tools/geometry_viewer.py \
  --root /Volumes/Privat/Projects/tombi-phase0b-private/geometry-v2 \
  --output /Volumes/Privat/Projects/tombi-phase0b-private/viewer-v2 \
  --report reports/geometry/viewer.json
```

Für ein einzelnes `viewer.json` kann `--input DATEI` statt `--root` verwendet werden. Alle HTML-Dateien, Bilder und enthaltenen Original- beziehungsweise konvertierten Koordinaten verbleiben physisch außerhalb dieses Git-Repositories. Das Werkzeug verweigert einen Artefaktausgabepfad innerhalb des Repositories. Der optionale JSON-Bericht enthält ausschließlich Zähler, Prüfresultate, Pfade und SHA-256-Hashes. `viewer-v2/index.html` dient als Einstiegsseite für alle exportierten Abschnitte.

Im Viewer stehen Original und konvertierte Geometrie in derselben orthographischen Projektion nebeneinander. Yaw und Pitch verändern den Blickwinkel. „Camera step“ wählt einen Punkt der vom Konverter gelieferten Kamerafahrt und die zugeordnete Sichtzelle. „Fit whole section“ zeigt die gesamte Geometrie; ausgeschaltet folgt die Ansicht dem Kamerapunkt. Die Wiedergabe durchläuft die vorhandenen Punkte mit 4 Schritten/s; das ist eine Visualisierungsgeschwindigkeit und keine gemessene Simulations- oder Renderbildrate. Der violette Linienzug visualisiert den Pfad, der rosa Punkt die aktuelle Position, gelbe Kanten die Grenzen der aktuellen Zelle.

Die ursprüngliche beziehungsweise konvertierte Geometrie ist blau beziehungsweise grün. Geometrie außerhalb der vorberechneten Kandidatenmenge erscheint optional grau. Rote Kanten zeigen geänderte oder fehlende konvertierte Polygonrecords an derselben Position in der Liste. Bernsteinfarbene Kanten zeigen Originalpolygone, deren AABB die gewählte Zelle schneidet, die aber nicht in ihrer Kandidatenliste stehen. Diese zusätzliche Prüfung ist nur ein lokaler Strukturhinweis: Sie ersetzt keinen konservativen Nachweis über sämtliche möglichen Kamerastellungen. Der Viewer zeigt Kandidatenanzahl sowie residente und vorgeladene Bytes aus den Konvertermetadaten an. Die residente Gesamtsumme enthält Prefetch und Metadaten bereits; die Prefetch-Angabe ist eine Teilmenge dieser Summe und wird nicht erneut addiert.

Dargestellt werden die statischen WMD-Kandidaten vom Typ `0x50`. Dynamische Modellbanken sind ohne Laufzeitbindungen und Objekttransformationen nicht räumlich platziert und werden nicht als sichtbare Schauspieler dargestellt. Leere statische Geometrie kann bei Sprite-/Hintergrundabschnitten korrekt sein.

Der PNG-Export zeigt die gesamte statische Geometrie der Ladegruppe in fester gemeinsamer Projektion, hebt die Kandidaten der ersten Zelle hervor und enthält Zähler und Speicherangaben. Er eignet sich zum visuellen Vergleich und zur Erkennung grober Konvertierungsfehler. Der maschinenlesbare Vergleich prüft zusätzlich Polygonanzahl und Polygonreihenfolge sowie sämtliche Felder der Polygonrecords: Vertexkoordinaten, Farben, Objekt-/Batch-/Materialreferenzen und die vom Konverter gelieferten `corner_tail_hex`, `prefix_hex` und `trailer_hex` mit UVs, Farb-/Kommandowörtern, Normalen und Padding. Auch fehlende gegenüber ausdrücklich vorhandenen Nullfeldern gelten als Unterschied. Ein übereinstimmendes Bild allein wäre kein hinreichender Konvertierungsnachweis.

**Grenzen:** Dieser Viewer ist ein Drahtgitter-Diagnosewerkzeug. Er implementiert weder PS1-Texturen/Paletten, Beleuchtung, Transparenz, Polygonreihenfolge, Frustumclipping noch Animationen. Er beweist keine bildgleiche Rasterisierung und stellt keine Zielrendererleistung dar. Die mitgelieferten `synthetic_aabb_sweep_not_gameplay`-Pfade sind künstliche AABB-Fahrten und **keine aufgezeichneteten Gameplay-Kamerapfade**. Sichtkandidaten sind weder tatsächlich sichtbare Polygone noch ein Beleg vollständiger dynamischer Event-/Objektabdeckung.

Tests: `python3 -m unittest discover -s tests -p test_geometry_viewer.py -v`. Sie prüfen verlustfreie Vergleichsfälle, Attribut-/Reihenfolgeveränderungen, fehlende beziehungsweise zusätzliche Polygone, unzulässige Zellen/Koordinaten, lesbare PNG-Struktur einschließlich CRC/Deflate, HTML-Script-Escaping sowie die Ausgabepfadsperre.

Die nachträglich erfassten HLE-Kamera-Scrollfolgen stehen in einem [separaten Viewer-Modus](RUNTIME_CAMERA_VIEWER.md). Sie werden wegen ungeklärter Weltkamerazuordnung nicht auf die WMD-Geometrie projiziert.
