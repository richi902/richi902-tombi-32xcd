# Umsetzungsfahrplan und Entscheidungstore

Stand: 10.12.2026. Noch kein vollständiger Renderer, kein Sega-Spielcode und keine gestartete Phase 1. Schritte und Aufwände sind **geschätzt**, solange kein konkreter Aufwand gemessen wurde.

## Phase 0: vorhandene Ergebnisse

Quellen sind auf Commits fixiert und hinsichtlich tatsächlichem Bestand, Revision und Lizenzhinweisen geprüft. Disc-Identität, Prüfsummen, 20 Gebietsverzeichnisse, 816 GAM-Container, Loader, bekannte Modell-/Sprite-/Kollisions-/Bildcontainer, Audio-Header und begrenzte Übergangstabellen sind reproduzierbar erfasst. Vier Renderingansätze und beide Bootarchitekturen sind verglichen. Getrennte Kapazitätsmodelle und durchschnittliche/maximale statische Ressourcenbestände liegen vor. Einzelheiten und Abnahmestand: [PHASE_0_REPORT.md](../reports/PHASE_0_REPORT.md).

## Noch offene Phase-0-Nachweise

1. **Unabhängige Rev.-0-Referenz:** case-sensitiven Checkout und versionsgebundene Buildumgebung aufsetzen, MAIN und alle benötigten Overlays unabhängig bytevergleichen. Native Referenz auf macOS ARM64 über die dokumentierte wasm2c-Route oder eine geeignete isolierte Buildumgebung bauen. Keine Upstream-Prozentzahl als eigenen Bytevergleich ausgeben.
2. **Laufzeit-Ressourcenbelegung:** Loader, Allocator, Stack und Objektpools des Referenzlaufs instrumentieren. Alle Abschnitte über echte Übergänge betreten; leere Gruppen mit geerbten Ressourcen und Welt-/Eventvarianten einschließen. Permanent, temporär, Peak und gleichzeitige Audio-/Animationsdaten getrennt messen. Ohne diese Traces bleibt das echte Worst-Case-Arbeitsset unbekannt.
3. **Kamera-/Event-/Übergangsabdeckung:** die 322 erfassten Destinationstabellen mit Aufrufern und Sonderhandlern verbinden. Den Kandidaten AREA18/0→AREA01/5 (außerhalb statischer Loaderabschnitte) prüfen; AREA13/1 und AREA15 gesondert auflösen. Animationsskripte/Objektinitialisierung und dynamische CLUT-/Page-Bindung erfassen.
4. **Konvertierungsgrenzen festlegen:** pro Kamerasegment konservative Sichtzellen, Textur-/Palettenqualität und Animationsteilmenge definieren. Für AREA06/1, AREA09/2, AREA05/1 und AREA00/1–3 separate Ressourcenextreme verwenden. Keine vorhandene Dateisumme als Runtime-Peak ausgeben.
5. **Konkretes Zielprofil erfassen:** PAL-Mega-Drive/32X/Mega-CD-Modell, BIOS und vorhandenes EverDrive-Modell/Firmware. Zulässige Start- und Transferwege in einem minimalen technischen Nachweis prüfen. Das ist noch keine vollständige Spielportierung.

Diese Schritte werden nicht als bereits erledigt geführt. Ein vollständiger Zielrenderer ist für die statische Analyse nicht erforderlich; eine verbindliche Leistungs-/Arbeitssetentscheidung verlangt zusätzliche Messungen.

## Entscheidung vor Phase 1

**Empfohlener Versuchskandidat (geschätzt):** ≤4-MiB-Modul mit echtem Mega-CD, 8-bpp-32X-Ausgabe, vorberechnete statische Sichtbarkeit/Geometrie (B), C/D nur dort ergänzen, wo Kamera und Verdeckung es erlauben. Reine 32XCD muss mit denselben Daten und Qualitätsgrenzen gegengetestet werden. Beide 68000-Aufteilungen bleiben Kandidaten; SH2-Renderingpriorität ist Ziel, kein bereits gemessener Gewinn.

Freigabe erfordert einen explizit dokumentierten Beschluss zu Auflösung/Farbmodus, Arbeitssetgrenzen je Pool, 50-Hz-Simulation, Audio-/Disc-Konflikten, Save-Umfang, CPU-Zuordnung und verbleibenden Qualitätsrisiken. Die bestehenden Schätzbudgets sind ein Prüfrahmen; insbesondere CD-only-Stressüberläufe sind keine architektonische Unmöglichkeitsbehauptung.

## Phase 1 nach Auswertung

Ein begrenzter Technikversuch mit reproduzierbaren Traces, kein Spielvollport: PAL-Boot und beide Startvarianten; Word-RAM/FIFO/ROM-Durchsatz unter Last; gezielte Primitive/Textur-/Blendbenchmarks; 50-Hz-Logikaufteilung; eine konvertierte Sichtzelle aus jedem identifizierten Extremfall; PCM/CDDA- und Backup-BIOS-Nachweise. Gleiche Eingaben und Bildausschnitte für A–D und H/C verwenden. Quell-/Datenhashes, Linkermaps, RAM-Highwater und Frameperzentile protokollieren.

**Abbruch-/Änderungskriterien:** Überschreitung eines einzelnen RAM-Pools, nicht beherrschbare Kamerafehler, verändertes Logiktempo, wiederkehrende Audio-Unterläufe, fehlende Flashmodul-Kompatibilität oder schlechteste Framezeiten oberhalb des vereinbarten Mindestziels. Dann Datenlayout, Aufteilung oder Grafikqualität gezielt ändern und die betroffenen Nachweise wiederholen.

25 FPS bedeutet nominal ein Bild je zwei 50-Hz-VBlanks. 20 FPS benötigt ein ungleichmäßiges 2/3-VBlank-Muster; Darstellungspacing und 50-Hz-Logik sind getrennt zu beurteilen. Eine Durchschnitts-FPS-Zahl allein erfüllt das Leistungsziel nicht.

## Spätere Phasen

Nach erfolgreichem Technikversuch: versionsgebundener Logikkern und Konverter; anschließend alle Gebiete/Events/Sprachen; zuletzt Audio-/Save-/Langzeittests und Hardwarematrix. Jede Erweiterung wird gegen den unveränderten PAL-Referenztrace geprüft. Kein geplanter Schritt ist hier als abgeschlossen markiert.
