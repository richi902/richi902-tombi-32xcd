# Hardwaretest Phase 1B.3

Stand: 16.12.2026. **Noch keine tatsächlichen Hardwarebefunde.**
Primär: PAL Mega Drive, PAL 32X, Mega-CD Model 2, Mega EverDrive V1 FW7/OS9,
SSF-Modus. NTSC bleibt im Code berücksichtigt; NTSC-Hardwaretests sind vertagt.

## Lokale Eingaben und Builds

GNU m68k-elf und sh-elf, Python 3, für Hosttests Clang mit ASan/UBSan.
`SH_PREFIX` und `MD_PREFIX` dürfen absolute Toolpräfixe sein. Standard für SH2:
`$HOME/.local/opt/sh-elf/bin/sh-elf-`. Keine gemischten normal-int-/mshort-Objekte.

Die unveränderten 1040 SEGA-Security-Bytes sind eine lokale Build-Eingabe.
Ein eigenes kompatibles 32X-ROM oder eine bereits extrahierte Security-Datei wird
über `SECURITY` angegeben; der Builder prüft den SHA-256 der extrahierten Bytes.
Keine Security-Bytes und keine Originalressourcen veröffentlichen.

```sh
python3 tools/prepare_cartram.py
make phase1b3 SECURITY=/lokaler/pfad/own.32x
make phase1b3-original SECURITY=/lokaler/pfad/own.32x EXTRACT=generated/disc
make phase1b3-test
make phase1b3-private-test
make phase1b3-check
make phase1b3-repro SECURITY=/lokaler/pfad/own.32x
```

Ein vorhandener Dependency-Checkout muss sauber und auf dem Lock-Commit stehen.
Nach Aufbewahrung eigener Änderungen gegebenenfalls explizit umstellen:

```sh
git -C reference/md-cartram fetch origin tag v0.2.0-alpha
git -C reference/md-cartram checkout --detach f758eb287d0a7156dfca3b956ac02b618419d95f
```

Originaldaten benötigen die unveränderte lokale Phase-0-Extraktion von
SCES-01330 Rev.0 sowie die vorhandenen Ressourcenmanifeste. Es erfolgt keine
neue komplette Disc-Analyse. Identität und Dateihashes werden geprüft.

Ausgabe jeweils in `build/phase1b3/{synthetic,original-private}/`:

- `TOMBI-P1B3-BASE.32x`: unabhängiger normal-int-Renderer, automatischer Benchmark.
- `TOMBI-P1B3-CARTRAM.32x`: R3, beide SH2, ROM/RAM-Vergleiche, ohne CD-Init.
- `TOMBI-P1B3-CDRAM.32x`: zusätzlich nativer Mega-CD-Ladepfad.
- `TOMBI-P1B3-DATA.CUE` und `TOMBI-P1B3-DATA.bin`: Mode-1/2048, ISO9660.
- `SHA256SUMS`, `build.json`, `assets.json`, Main-/SH2-/Sub-Linkermaps und ELFs.

CUE und Track müssen aus demselben Ausgabeverzeichnis stammen. Die private CD
enthält zusätzlich AREA00/1, AREA06/1 und die statisch auflösbaren SPR-Banken.
Sie darf nur lokal bleiben. Die BASE-Dateien sind in beiden Sets synthetisch.

## Testfolge auf PAL

1. Prüfsummen mit `shasum -a 256 -c SHA256SUMS` im jeweiligen Ausgabeordner prüfen.
2. Synthetische BASE booten. Der 40-Fälle-Benchmark startet selbst und endet im
   blätterbaren Ergebnisbildschirm. Bild, Steuerung und beide SH2 prüfen.
3. Synthetische CARTRAM booten. Startfolge muss R3-RAM-Kopie, M_OK/S_OK,
   beide Image-CRCs und beide privaten SDRAM-Restore-Proben passieren.
4. Zunächst ohne A booten. Der Bootadapter liest kurze Stichproben über alle
   16 Banken, reserviert die tatsächlich geladenen 1 MiB inklusive Padding und
   verwendet Ausschlussmaske 0. `INITIALIZED BYTES` und `FAILED BANK MASK`
   protokollieren. `00700000` ist das mögliche Maximum, kein zugesicherter Befund.
