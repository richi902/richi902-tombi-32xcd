# Reproduzierbarer nativer Build

Voraussetzungen: Python ≥3.10, GNU make optional, **sh-elf GCC 14.2.0** mit SH2-big-endian-libgcc und Binutils 2.42; **m68k-elf GCC 16.2.0**, passendes m68k-elf-binutils. Hosttests benötigen Clang mit AddressSanitizer/UBSan oder einen kompatiblen C-Compiler. Keine PSY-Q-Bibliotheken, keine Newlib, keine ROM-Downloads.

Der SH2-Compiler ist lokal bereits unter `~/.local/opt/sh-elf/bin` installiert; der m68k-Compiler liegt im Homebrew-PATH. Für einen neuen Rechner eine bare-metal SH-ELF-Toolchain mit SH2/big-endian-Multilib installieren, beispielsweise über [Marsdev](https://github.com/andwn/marsdev). Keine systemweiten Änderungen sind für diesen Projektbuild nötig. Die genaue lokale Compilerkennung steht in `build.json`.

```sh
export SH_PREFIX="$HOME/.local/opt/sh-elf/bin/sh-elf-"
export MD_PREFIX=m68k-elf-
make phase1a-test
make phase1a
```

Ergebnis ohne Spieldaten:

```text
build/phase1a/synthetic/tombi-phase1a.32x
build/phase1a/synthetic/diagnostic.elf
build/phase1a/synthetic/md.elf
build/phase1a/synthetic/sh2.map
build/phase1a/synthetic/md.map
build/phase1a/synthetic/SHA256SUMS
build/phase1a/synthetic/build.json
build/phase1a/synthetic/assets.json
```

Originalausschnitte werden ausschließlich aus der vorhandenen lokalen Extraktion gebaut:

```sh
make phase1a-original EXTRACT=generated/disc
```

Diese ROM und **sämtliche** Dateien unter `build/phase1a/original-private/` sind geschützt: Modelle, Texturen, Asset-C-Datei, ROM, ELF und Bilder niemals veröffentlichen. Das Werkzeug prüft MAIN0 gegen SCES-01330 Rev. 0 und jede benutzte Quelldatei gegen die Phase-0-SHA-256-Metadaten. Es extrahiert die Disc nicht erneut. Ein Versionsfehler wird abgewiesen. Die RAM-Karten-Bibliothek und Mega-CD-Treiber werden nicht benötigt.

Alternative ohne Make:

```sh
python3 tools/build_phase1a.py
python3 tools/build_phase1a.py --original --disc generated/disc
python3 -m unittest discover -s tests -v
python3 tools/check_repository.py --out build/phase1a/repository-safety.json
```

Der Build verwendet sortierte Quellen, feste Optimierungsoptionen und keine Zeitstempel im ROM. Beide Linker erzeugen echte Maps und lehnen Überbelegung ab. Anschließend werden BIOS-Kopierbereich, Einstiegspunkte, Vektoren, Header, 8-KiB-Padding, ROM-Endadresse, MD-Checksumme und die 4-MiB-Grenze geprüft. Gleiche Compiler/Binutils und Quellen müssen byteidentische ROMs erzeugen. Linkermaps enthalten absolute lokale Pfade; deren Hashes sind deshalb pfadabhängig. `SHA256SUMS` gehört zum jeweiligen konkreten Build, wird nicht als universeller Buildhash versprochen.

```sh
cd build/phase1a/synthetic
shasum -a 256 -c SHA256SUMS
```

Die bare-metal-ELF-Warnung zu einem RWX-LOAD-Segment ist erwartbar: SH2-Code und Daten laufen im SDRAM ohne Betriebssystem/MMU. Das ROM bleibt schreibgeschützt. Die 68000-Assemblerwarnung über Codeattribute in `.data` stammt vom absichtlich nach Work RAM kopierten Dienst.

## Lokale Original-Geometrie gegen denselben C-Kern prüfen

```sh
mkdir -p build/phase1a/previews
clang -std=c99 -O1 -g -fsanitize=address,undefined \
  -fno-sanitize-recover=all -Isrc/native \
  tests/native/test_renderer.c src/native/renderer.c \
  src/native/resource.c src/native/diagnostic.c \
  build/phase1a/original-private/assets.c -o build/phase1a/test-original
build/phase1a/test-original build/phase1a/previews
```

PPM-Dateien bleiben privat. Der Test prüft alle sechs Szenen in allen vier Profilen, nicht Hardwaregeschwindigkeit. Er vergleicht ROM/SDRAM und simulierte getrennte Vorbereitungs-/Zeilenpfade bytegenau.

## Optionaler Emulator-Smoke-Test

PicoDrive wurde separat unter `reference/picodrive-phase1a/` bei Commit `1890c2932234c9d30f4cd3851d02228baae8f09e` gebaut. Er gehört nicht zum ROM und ist keine Buildvoraussetzung. Beispiel für den hier verwendeten macOS-ARM64-Interpreterbuild mit vorhandenem libvorbis:

```sh
git clone --recurse-submodules https://github.com/libretro/picodrive.git reference/picodrive-phase1a
git -C reference/picodrive-phase1a checkout 1890c2932234c9d30f4cd3851d02228baae8f09e
git -C reference/picodrive-phase1a submodule update --init --recursive
make -C reference/picodrive-phase1a -f Makefile.libretro platform=osx ARCH=arm64 \
  PLATFORM_TREMOR=0 \
  LDFLAGS='-dynamiclib -L/opt/homebrew/lib -lvorbisfile -lvorbis -logg -lz -lm -flto' -j4
clang -O2 -Ireference/picodrive-phase1a/platform/libretro/libretro-common/include \
  tools/phase1a_smoke.c reference/picodrive-phase1a/picodrive_libretro.dylib \
  -o build/phase1a/smoke
DYLD_LIBRARY_PATH="$PWD/reference/picodrive-phase1a" \
  build/phase1a/smoke build/phase1a/synthetic/tombi-phase1a.32x \
  1000 build/phase1a/synthetic/smoke
```

Der Harness speichert PPM und SDRAM nur lokal. `SMOKE_INPUT='500:2,650:5,800:5,950:5,1100:5,1250:1,1400:2'` öffnet das Menü, wählt SH2-Modus 1 und schließt es. Zahlen sind Videoframe:libretro-Tasten-ID; Eingaben werden 60 Videoframes gehalten. Der hier verwendete PicoDrive emuliert den SH2-FRT nicht; seine Null-Timerwerte dürfen nicht als Hardwareergebnis oder Leistungsnachweis erscheinen.
