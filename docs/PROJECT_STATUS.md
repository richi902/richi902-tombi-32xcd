# Projektstatus – 16. Dezember 2026

Phase 1B.3 implementiert und lokal gebaut, **Hardwareabnahme offen**.
Bericht: `reports/PHASE_1B3_REPORT.md`; Ablauf:
`docs/HARDWARE_TEST_PHASE_1B3.md`. md-cartram v0.2.0-alpha fixiert auf
`f758eb287d0a7156dfca3b956ac02b618419d95f`. Keine historischen Commitblocker,
keine Bank-4-Sperre, Ausschlussmaske 0, alle 16 Banken im Bootmodell.

R3, beide SH2, öffentlicher Park/View/CRC-/Mega-CD-Pfad und Cartridge-/CD-
Ressourcenbackend angeschlossen. Alter Tombi-Handshake entfernt. Unabhängige
normal-int-BASE erhalten. Echte BASE/CARTRAM/CDRAM-ROMs, CUE und Track in
`build/phase1b3/{synthetic,original-private}`; Maps, Budgets, SHA und
bytegleiche Wiederholungsbuilds vorhanden. Originaldaten ausschließlich lokal.

105 Hosttests grün, einschließlich ASan/UBSan; private CD im Hostmodell geprüft.
Vollständiger statischer WMD-Bestand AREA00/1 und AREA06/1, 6868/11226 Dreiecke,
71/19 Materialien; 523/249 statisch aufgelöste SPR-Frames. Dynamische SPR/WPP-
Page-/CLUT-Bindungen, Objektplatzierung und Spielablauf bleiben Phase-2-Arbeit.
Bestehende Transfermuster 12 KiB–4 MiB werden nativ von CD in drei SH2-Modi
geprüft, soweit echte Kapazität reicht. Kein automatischer Volltest beim Spielboot.

PicoDrive PAL: BASE beendet 40 Fälle. Native R3-/SH2-Proben erreicht; V1-
Kapazität 0/Fehlermaske FFFC im ungeeigneten RAM-Modell korrekt zurückgewiesen.
Kein positiver nativer Cartridge-/CD-Rendernachweis, keine Hardware-FPS/Peaks.
Nächster Schritt: synthetische CARTRAM/CDRAM auf PAL MD/32X, Mega-CD Model 2,
Mega EverDrive V1 FW7/OS9 SSF; danach private AREA00/1 und AREA06/1. NTSC-
Hardwaretests vertagt. Keine pauschale Phase-2-Hardwarefreigabe ableiten.
