# Offline-Geometrievergleich – Phase 0B

**Berechnet:** 11 ausgewählte Ladegruppen wurden aus `geometry-v2` in ein neues, externes `viewer-v2`-Verzeichnis exportiert. Alle vollständigen Polygonrecords sind zwischen Original und aus dem Zielformat zurückgelesener Geometrie identisch; 0 Abweichungen. Die 3 leeren statischen Abschnitte sind ausdrücklich keine vollständige Grafikvalidierung.

| Ladegruppe | statische Polygone | Recordabweichungen | Zellen/Pfadpunkte | Abdeckung |
|---|---:|---:|---:|---|
| AREA00/1 | 3721 | 0 | 7 | statische WMD-Kandidaten |
| AREA00/2 | 3721 | 0 | 7 | statische WMD-Kandidaten |
| AREA00/3 | 3721 | 0 | 7 | statische WMD-Kandidaten |
| AREA03/5 | 5062 | 0 | 9 | statische WMD-Kandidaten |
| AREA04/6 | 171 | 0 | 1 | statische WMD-Kandidaten |
| AREA05/1 | 0 | 0 | 1 | keine statischen WMD, dynamische Banken unplatziert |
| AREA05/3 | 0 | 0 | 1 | keine statischen WMD, dynamische Banken unplatziert |
| AREA06/1 | 6910 | 0 | 10 | statische WMD-Kandidaten |
| AREA09/1 | 4124 | 0 | 8 | statische WMD-Kandidaten |
| AREA09/2 | 0 | 0 | 1 | keine statischen WMD, dynamische Banken unplatziert |
| AREA14/8 | 980 | 0 | 4 | statische WMD-Kandidaten |

Viewer und Vergleichsbilder: [lokaler Index](/Volumes/Privat/Projects/tombi-phase0b-private/viewer-v2/index.html). Der [maschinenlesbare Bericht](viewer.json) enthält Eingabe-/Artefakthashes und die genauen Pfade. Reproduktion und Bedienung: [GEOMETRY_VIEWER](../../docs/GEOMETRY_VIEWER.md). Alle 11 PNG-Dateien haben 1280 × 620 Pixel. Originalkoordinaten, HTML-Payloads und Bilder liegen außerhalb Git.

Die Bilder zeigen gemeinsame orthographische Drahtgitterprojektionen. Rot würde eine Konvertierungsabweichung markieren; grau zeigt Geometrie außerhalb des aktuellen Kandidatensatzes. Gelb visualisiert die Sichtzellengrenzen, violett die künstliche Kamerafahrt. Speicherangaben stammen aus dem berechneten/simulierten Konvertermodell und enthalten auch nicht dargestellte dynamische Bankkandidaten; Total enthält Prefetch und Metadaten bereits.

**Unbekannt:** Textur-/Palettengleichheit, korrekte Animation/Objektplatzierung, tatsächliche Verdeckung, PS1-Clipping/Sortierung und reale Weltkamera-Frusta/-Pfade. Nachträglich beobachtete Scrollsteuerfolgen stehen im [separaten HLE-Scrollplotbericht](../runtime/CAMERA_VIEWER_REPORT.md). Leere statische WMD-Gruppen AREA05/1, AREA05/3 und AREA09/2 benötigen eine separate Sprite-/Hintergrundvalidierung. Die anderen Gruppen enthalten ebenfalls keine platzierten dynamischen Akteure. Sichtkandidaten sind keine gemessenen sichtbaren Polygone.

Validierung: 6 automatisierte Tests für Record-/Attribut-/Reihenfolgevergleich, defekte Eingaben, PNG-Struktur, HTML-Escaping und Pfadsperre bestanden. JavaScript-Syntax und der Hauptzeichencode wurden zusätzlich mit Node und einem begrenzten Canvas-/DOM-Stub für AREA06/1 und die leere AREA05/1 geprüft; dies ist kein realer Browsertest. AREA06/1, AREA09/1, AREA03/5, AREA14/8 und die leere AREA05/1 wurden visuell geprüft.