5. Automatisch laufen ROM, SDRAM-Stream, CART DIRECT und CART SDRAM CACHE mit je
   drei Frames derselben Szene. Alle Framebuffer-CRCs müssen identisch sein;
   beide Worker müssen die vollständige Dreieckszahl melden. Bei Erfolg:
   `PASS / AUTO COMPLETE`, Phase `FF`, Status 0. Links/rechts blättert Modi,
   oben/unten Gebiete. Diese Bedienung ändert keine Mapperzustände mehr.
6. Optional erneut booten und A bis zur Kapazitätsprüfung halten. Vor Ressourcen
   prüft `mc_span_test` restaurierend Bank 2 Offset `$7F000..$7FFFF` und Bank 8
   `$00000..$00FFF`, sofern die Kurzprüfung sie initialisiert hat. Erwartet:
   `RESTORED BYTES=00002000`, `RESTORE SLICES MASK=3`. Bit 0/1 bezeichnet den
   ersten/zweiten Bereich; fehlende Bits bedeuten **nicht getestet**. Kein
   vollständiger Speichertest wird automatisch ausgeführt.
7. Passende synthetische Daten-CD einlegen, CDRAM booten. Vor den Szenen lädt
   Phase `0A` die bisherigen Muster mit 12 KiB, 64 KiB, 256 KiB, 512 KiB,
   1 MiB, 2 MiB und 4 MiB (IDs 200–206). Main prüft die gespeicherte CRC;
   beide SH2 prüfen zusätzlich uncached, cached und über SDRAM-Kopie, jeweils
   über alle Views. Große Transfers können deutlich länger als der Bootscan
   dauern. `CD FIXTURE PASS / SKIP` enthält oben die PASS-, unten die SKIP-
   Maske. Für einen vollständigen Lauf: `007F0000`. Nicht passende Kapazität
   wird als SKIP erfasst und ist kein bestandenes Großtransferergebnis.
   Der zusätzliche Modus
   MEGA-CD CART muss dieselbe sichtbare Szene und denselben Framebuffer-CRC
   liefern. Der Dienst liest den tatsächlichen Disc-Index, lädt über zwei
   Word-RAM-Slots und Main-Staging, prüft gespeicherte CRC und räumt auf.
8. Erst danach das private Set verwenden: ID 2 synthetisch, ID 3 AREA00/1,
   ID 4 AREA06/1. Die vollständige konvertierte statische Geometrie muss
   verarbeitet werden: 1000 / 6868 / 11226 Dreiecke pro Worker und Frame.
   Nach den CD-Gebieten erscheinen bis zu acht SPR-Vorschaubilder. Alle statisch
   aufgelösten Frames sind in der jeweiligen Cartridge-RAM-Ressource geladen;
   Vorschau und Spielfigurenplatzierung sind unterschiedliche Dinge.
9. Mehrere Kaltstarts und Gebietsfolgen durchführen. Permanente Palette bleibt
   über Gebietswechsel erhalten und wird erneut per CRC geprüft. Spans werden
   ausschließlich in LIFO-Reihenfolge freigegeben.

## Messwerte und Interpretation

