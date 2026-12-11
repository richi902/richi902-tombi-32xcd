# Lizenzen und Quellen

Stand: 10.12.2026. Die Angaben sind eine technische Bestandsaufnahme der untersuchten Dateien. Rechte am Originalspiel und die Lizenz von Forschungswerkzeugen sind getrennt zu behandeln. Dieses Projekt enthält keine übernommenen Spieldateien und keinen kopierten Upstream-Renderer.

| Quelle | Geprüfte Lizenzdatei / Nachweis | Nutzbarkeit im Projekt |
|---|---|---|
| [afsenovilla/Tombi-Decomp](https://github.com/afsenovilla/Tombi-Decomp/tree/354570dd193441a81a77d1f9b83fe32743942b02) | [`LICENSE`](https://github.com/afsenovilla/Tombi-Decomp/blob/354570dd193441a81a77d1f9b83fe32743942b02/LICENSE): MIT, Copyright 2026 afsenovilla und Mitwirkende. [`THIRD_PARTY_NOTICES.md`](https://github.com/afsenovilla/Tombi-Decomp/blob/354570dd193441a81a77d1f9b83fe32743942b02/THIRD_PARTY_NOTICES.md) enthält separate Herkunftsangaben. **Gemessen.** | Hauptreferenz für Logik, Formate und Vergleichsbilder. Bei späterer Codeübernahme Lizenzhinweise und dateibezogene Drittquellen erhalten. Die MIT-Datei gewährt keine Rechte an Spielassets oder Sony-SDK. |
| [hansbonini/psx_tomba](https://github.com/hansbonini/psx_tomba/tree/a95a0de582e6fa2410ada43e1b6218f7b5870d12) | README-Badge und Text nennen MIT; am untersuchten Commit keine versionierte `LICENSE`-/`COPYING`-Datei gefunden. **Gemessen; Umfang der Lizenzgewährung unbekannt.** | Als Referenz nutzbar. Keine pauschale Lizenzfreiheit aus dem Badge ableiten. Vor einer tatsächlichen Codeübernahme die betroffenen Dateien und vorhandenen Hinweise gezielt prüfen. |
| [mstan/TombaRecomp](https://github.com/mstan/TombaRecomp/tree/f9b9ba25271726b8e4de8d6a9f04e5b334568f53) | [`LICENSE`](https://github.com/mstan/TombaRecomp/blob/f9b9ba25271726b8e4de8d6a9f04e5b334568f53/LICENSE): PolyForm Noncommercial 1.0.0. **Gemessen.** | Forschungsreferenz; nicht mit permissivem MIT-Spielcode gleichsetzen. Framework und UI sind eigene Submodule mit eigenen Lizenzen. Keine Codeübernahme in dieser Phase. |
| PSXRecomp / recomp-ui | `.gitmodules` und Gitlink-Commits in TombaRecomp; Submodule hier nicht initialisiert. **Gemessen.** | Implementierung und Lizenzdateien der fixierten Submodule wurden nicht vollständig geprüft; keine pauschale Wiederverwendungsfreigabe. |
| TombaEdit | Tombi-Decomp nennt das Projekt unter MIT als Herkunft der WMD-/SPR-/WHM-/WSS-Formatforschung. **Gemessene Upstream-Zuschreibung.** | In dieser Phase indirekte Referenz über Tombi-Decomp; eigenes Repository und Lizenz nicht unabhängig geprüft. |
| PSY-Q / Sony SDK | Primäre Drittquellenliste unterscheidet dekompilierte SDK-Funktionen und lokal zu beschaffende SDK-Header. **Gemessen.** | Für Sega durch eigene Treiber und Standardroutinen ersetzen. Nicht als mitlizenziertes Sega-SDK behandeln. |
| Lokale Originaldisc | Vom Nutzer bereitgestellt unter `original/`; durch `.gitignore` geschützt. | Nur lokale Analyse, Extraktion und Konvertierung. Originaldateien und abgeleitete Bitmaps, Audio, Modelle, Disassemblierungen und erzeugter Spielcode bleiben in ignorierten Verzeichnissen. |

Weitere prüfbare Primärquellen sind in den jeweiligen Hardware-, Audio- und Formatdokumenten verlinkt. Die [Quellcodeanalyse](SOURCE_ANALYSIS.md) erklärt Versionsunterschiede und Grenzen der überprüften Vollständigkeit; [sources.json](../reports/sources.json) enthält Commits und tatsächliche Dateibestände. Referenz-Checkouts liegen ausschließlich unter dem ignorierten `reference/`.

## Reproduzieren

```sh
git clone https://github.com/afsenovilla/Tombi-Decomp reference/Tombi-Decomp
git -C reference/Tombi-Decomp checkout 354570dd193441a81a77d1f9b83fe32743942b02
git clone https://github.com/hansbonini/psx_tomba reference/psx_tomba
git -C reference/psx_tomba checkout a95a0de582e6fa2410ada43e1b6218f7b5870d12
git clone https://github.com/mstan/TombaRecomp reference/TombaRecomp
git -C reference/TombaRecomp checkout f9b9ba25271726b8e4de8d6a9f04e5b334568f53
python3 tools/audit_sources.py
```

Vorher `.gitignore` anlegen bzw. prüfen. Für den primären Checkout ein case-sensitives Volume verwenden (`src/Rand.c` und `src/rand.c`). Shallow-Klone mit aktuellem HEAD reichen nur dann, wenn der gewünschte Commit darin vorhanden ist. Die Audit-Zähler erfassen den versionierten Git-Baum, nicht generierte Dateien und nicht initialisierte Submodule.

## Eigene Werkzeuge und Berichte

Die eigenen Analysewerkzeuge wurden neu implementiert. Formatkenntnisse und Funktionsbedeutungen sind den verlinkten Referenzen zugeschrieben; keine Spielassets wurden in den versionierbaren Projektbaum übernommen. Für die eigenen Projektquellen besteht weiterhin keine pauschale öffentliche Lizenzwahl.

Phase 1A übernimmt Startup, Controller-Assembler und Font aus [Marsdev, Commit 3318d3f](https://github.com/andwn/marsdev/tree/3318d3f39823154b24ce48bfa5d8fe6e3f6cde3f/examples/32x-skeleton), mit projektbezogenen Änderungen. MIT-Text und Copyright bleiben unter `src/boot/LICENSE.marsdev` erhalten; der Startup nennt Chilly Willy als Autor. Der Standard-32X-Initialisierungs-/Interoperabilitätsblock ist unverändert. Kein Upstream-Software-Renderer wurde übernommen. Der optionale PicoDrive-Klon bleibt vollständig unter `reference/`; seine GPL-Quellen werden nicht mit dem Ziel-ROM gelinkt.

Die neu erzeugten **synthetischen Assetinhalte** (Gittergeometrie, Farbverlauf, Checker-/Ringtextur in `tools/phase1a_assets.py::synthetic`) werden entsprechend dem Auftrag frei veröffentlichbar unter [CC0-1.0](https://creativecommons.org/publicdomain/zero/1.0/) bereitgestellt. Diese Freigabe betrifft ausschließlich diese künstlichen Inhalte. Sie umfasst keine Tombi-Ressourcen, keine Original-ROM und keine abgeleiteten privaten Bilder oder Modelle. Die synthetische Diagnose-ROM enthält zusätzlich den gesondert lizenzierten Bootcode.

Lokale Referenzklone behalten ihre eigenen Lizenzdateien und bleiben ignoriert. Diese Übersicht ersetzt keine pauschale Wiederveröffentlichungsfreigabe für fremde Programme oder Originalspielbestandteile.
