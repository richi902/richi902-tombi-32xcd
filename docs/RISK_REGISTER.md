# Risikoregister

Stand: 10.12.2026. Priorität und Auswirkung sind **geschätzt**. Zahlen tragen ihre eigene Nachweisart; keine Eintrittswahrscheinlichkeit wurde gemessen. „Offen“ bezeichnet einen fehlenden Nachweis und keinen beobachteten Fehler des Originalspiels.

| ID | Priorität | Beobachtung / Nachweisart | Auswirkung | Nächster entscheidender Nachweis |
|---|---|---|---|---|
| R01 | kritisch | AREA06/1: 327.132 B WMD, 6.910 gespeicherte Polygone (**gemessen/berechnet**); Zielgeometrie 40 KiB (**geschätzt**) | Sichtzellen/Indexierung/Vereinfachung müssen den aktiven Bestand begrenzen; ganzer Block übersteigt allein SDRAM | Konverterstatistik für alle Kamerasegmente; höchstes gleichzeitig aktives Geometrie-/Texturset |
| R02 | kritisch | Native GPU-Referenz hält 1 MiB VRAM-Abbild (**berechnet**); 32X SDRAM 256 KiB | Software-GPU ist funktionale Referenz, kein direkt passender Renderer | Neuer Speicherplan ohne PS1-Voll-VRAM, Linkermap und Cache-Arbeitsset |
| R03 | kritisch | SH2-Pixelkosten/Overdraw und Transferkonkurrenz **unbekannt** | 25 FPS/20 FPS nicht zusagbar | Gleiche PAL-Traces A–D, echte Raster-/Buskosten, schlechteste Framezeiten |
| R04 | hoch | 320×224×16 bpp + Zeilentabelle = 143.872 B pro Bank (**berechnet**), Kapazität 131.072 B | Volle Zielauflösung benötigt 8 bpp oder anderes Bildlayout | Paletten-/Transparenzvergleich an Geometrie-, Licht- und Figurenspitzen |
| R05 | kritisch | Reale Lebenszeiten, Heap, Objektpools, Stackpeaks **unbekannt**; Basis+Abschnitt-Slices bis 1.065.088 B (**berechnet**) | Statische Ladebestände ergeben keinen belastbaren Laufzeit-Worst-Case | Rev.-0-Lader-/Allocatortrace einschließlich Geschwisterraum-Vererbung und transienter Puffer |
| R06 | hoch | Logik auf 68000, CD-Laden und PCM teilen Zeit; Kosten **unbekannt** | Rendering-Freiraum kann durch Nachrichten/Audio erkauft und wieder verloren werden | Zwei CPU-Aufteilungen mit 50-Hz-Logik messen; keine Vollsimulation pro Nachricht duplizieren |
| R07 | hoch | ROM-/VDP-/Word-RAM-/FIFO-DMA haben verschiedene Regeln (**quellenbasiert gemessen**) | Buswartezeiten, Cachefehler und Deadlocks | Boot-/Durchsatztest mit Rendering, Audio und Eigentümerwechseln zugleich |
| R08 | hoch | Exaktes älteres EverDrive-Modell/Firmware **unbekannt** | ≤4 MiB allein beweist weder 32X- noch Mode-1-Kompatibilität | Modell erfassen, PAL-Boot/ROM-Zugriff/CD-Initialisierung testen |
| R09 | hoch | 52 WVD/83 Banken; größte Bank 205.632 B ADPCM (**gemessen**); PCM nur 64 KiB | Originalbank passt nicht roh; 24→8 Stimmen begrenzt Gleichzeitigkeit | Bank-/Prioritätskonvertierung, repräsentative Überlagerung und Sprache testen |
| R10 | hoch | CDDA und Daten-/Sprachnachladen konkurrieren um ein Laufwerk (**berechnet aus Architektur**) | Musikabbrüche oder Audio-Unterläufe | Pro Gebiet alle Streams/Seek-Fenster und vorzuladende Sprache planen |
| R11 | hoch | 50-Hz-Logik und referenzseitig 60-Hz-Audiosequencer (**Quellcodebefund**) | Halbierte Simulation oder falscher Sequenztakt verändert Spieltempo | Framegenaue Eingabe-/Ereignis-/Audiovergleiche vor Rendervereinfachung |
| R12 | hoch | Rev.-0- und Rev.-1-Adressen unterscheiden sich; Extraktor hat veraltete Ablehnung (**gemessen**) | Falsche Datei-/Funktionszuordnung trotz gleicher Dateinamen | Exakte Hash-Gates, dediziertes Rev.-0-Profil, unabhängiger Matching-/Referenzbuild |
| R13 | mittel | Neun Varianten gespeichert, Bootmenü .30 nennt fünf; Übersetzungsvollständigkeit **unbekannt** | Stille Auslassung einer Sprach-/Eventvariante | Sprachmanifest und vollständige Text-/Ereignisabdeckung je auswählbarer Variante |
| R14 | hoch | 322 Tabellenzeilen gelesen; Sondertüren/Skriptreisen/Erreichbarkeit **unbekannt** | Vorgerenderte Sichtmengen oder Nachladeregeln könnten Wege verlieren | Alle Übergänge mit Eventzuständen tracen; AREA13/1 und AREA15 gesondert untersuchen |
| R15 | mittel | 2.440 B GAME-Payload aus Referenz, 8 KiB physisches CD-Backup (**Quellenbefund**) | Slotzahl/BIOS-Overhead/Stromausfall können Saves gefährden | Freiplatz-, CRC-, atomarer Wechsel- und Revisionsimporttest ohne Formatierung |
| R16 | hoch | Primärreferenz MIT mit Drittquellen; psx_tomba ohne LICENSE-Datei; Recomp PolyForm NC (**gemessen**) | Keine pauschale Übernahme sämtlichen Codes/SDKs | Dateibezogene Herkunft prüfen, Sega-Treiber eigenständig ersetzen; Hinweise erhalten |
| R17 | mittel | `Rand.c`/`rand.c` kollidieren auf üblichem macOS-Dateisystem (**gemessen**) | Falscher Referenzbuild trotz vollständiger Git-Objekte | Case-sensitives Buildvolume; Audit über Git-Baum und fixierte Commits |
| R18 | hoch | 30 Form-2-Dateien; normale ISO-Sicht verliert je 276 Nutzbytes/Sektor (**gemessen/berechnet**) | Unvollständige Filme/Sprache bei naiver Extraktion | Roh-BIN und `.sectors2352` erhalten; Metadaten-/Sektorzahl prüfen |

Die verbleibenden Phase-0-Nachweise und ihre Reihenfolge stehen in [IMPLEMENTATION_ROADMAP.md](IMPLEMENTATION_ROADMAP.md). Ein bestandenes Parser-Testset schließt R01–R17 nicht automatisch.
