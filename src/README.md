# Zielcode

`native/` enthält den nativen C99-SH2-Renderer, ROM-/SDRAM-Backends und Diagnosebetrieb. `boot/` enthält den attribuierten Marsdev-Startup, beide Linkerskripte und den RAM-residenten 68000-Dienst. [Build](../docs/BUILD_PHASE_1A.md), [Architektur](../docs/RENDERER_ARCHITECTURE.md), [Hardwaretest](../docs/HARDWARE_TEST_PHASE_1A.md).

Keine vollständige Spiellogik. Mega-CD und Erweiterungs-RAM sind Schnittstellen, keine aktiven Hardwaretreiber. Alle Hardwareeigenschaften sind bis zum echten Test unqualifiziert.
