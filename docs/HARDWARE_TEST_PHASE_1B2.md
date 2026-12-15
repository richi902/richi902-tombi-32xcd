# Phase 1B.2 – PAL-Prüfplan (noch nicht ausgeführt)

Nur `TOMBI-P1B2-BASE.32x` existiert aktuell. Es testet ROM/SDRAM und den
normal-int-Main68k-Dienst, keine RAM-/CD-Integration. Kein Hardware-PASS behauptet.

1. `SH_PREFIX=/Users/richardbernt/.local/opt/sh-elf/bin/sh-elf- make phase1b2`
   (oder eigenen Compilerprefix setzen), danach SHA256SUMS im base-Verzeichnis prüfen.
2. PAL Mega Drive, PAL 32X, Mega-CD Model 2, Mega EverDrive V1 FW7/OS9 in SSF,
   6-Tasten-Pad: BASE kalt starten. Bestehende Phase-1B-Anleitung für 40 Fälle,
   50-Hz-Erkennung, Bildvergleich, Stackpeaks und Ergebnisnavigation verwenden.
3. Controller und Textausgabe besonders prüfen: Assemblyargument wurde von
   mshort auf normal-int umgestellt. Absturz/fehlender Boot ist FAIL, nicht PASS.
4. Kein NTSC-Hardwaretest. BASE benötigt keine freigegebenen Cartridge-RAM-Bänke.

## Vor Freigabe weiterer ROMs

Native Park-/Purge-Worker, DMA-Drain und Cache-through-Mailbox implementieren.
Bei fehlendem ACK dauerhaft HOLD; Bus nicht zwangsweise zurücknehmen. Alle
buskritischen Routinen/Konstanten/IRQ-Ziele/Stacks/Puffer in RAM per Map prüfen.
Genaue historische Extentadressen und Startupquellen beschaffen, dokumentieren;
Bank 4 ausdrücklich weiter sperren. Schneller Normalstart und separate sichernde,
restaurierende Volldiagnose dürfen nicht vermischt werden.

Echte CARTRAM/CDRAM-ROMs müssen Phase, Boot, beide Park- und Purge-ACKs, Lease,
Bank, qualifizierte Bytes, Transferbytes, CRC, Fehlercode und PASS/FAIL/HOLD zeigen.
Fehlende Qualifikation muss sichtbar HOLD liefern. ROM/SDRAM/direct lease/cache/CD
mit identischen Daten und Bild-CRC vergleichen. Fehlendes Medium, CRC-Fehler,
fehlende ACKs und wiederholte Gebietswechsel mit vollständiger Freigabe prüfen.
Originalmedien und Vergleichsbilder ausschließlich privat ablegen. Ergebnisse mit
ROM-/Medienhash, Aufbau, Kalt-/Warmstart und Fotos protokollieren.
