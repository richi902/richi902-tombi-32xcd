# PAL-Hardwaretest Phase 1B

Nur BASE ist derzeit gebaut. CARTRAM/CDRAM sind blockiert und nicht durch
umbenannte BASE-Dateien ersetzt. Keine Firmware-/OS-Änderung erforderlich.

1. `SH_PREFIX="$HOME/.local/opt/sh-elf/bin/sh-elf-" make phase1b` ausführen.
   Unter `build/phase1b/base` mit `shasum -a 256 -c SHA256SUMS` prüfen.
2. `TOMBI-P1B-BASE.32x` auf Mega EverDrive V1 FW7/OS9 in SSF-Modus kopieren.
   PAL MD, PAL 32X, Mega-CD Model 2 und 6-Tasten-Pad verwenden. Kaltstart,
   dann Reset testen. Boot, HUD, Controller, Single und beide Dual-Modi fotografieren.
3. Zuerst FRT qualifizieren: rohe CPU/128-Ticks über bekannte VBlank-Abstände
   erfassen und gegen unabhängige Zeitreferenz vergleichen. Bei Nullwerten,
   Sprüngen oder unplausibler Skalierung keine ms/FPS-Leistungsfreigabe erteilen.
   Diese Version besitzt noch keinen separaten automatischen Kalibrierbildschirm.
4. Mode öffnet Diagnosemenü, A ändert Einstellung, B Details, X/Z Kamera,
   Y Pause. Start führt 40 Fälle aus: fünf Lasten, je sechs gepaarte
   CPU-/ROM-/SDRAM-Texturfälle sowie Flat und Sprites. Profile rotieren nach Last.
   Zwei Warmup- und acht Messframes pro Fall. Resultate bleiben stehen;
   Links/Rechts blättert, Start verlässt. Fotos jeder relevanten Paarung erstellen.
5. Foto mit Szene, Fall, Profil, CPU, Quelle, FPS, Phasensummen, VBlank-Min/Max,
   Cachepeak und beiden Stackpeaks. Hardwarekonfiguration und ROM-SHA notieren.
   25 FPS Ziel, 20 vorläufige Untergrenze. Peaks enthalten Markierungsmarge;
   Cache-Hit/Miss und Bankwechsel sind noch nicht instrumentiert.
6. Mindestens zehn Minuten manuell verschiedene Szenen/Profile/CPU-Modi prüfen.
   Fehlercode, Kalt-/Warmstart und reproduzierbare Bedienfolge festhalten.

Nach Implementierung des sicheren Main68k-Handshakes: CARTRAM zuerst ohne CD,
dann CDRAM. Nur explizit qualifizierte Extents freigeben. Normalstart getrennt
vom expliziten destruktiven Diagnosemodus messen. Jede Diagnose sichert und
restauriert Testdaten. CRC vorher/nachher, beide SH2 cached/uncached und SDRAM,
Leases und Timeout/HOLD testen. Erst dann Transfers 12 KiB, 64/256/512 KiB,
1/2/4 MiB und größere nachgewiesene Bereiche; Ladezeit und CRC pro Größe.
Gebietswechsel mit permanenten Ressourcen und vollständiger LIFO-Freigabe prüfen.
Diese Schritte sind derzeit **nicht ausführbare Abnahmekriterien**.
