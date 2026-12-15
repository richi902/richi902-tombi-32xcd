# Phase 1B.2 – Teilimplementierung, keine Abnahme

15.12.2026. Keine Emulator- oder Hardwareergebnisse. Keine Spielportierung.

## Änderungen und Hostnachweise

- Opt-in `--normal-int` im nativen Build: Main68k-C und Link verwenden dasselbe
  32-Bit-int-ABI. Compile-Time-Prüfung erzwingt `sizeof(int)==4`. Controlleradapter
  liest das explizite uint32_t-Argument bei SP+4 statt das alte Byte bei SP+5.
  Rückgabe bleibt uint16_t in D0; Assembly verändert nur das gesicherte untere
  Wort von D2. Legacy `-mshort` bleibt als eigener Build erhalten.
- `src/cartram/handshake.*`: transportunabhängiger Controller mit separaten
  Park-/Purge-ACKs beider CPUs, Epochenschutz, Timerüberlauf und terminalem HOLD.
  Transfercallback erst nach beiden Park-ACKs, RUN erst nach beiden Purge-ACKs.
  Fehler/Timeout rufen keinen erzwungenen Bus-Reclaim auf. 16-Byte-Mailbox,
  ausschließlich uint16_t-Felder, fest geprüfte Offsets; beide Targets Big Endian.
- ASan/UBSan-Hosttest prüft fehlende ACKs, doppelte Transferanforderung, verspätete
  ACKs nach HOLD, Timer-/Epochenumbruch und Transferfehler. Gesamtsuite: 101 Tests PASS.
- Projekt-Bootadapter sperrt Bank 4 in Kandidaten, Berechtigungsmaske und Extents
  vor jeder Geräteänderung; Hosttest prüft die Sperre. Keine Kapazität freigegeben.
- Tatsächlich gebaut: `build/phase1b2/base/TOMBI-P1B2-BASE.32x`, 57.344 Byte.
  SHA-256: `8f69a6c93434d593348dd3472e63c9cf989745dd30eee014f6de413259b94606`.
  Wiederholter Build identisch. ELF, echte Maps, Buildbudget und SHA256SUMS liegen
  daneben. Main-Service main/read_joypad liegen in Work RAM; kein neuer Mappercode.

## Konkrete offene Abschlusskriterien

Der normal-int-BASE-Dienst ist gebaut, aber noch kein angeschlossener md-cartram-
Dienst. Der Protokollcontroller ist **kein nativer SH2-Handshake**: Cache-through-
Transport, geordnete Veröffentlichung, DMA-Drain, Parkloops in beiden Workern,
Cachepurge und Buscallbacks fehlen. Mailboxfelder allein sind keine Speicherbarriere.
Ein Anschluss ohne diese Schritte wäre unsicher. Keine aktiven RAM-/CD-Backends,
keine direkten Leases im Renderer, keine CD-Pump-/Cleanup-Schleife oder RAM-Arena-
Lebenszyklen implementiert. Die bestehenden ROM-/SDRAM-Renderpfade bleiben nutzbar.

Upstream HEAD wurde geprüft: unverändert `3e3560d501ce0df8450230ab75201c52b1a39baf`.
`COMPATIBILITY.md` nennt CT5 `3fa1ef2bb5e4211fee65d6fb465e773237031106` als historischen
Nachweis für 12 KiB in Banken 2/4/8, ohne genaue Extentadressen. Der Versuch,
dieses Objekt vom öffentlichen Remote abzurufen, scheitert mit `not our ref`.
CT1B-Startup liegt im gepinnten Checkout nicht vor. Kein nachgewiesener Ersatz-
Startup wurde deshalb übernommen. Benötigt werden diese Quellen und die genauen
freigegebenen Bereiche in Bank 2/8; Bank 4 bleibt unabhängig davon gesperrt.
Dies blockiert Hardwareaktivierung, nicht die weitere Softwareentwicklung.
7 MiB bleibt ausschließlich Modellziel, freigegebene Kapazität hier 0 Byte.

CARTRAM/CDRAM-ROMs wurden **nicht** gebaut. Keine bloßen BASE-Kopien unter diesen
Namen. Keine automatischen Ergebnisbildschirme für inaktive Backends. Die BASE
behält ihre bestehende 40-Fälle-Suite und Ergebnisnavigation. Kein optischer oder
originalbasierter Lade-/Bildvergleich, keine Transfer-/Leasezeitmessung. Das
synthetische P1B-MCR1-Medium existiert weiter; neue originale Medien wurden nicht
erzeugt, da derselbe native Ladepfad noch fehlt. Restaurierende Diagnose fehlt.

Nächste Implementierung: RAM-residenten normal-int-Dienst inklusive sämtlicher
Library-Callees/Konstanten/Submodul und Stack gegen Linkermap begrenzen; oben
beschriebene Worker/Transportcallbacks anschließen; erst dann qualifizierte Extents
über Boot-/Arena-/View-API aktivieren. CD: Submodul-CRC, Mode1 init/bind, Index,
Resource-Load mit gespeicherten-Bytes-CRC und Cleanupstatus, regelmäßiges Pump,
LIFO-Gebietsfreigabe. Danach echte CARTRAM/CDRAM-Diagnosebuilds und Medienvergleich.

Datenhygiene: erneuter Audit `build/phase1b2/repository-safety.json`.
Aktueller Audit: PASS, 305 erreichbare Objekte, keine erkannten Verstöße.
Der frühere Bericht über private Checkpoint-Refs wird damit nicht als aktueller
Befund übernommen. Keine Historie verändert, keine Veröffentlichung und keine
Remote-Inhalte geprüft. Neue Artefakte liegen im ignorierten build/.