Alle nativen Zahlen werden hexadezimal angezeigt. FRT zählt SH2-CPU/128.
FPS×100 und Mikrosekunden sind aus nominell 22.801.467 Hz PAL bzw. 23.011.360 Hz NTSC
berechnet; Roh-Ticks sind die maßgebliche Beobachtung. Die regionalen
Taktraten folgen dem [SEGA 32X Hardware Manual](https://consolemods.org/wiki/images/e/e9/32X_Hardware_Manual_1994_Sega_text.pdf#page=54). Framezeiten schließen
Bankdienste, Framebuffer-CRC und Präsentation ein. `CPU DRAW SUM FRT` zählt
Transformieren/Rastern beider CPUs zusammen und ist keine Wandzeit.
`LOAD FRT TICKS` umfasst Transfer, Schreiben, gespeicherte CRC und Abschluss.
CD-Medien-/Word-RAM-/Write-/Verify-Ticks stehen zusätzlich in `load_report`
(CD-Stopwatch-Einheiten, 30,72 µs; nicht mit FRT addieren).

`BANK CHANGES / LEASES`: obere 16 Bit tatsächliche Auswahländerungen über die
öffentlichen Backend-/Identity-Aufrufe, untere 16 Bit Views; jeweils über drei
Renderframes, ohne Prefix-Upload. `LOAD BANK CHANGES` betrifft das Laden.
Boot-Stichproben werden nicht als Renderbankwechsel gezählt. Innerhalb eines
Rasterauftrags findet kein Bankwechsel statt.

Cache: 8×2048 Byte je SH2, zusammen 32 KiB, plus gemeinsamer Textur-/Metadaten-
Arbeitscache bis 64 KiB. `STREAM CACHE BYTES` zählt kopierte Bytes beider CPUs
im letzten Frame; `CACHE HITS / MISSES` enthält Hits oben, Misses unten.
Schlüssel sind logische Ressourcenoffsets, keine wiederverwendeten Mapperzeiger.
Cache wird vor dem ersten Frame eines neuen Modus/Ressourcenbestands verworfen.
Der vollständige sequentielle Durchlauf kann den kleinen Cache überlaufen und
null Hits liefern. Kein Geschwindigkeitsgewinn wird vorab behauptet.

SDRAM STREAM ist ein begrenzter Blockpfad, keine vollständige SDRAM-Kopie eines
Gebiets. Texturen liegen in allen Modi im gemeinsamen SDRAM-Arbeitscache.
CART DIRECT/MEGA-CD CART lesen Geometrie während gültiger Views direkt. Die
Originalszene verwendet einen festen Kameraausschnitt auf das gesamte Gebiet,
globale Tiefenreihenfolge und die bisherigen 32×32/RGB332-Grafikprofile.
Originale Vertexpositionen bleiben erhalten, Quads werden trianguliert.
Animation, Laufzeit-CLUT-/Page-Umschaltungen, WPP und Objektplatzierung folgen
in der Spielportierung. Fehlende Spritequellen werden nicht geraten.

## Fehlerfälle

- `FAIL / TERMINAL`: Werte und Phase fotografieren, insbesondere CD-Fehler und
  Cleanup. Keine Ableitung eines Hardware-PASS aus erfolgreichem Linken.
- `HOLD / RESET REQUIRED`: COMM-, Bus-, Cache-ACK- oder Restorezustand unklar.
  Nicht weiterarbeiten und keinen erzwungenen Buswechsel versuchen. Kaltstart.
- Frühe R3-/BIOS-/Imagefehler haben eigene Bootbildschirme. Unerwartete
  Exceptions/IRQs enden im Work-RAM-Fallback mit rotem Hintergrund und
  Bootfehler `$E1B3` an `$FF0414`.
- Fehlende/mehrdeutige Bankstichproben verkleinern die tatsächlich initialisierte
  Kapazität. 0 Byte darf nicht zu Ersatzfreigaben oder individuellen Banksperren
  führen. Bei unbekannter Hardware BASE verwenden.

## Ergebnisvorlage

| Art | Build/SHA | Gerät/Region | ID/Modus | Status/Phase | Kapazität/Maske | FPS×100 / FRT min–max | Lade-FRT | Bankänderungen/Views | Cache Hit/Miss/Bytes | Bild/CRC |
|---|---|---|---|---|---|---|---|---|---|---|
| Hardware | offen | PAL, oben genannte Kombination | offen | offen | offen | offen | offen | offen | offen | offen |

Hosttests, Emulatorbeobachtungen und echte Hardwarezeilen immer getrennt halten.
PicoDrive erreicht die native Diagnose, lehnt im derzeitigen Core jedoch alle
freien V1-Banken ab. Dieser erwartete Negativtest beweist weder Cartridge-RAM-
Rendering noch Mega-CD-Laden auf Hardware.
