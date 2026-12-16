# Zielcode

`native/` enthält den gemeinsamen C99-SH2-Renderer und die geprüften linearen
Ressourcen- und View-Schnittstellen. `boot/` bleibt der eigenständige
BASE-Startup/Main68k-Dienst. `cartram/integration.*` adaptiert die öffentliche
md-cartram-v0.2-Boot-/CRC-API ohne eigene Banksperren.

`phase1b3/` enthält den normal-int-Main68k-Dienst, den dualen SDRAM-Worker,
TSC3-Decoder, Linkerlayouts, Work-RAM-Faultpfad und den einen nativen COMM-
Transport auf Basis der fixierten Bibliotheksreferenz. Native Mega-CD- und
Cartridge-RAM-Backends sind angeschlossen und gebaut; Hardwarebefunde fehlen.
BASE und CARTRAM/CDRAM werden als getrennte Images und Protokollbesitzer gebaut.

[Integration](../docs/CARTRAM_INTEGRATION.md),
[Build/Hardwaretest](../docs/HARDWARE_TEST_PHASE_1B3.md),
[Bericht](../reports/PHASE_1B3_REPORT.md). Keine vollständige Spiellogik.
