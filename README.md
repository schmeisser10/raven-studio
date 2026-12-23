# Raven Studio 0.6 · KI-Videos für Windows

Erstelle kurze MP4-Clips aus Text oder einem Startbild und vertone sie mit Musik oder der Windows-Stimme. Raven öffnet ein eigenes deutsches Desktopfenster. Die Bildberechnung läuft über ComfyUI auf deinem PC.

**[Windows-ZIP 0.6 direkt herunterladen](https://github.com/schmeisser10/raven-studio/releases/download/v0.6.0/Raven-Studio-0.6-Windows.zip) · [Modelle herunterladen](#modelldownload) · [Erster Clip](#der-erste-clip)** · [Anleitung](Anleitung.txt) · [Frühere Versionen](https://github.com/schmeisser10/raven-studio/releases)

*Local Windows desktop interface for ComfyUI, Wan 2.1 and Wan 2.2. Text-to-video, image-to-video, MP4 audio mixing, German UI and offline model recommendations.*

## Was ist neu?

- Feste Navigation mit fünf Schaltflächen. Beim Wechsel startet der Inhalt oben. Das helle Design kombiniert Lavendel, Violett und Türkis.
- Der Modell-Tipp reagiert auf deutsche und englische Stichwörter, ein Startbild, Stil, Kamera, Dauer und den gemeldeten Grafikspeicher. **Übernehmen** ändert die Auswahl. Der Tipp verwendet lokale Regeln und startet weder Downloads noch einen externen KI-Dienst. Er ist keine Qualitätsgarantie.
- Im Studio zeigt die Zusammenfassung auch an, wenn du einen Sprechertext eingetragen hast.

## Installation und Update

1. Windows-ZIP vollständig in einen neuen, beschreibbaren Ordner entpacken. Für ein Update Raven schließen und den bisherigen Ordner `Projekte` sowie bei Bedarf `Lokal.json` und `Tools` in den neuen Ordner kopieren. Eine ältere Version erst nach einem erfolgreichen Test entfernen.
2. [Python für Windows](https://www.python.org/downloads/windows/) in der 64-Bit-Version mit Tcl/Tk verwenden, empfohlen 3.12 oder 3.13. Für KI-Videos brauchst du ein funktionierendes [ComfyUI](https://github.com/Comfy-Org/ComfyUI/releases) für deine Grafikkarte. Bereits installierte Modelle bleiben dort. Ohne ComfyUI kannst du vorhandene Videos vertonen.
3. **Start.cmd** doppelklicken. Unter **Einrichtung** den Ordner mit `python_embeded` und `ComfyUI` wählen. Raven startet die portable Version ohne Browser. Bei anderen Installationen ComfyUI selbst auf Port 8188 starten.
4. Unter **Einrichtung → Modellpaket** das gewünschte Modell auswählen. **Laden und prüfen** lädt nach Rückfrage die fehlenden Dateien von [Comfy-Org](https://huggingface.co/Comfy-Org) in die Standardordner und prüft die SHA-256-Werte. Neu starten, falls ComfyUI die Dateien noch nicht erkennt. Die ZIP enthält keine Modelle.
5. Im **Studio** auf **Modell prüfen** klicken. Das prüft GPU, Namen und Knoten. Erst ein erfolgreicher Render bestätigt, dass die Hardware ausreicht.

## Modelldownload

**Ein Modell reicht für den ersten Clip.** Für ein Startfoto wähle Wan 2.2 · 5B. Für einen schnellen Test ohne Bild eignet sich Wan 2.1 · 1.3B.

| Paket | Komplett ab leerem Modellordner | Zusätzlich bei installiertem Wan 2.1 · 1.3B |
|---|---:|---:|
| Wan 2.1 · 1.3B | 9,9 GB | 0 GB |
| Wan 2.2 · 5B | 18,3 GB | 11,5 GB |
| Wan 2.1 · 14B | 21,4 GB | 14,4 GB |
| Wan 2.2 · A14B | 35,8 GB | 28,8 GB |

Das sind gerundete Schätzwerte aus dem Raven-Modellkatalog für den Speicherplatz auf der SSD. Alle Pakete teilen sich den Textencoder. Das 5B-Modell benötigt einen eigenen Bilddecoder. Raven erkennt vorhandene Dateien beim Download anhand ihres Namens im jeweiligen Standardordner unter `ComfyUI/models` und prüft ihren Inhalt.

### Während des Downloads

1. Lass Raven und das schwarze Startfenster geöffnet. Im Startfenster zeigt curl den Fortschritt der aktuellen Datei. Bei der nächsten Datei beginnt die Anzeige wieder bei null.
2. **Prüfe Datei** bedeutet, dass Raven die Prüfsumme berechnet. Dabei kann der Netzwerkverkehr auf null sinken. Warte, bis Raven die Prüfung aller Dateien abgeschlossen hat.
3. Wähle im Studio das heruntergeladene Modell und klicke auf **Modell prüfen**. Falls es fehlt, starte ComfyUI und Raven nach Abschluss des Downloads neu.

### Wenn der Download abbricht

Lass die Datei mit der Endung `.part` im Ordner. Wähle dasselbe Paket und klicke erneut auf **Laden und prüfen**. Raven versucht, den Download fortzusetzen. Bei einer falschen Prüfsumme verschiebe nur die ausdrücklich genannte Datei aus dem Modellordner und starte die Prüfung erneut.

## Der erste Clip

Wähle **Wan 2.2 · 5B**, 3 Sekunden, Klein und unter **Feinschliff** 24 Schritte. Beschreibe eine sichtbare Bewegung. Beispiel:

> A sailboat glides across a calm lake at sunrise. Ripples spread behind the boat. Steady wide shot.

Wähle bei Bedarf **Startbild wählen**. Das aktiviert 5B. Bilder bis 30 MB werden an die lokale ComfyUI-Instanz übergeben. Wähle anschließend **Video erstellen**. Weitere Aufträge kannst du in die Warteschlange legen. Die Prozentanzeige bezieht sich auf die Rechenschritte, danach folgen Bilddecodierung und Export. Lass Raven bis zum Ende geöffnet.

| Modell | Einsatz als Ausgangspunkt |
|---|---|
| Wan 2.1 · 1.3B | Schnelle Vorschau mit Text |
| Wan 2.2 · 5B | Text oder Startbild, Bewegung und Kamerafahrten |
| Wan 2.1 · 14B | Detailaufnahmen mit einem größeren Modell |
| Wan 2.2 · A14B | Zwei Modellphasen, hoher Speicherbedarf |

Über fünf Sekunden ist die Generierung experimentell. Bei Speicherfehlern zuerst **Feinschliff → Speichersparendes Profil** und bei Bedarf zwei Sekunden testen. Mehr Schritte verlängern die Berechnung, nicht den Film. Ein fester Seed hilft beim Vergleich. Die Textgewichtung verändert den Einfluss der Beschreibung.

## Musik und Sprache

**Einmalig:** Im Reiter **Ton** auf **FFmpeg einrichten** klicken. Raven installiert nach Rückfrage das Paket imageio-ffmpeg 0.6.0 per pip im lokalen Ordner Tools. Alternativ ffmpeg.exe neben Start.cmd ablegen.

| Ziel | So geht es |
|---|---|
| Eigene Musik | Eigene Audiodatei wählen. Kurze Musik bei Bedarf wiederholen. |
| Hintergrund | Abendlicht, Puls oder Horizont wählen. Diese drei Stücke werden aus programmierten Melodien erzeugt. |
| Nur Stimme | Ohne Musik wählen und Sprechertext eingeben. Die Windows-Standardstimme liest ihn vor. |
| Beides | Musik wählen und den Text eintragen. Raven senkt die Hintergrundlautstärke ab. |
| Stumm | Ohne Musik auswählen und Sprechertext leeren. |
| Vorhandene MP4 | Ton auswählen und **MP4 auswählen und vertonen** anklicken. Das erzeugt eine Kopie mit neuer Tonspur. |

Für neue Clips nach der Tonauswahl zurück ins **Studio** wechseln und **Video erstellen** drücken. Die Stimme beginnt am Anfang und endet spätestens mit dem Clip. Für fünf Sekunden reichen meist acht bis zehn Wörter. Geräusche passend zum Bild und Lippensynchronisation werden nicht automatisch generiert.

## Projekte und Fehlerhilfe

Unter **Projekte** startet ein Doppelklick den Windows-Player. **Übernehmen** lädt die Einstellungen für eine Variante. Die fertige Tonfassung liegt in `Projekte`, die stumme Rohfassung in `ComfyUI/output/Raven`. Bei Problemen mit der Tonspur lässt sich die Rohfassung nachträglich vertonen.

Raven.log enthält Verlauf und Fehler. ComfyUI.log entsteht bei automatischem Start. Das Schließen beendet die lokale Warteschlange. Beim Abbrechen keine anderen Aufträge auf demselben Server ausführen. Private Projekte, Sprechertexte, Protokolle und lokale Pfade nicht veröffentlichen.

**Testversion.** Modellqualität, Laufzeiten, GPU- und Sprachunterstützung hängen vom System ab. Beachte die Bedingungen der separat geladenen Komponenten [Wan 2.1](https://github.com/Wan-Video/Wan2.1), [Wan 2.2](https://github.com/Wan-Video/Wan2.2) und [ComfyUI](https://github.com/Comfy-Org/ComfyUI).
