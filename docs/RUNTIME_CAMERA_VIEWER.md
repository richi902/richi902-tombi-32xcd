# Beobachtete Kamera-Scrollkoordinaten – Phase 0B

`tools/runtime_camera_viewer.py` verbindet die HLE-Trace-Datei mit den ausgewählten Offline-Geometrieviewern, **ohne Scrollkoordinaten als Weltkamera auf WMD-Geometrie zu projizieren**. Der obere Plot zeigt drei beobachtete Scrollachsen über die geordnete Samplefolge; die DrawOTag-Tabellenzähler der Quelle wird am Cursor angezeigt. Der darunter separat aufrufbare Geometrieviewer bleibt eine synthetische Sichtzellendiagnose und ist nicht mit der beobachteten Scrollfolge synchronisiert.

## Quellengestützte Interpretation

Untersucht ist der fixierte Referenzstand `354570dd193441a81a77d1f9b83fe32743942b02`:

- `include/tomba/camera.h`: `CameraScroll.pos` beginnt bei Byteoffset `0x08`, hat drei `int`-Wörter und entspricht `camera_scroll_raw_words[2:5]`.
- `src/initSectionCamera.c`: `targetX` und `targetZ` zeigen abhängig von Flagbit 0 an `0x1F8001C8` auf vertauschte Positionen im Scratchpad; Quellkoordinaten werden durch `<<16` in Festkomma überführt.
- `src/computeCameraMatrix.c`: `pos.x = *targetX - 0xA00000`, `pos.y = VIEW_CAMERA.pos.y + 0x800000` im PAL-Zweig und `pos.z = *targetZ`. Eine getrennte Rotation und Translation der `VIEW_CAMERA` erzeugt die eigentliche Ansicht.

**Berechnet:** Die drei `pos`-Wörter lassen sich eindeutig als vorzeichenbehaftetes 16.16 dekodieren: unsigned32-Bitmuster zuerst nach signed32 umdeuten und durch 65.536 teilen. Die daraus gewonnenen Werte sind Scrollsteuerkoordinaten in Quellenkoordinateneinheiten. **Unbekannt:** eine vollständige Zuordnung zum Weltkamera-Auge und den tatsächlichen Kamerafrusta. Die vorhandene Trace enthält keine vollständige `VIEW_CAMERA`-Matrix-/Offsetsaufnahme; diese Lücke wird durch keine angenommene Welttransformation ersetzt.

Deshalb erfolgt weder Clamping an Sichtzellen noch eine Zuweisung zur nächstgelegenen Zelle. `outside_cells_count` ist ausdrücklich `null`: Ein Vergleich verschiedener, nicht sicher zugeordneter Koordinatenräume wäre keine gültige Sichtzellenprüfung.

## Reproduktion

```sh
python3 tools/runtime_camera_viewer.py \
  --trace generated/phase0b/runtime/trace.jsonl \
  --geometry /Volumes/Privat/Projects/tombi-phase0b-private/geometry-v2 \
  --output /Volumes/Privat/Projects/tombi-phase0b-private/viewer-runtime-v3 \
  --reference reference/Tombi-Decomp \
  --report reports/runtime/camera_viewer.json
```

Das Ausgabeverzeichnis muss neu sein und außerhalb des Git-Repositories liegen. Originale Konverterdateien und deren Manifest werden nicht verändert. Jede Folge erhält einen privaten `viewer.json`-Payload, den Scrollplot und eine separat aufrufbare Geometrieansicht. Auch Folgen ohne ausgewählten Geometrie-Payload werden geplottet; ihre fehlende Geometrieansicht ist ausdrücklich markiert. Der JSON-Bericht im Repository enthält ausschließlich Metadaten, Zähler und SHA-256-Hashes, keine Koordinatenfolgen.

Nur DrawOTag-Tabellensamples mit bestätigtem `gameplay_running=true` und erkannten Klassen für normale Eingaben oder künstliche Debug-Auswahl werden exportiert. `normal_new_game_input`, `normal_gameplay_input` und `normal_input_only` werden als normale Eingabefolgen klassifiziert; `artificial_debug_select` bleibt eine separate künstliche Testklasse. Der originale Klassenname und das Szenario bleiben erhalten. Die Folgen werden an Klassen-, Szenario-, Gebiets-/Abschnittswechseln, unbestätigtem Gameplay oder zurückgesetzten Tabellenzählern getrennt. Beobachtungen aus einem nachgeladenen Snapshot werden daher nicht zu einem durchgehenden Spielweg verbunden. Unvollständige JSON-Zeilen werden zurückgewiesen.

Tests: `python3 -m unittest discover -s tests -p test_runtime_camera_viewer.py -v`. Abgedeckt sind signed32-/16.16-Grenzen, Bruchteile, Klassen-/Lade-/Snapshottrennung, fehlende Geometrie, unveränderte Konvertereingaben, nicht angewandte Welt-/Zellenzuordnung und Schutz privater Ausgabepfade.

Dies sind Beobachtungen einer HLE-Referenzausführung. Der Plot beweist weder einen PS1-Hardwarekamerapfad noch Frusta, vollständige Spielabdeckung oder Zielhardwareleistung.

Die historische rohe Trace verwendet `event="frame"` und den Schlüssel `frame`; laut `Machine.draw_packets` steigt dieser Zähler einmal pro `DrawOTag`-Tabellenübergabe. Er bezeichnet **keine echten Videoframes** und erlaubt keine Ableitung einer Samplingrate. Der Adapter benennt ihn im privaten Payload und Bericht als `table_counter` beziehungsweise `first_table_counter`/`last_table_counter`; die Rohtrace bleibt unverändert.
