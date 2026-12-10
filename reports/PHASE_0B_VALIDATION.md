# Phase-0B-Validierung

Stand: 10.12.2026. **Lokal ausgeführte Prüfungen**, keine Zielhardwaretests. Die Einschränkungen des HLE und der synthetischen Sichtzellen bleiben bestehen.

## Automatisierte Tests

`python3 -m unittest discover -s tests -q`: **91 Tests bestanden**. Abgedeckt sind die vorhandenen Phase-0-Decoder sowie neue Tests für alle drei verlustfreien Layouts, Attributnähte/Normalen/Padding, fehlerhafte Referenzen/CRC/Trunkierung, grenzüberspannende Chunks, Prefetch-/Lifecycle-Buchhaltung, getrennte Pools, Workspace, 1x-CD-Bandbreitenschranke, HLE-Traceklassentrennung, Perzentile, explizite Abdeckung, Viewer/PNG/HTML und sichere Kamera-Scrollinterpretation.

Die Format-/Fehlereingabetests verwenden synthetische Fixtures. Die vollständigen lokalen Originalressourcen wurden separat durch Konvertierung, Rückwandlung und Artefaktverifikation geprüft. Originaldaten sind keine Testfixtures im Git.

## Referenzbuild

`tools/reference_build.py audit` und der zusätzliche unabhängige Verifikationslauf bestätigen **26/26 Original-/Linkdateien byteidentisch**. Der eigentliche Matchingbuild hatte null C-Kompilierfehler; 31 ASM-Fallbacks sind separat dokumentiert. Ein nativer ARM64-Portlauf ist nicht gelungen. [Buildbericht](runtime/RUNTIME_REPORT.md), [einzelne Programme](runtime/reference_build.json), [Tool-/Umgebungsidentitäten](runtime/reference_environment.json).

## Konverter und gespeicherte Evidenz

`python3 tools/verify_phase0b.py --geometry-private /Volumes/Privat/Projects/tombi-phase0b-private/geometry-v2`: **PASS**. Geprüft wurden:

- 227 WMD-Records mit 327 unterschiedlichen serialisierten Layoutdateien; Rückwandlungsgröße und vollständiger Quell-SHA-256 stimmen jeweils überein.
- 402 private Konverterartefakte einschließlich originaler/konvertierter Viewer-Payloads und Chunkzuordnungen anhand ihrer Größe und SHA-256.
- 134 Ladegruppen und 329 synthetische Zellen; Chunk-/Metadatensummen sowie Slot-/Workspace-Gesamtzahlen unabhängig neu berechnet.
- 11 Original-/Konvertiert-Viewergruppen und deren HTML-/Bildhashes, ohne Recordabweichung.
- Alle 5.757 beobachteten HLE-Tabellen aus dem erhaltenen Raw-Trace neu aggregiert; die Statistiken sind identisch.
- 13 beobachtete Scrollfolgen sowie ihre Artefakte und quellengebundene Interpretationsgrundlage; keine Weltkamera-Zuordnung behauptet.
- Erneut sämtliche 26 Originaldateien gegenüber den gelinkten Programmen.

[Maschinenlesbarer Prüflauf](PHASE_0B_VERIFICATION.json). Alle Eingangsmetadaten werden gegen die gespeicherten Quellenhashes geprüft. Dies reproduziert die erhaltenen Messdaten; es ist keine erneute Gameplayausführung und kein Hardware-Nachweis.

## Sichtprüfung und Viewer

Die Offlinebilder für AREA06/1, AREA09/1, AREA03/5, AREA14/8 und die ausdrücklich leere statische AREA05/1 wurden visuell geprüft. Original und tatsächlich dekodierte Chunkgeometrie verwenden dieselbe Drahtgitterprojektion. Farben, UV-/Normalenbytes und Reihenfolge werden zusätzlich als vollständige Records verglichen. Leere statische Räume beweisen keine korrekte Sprite-/Hintergrundgrafik.

Die JavaScript-Zeichenpfade wurden mit einem begrenzten Node-DOM-/Canvas-Stub geprüft, einschließlich Follow-Kamera, leerer Geometrie sowie erstem/letztem beobachteten Scrollsample in normaler und künstlicher Traceklasse. **Kein echter Browsertest** und kein PS1-Textur-/Rastervergleich. Einzelheiten: [Geometrieviewer](geometry/VIEWER_REPORT.md), [Scrollviewer](runtime/CAMERA_VIEWER_REPORT.md).

## Budgetprüfung

`python3 tools/check_memory_budget.py --csv reports/memory_budget.csv`: **40 physisch getrennte Pool-Szenarien validiert**. Zwei ausdrücklich geplante Überläufe der Phase-0-CD-only-Stresskonfiguration bleiben erhalten: SDRAM 24 KiB, Program RAM 48 KiB. Der strikte Modus muss diese Modellüberschreitungen zurückweisen.

Die Phase-0B-Simulation prüft darüber hinaus 32/40/48/64-KiB-Slots und 320/256-Breite. Große priorisierte Geometriezellen passen weiterhin nicht; 48/64-KiB-Slots überschreiten bei unveränderten Hybrid-Stressreservationen SDRAM um 8/24 KiB. Diese negativen Machbarkeitsergebnisse werden ausdrücklich berichtet. Keine Framebufferreserve wird zu SDRAM umgerechnet. [Vollständige Allokationen](streaming/pool_scenarios.json).

## Repositoryprüfung

`git diff --check`: **PASS**. `python3 tools/check_repository.py --out reports/PHASE_0B_REPOSITORY_SAFETY.json`: **PASS**, keine Original-/Konverter-/Bilddateien unter den Git-Kandidaten oder in erreichbarer lokaler Git-Historie erkannt. [Maschinenlesbare Grenzen des Checks](PHASE_0B_REPOSITORY_SAFETY.json). Die Prüfung nutzt Pfade/Erweiterungen/NUL-Präfixe und ist keine vollständige rechtliche Provenienzklassifikation.

Konvertierte Geometrie und Bilder liegen physisch außerhalb dieses Repositories. Disc, Extraktion, Quellklone, Toolchains, Raw-Traces und Zustände bleiben lokal ignoriert. Keine Dateien wurden gestaged, committed oder hochgeladen.
