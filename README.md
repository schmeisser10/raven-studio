# Raven Studio 0.4 – lokale KI-Videos mit ComfyUI unter Windows

Raven Studio erstellt aus einer Textbeschreibung kurze MP4-Videos ohne Ton. Die deutsche Oberfläche läuft im Browser auf deinem PC. Wähle **Wan 2.1 1.3B** für schnelle Entwürfe oder **Wan 2.2 A14B** für einen Versuch mit mehr Details. Raven erstellt den Workflow und schickt ihn an deine lokale ComfyUI-Installation. Du musst dafür keine Knoten verbinden.

*English summary: German-language Windows interface for local text-to-video generation with ComfyUI, Wan 2.1 and Wan 2.2. Includes live progress, reusable project settings and MP4 export.*

**Status:** Experimentelle Version für Windows 11. Die Auftragsverarbeitung wurde mit simulierten Antworten geprüft. Für die Kombination aus Grafikkarte, Treiber und Modell ist ein eigener Test nötig. ComfyUI und Modellgewichte sind separate Downloads.

## Schnellstart bei vorhandenem ComfyUI

1. Auf GitHub **Code → Download ZIP** wählen und das Archiv vollständig in einen beschreibbaren Ordner entpacken.
2. ComfyUI starten und im Browser [127.0.0.1:8188](http://127.0.0.1:8188) prüfen. Die Konsole geöffnet lassen.
3. Im Ordner mit dieser README auf **Start.cmd** doppelklicken. Raven öffnet eine eigene lokale Browserseite. Beim nächsten Start kann die Adresse wechseln.
4. Modell auswählen und **Modell prüfen** anklicken. Die Prüfung kontrolliert GPU-Erkennung, Dateinamen und benötigte ComfyUI-Knoten. Erst ein fertiger Clip bestätigt, dass die Berechnung funktioniert.
5. Für den ersten Versuch **2 Sekunden**, **Klein**, **Querformat** und **30 Schritte** wählen. Diesen Text einfügen und **Video erstellen** anklicken.

> A bright red toy car rolls slowly from left to right across a white table. Fixed camera, soft daylight, plain background.

6. Nach dem Export unter **Projekte → Öffnen** das Ergebnis ansehen. Für eine Variante **Wiederverwenden** anklicken und nur eine Einstellung ändern.

## Erstinstallation

- Installiere [Python für Windows](https://www.python.org/downloads/windows/) in der 64-Bit-Version, zum Beispiel Python 3.13 mit Tcl/Tk. Der Starter sucht auch nach dem Python-Launcher und Python im PATH.
- Lade aus den [ComfyUI-Veröffentlichungen](https://github.com/Comfy-Org/ComfyUI/releases) das zu deiner GPU passende Windows-Portable-Paket. Entpacke es vollständig. Bei AMD heißt die Startdatei je nach Paket etwa `run_amd_gpu.bat`. Halte den Grafiktreiber aktuell.
- Raven benötigt eine von ComfyUI erkannte GPU. Das portable ComfyUI nutzt sein eigenes Python. Für die Raven-Oberfläche selbst sind keine zusätzlichen pip-Pakete nötig.
- Plane SSD-Speicher für ComfyUI, Videomodelle, Textencoder, Projektkopien und Ausgaben ein. Die beiden großen Wan-2.2-Dateien allein belegen zusammen rund 28,6 GB. Speicherbedarf und Renderzeit steigen mit Dauer und Auflösung.

### Modell-Dateien

Alle Zielordner liegen unter `ComfyUI/models/`. Den Dateinamen beim Speichern beibehalten. Die ersten beiden Dateien brauchst du für **beide** Modelle.

| Verwendung | Datei und Download | Zielordner |
|---|---|---|
| Texteingabe | [umt5_xxl_fp8_e4m3fn_scaled.safetensors](https://huggingface.co/Comfy-Org/Wan-2.1/resolve/main/split_files/text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors) | `text_encoders` |
| Bilddecoder | [wan_2.1_vae.safetensors](https://huggingface.co/Comfy-Org/Wan-2.1/resolve/main/split_files/vae/wan_2.1_vae.safetensors) | `vae` |
| Wan 2.1 1.3B | [wan2.1_t2v_1.3B_fp16.safetensors](https://huggingface.co/Comfy-Org/Wan-2.1/resolve/main/split_files/diffusion_models/wan2.1_t2v_1.3B_fp16.safetensors) | `diffusion_models` |
| Wan 2.2 A14B, Phase 1 | [wan2.2_t2v_high_noise_14B_fp8_scaled.safetensors](https://huggingface.co/Comfy-Org/Wan-2.2/resolve/main/split_files/diffusion_models/wan2.2_t2v_high_noise_14B_fp8_scaled.safetensors) | `diffusion_models` |
| Wan 2.2 A14B, Phase 2 | [wan2.2_t2v_low_noise_14B_fp8_scaled.safetensors](https://huggingface.co/Comfy-Org/Wan-2.2/resolve/main/split_files/diffusion_models/wan2.2_t2v_low_noise_14B_fp8_scaled.safetensors) | `diffusion_models` |

**Automatischer Download für Wan 2.2:** Starte `Modelle-laden.cmd`, wähle den Ordner `ComfyUI_windows_portable` und bestätige den Download. Das Skript nutzt curl.exe, lädt nur die beiden A14B-Dateien und prüft ihre SHA-256-Prüfsummen. Lade Textencoder und Bilddecoder separat. Starte ComfyUI nach Änderungen neu.

## Welche Einstellung verändert was?

| Einstellung | Praktische Wirkung |
|---|---|
| Dauer | 2, 3, 5, 6, 8, 10 oder 12 Sekunden bei 16 Bildern/s. Ab 6 Sekunden experimentell. Das Motiv kann sich verändern. |
| Format und Auflösung | Quer, hoch oder quadratisch. Mit „Klein“ testen, anschließend die Auflösung erhöhen. |
| Schritte | 16 bis 50 Rechenschritte. Mehr Schritte kosten Zeit und verlängern den Clip nicht. |
| Stil und Kamera | Ergänzen englische Anweisungen. Für einen unveränderten Prompt beide auf „Wie beschrieben“ lassen. |
| Textgewichtung | Erhöht oder senkt den Einfluss der Beschreibung. Bei verzerrten Bildern „Ausgewogen“ probieren. |
| Seed | Gleiche Zahl für vergleichbare Versuche. Leer lassen für eine neue Variante. |
| Ausschlüsse | Beschreibt unerwünschte Merkmale, etwa „subtitles, watermark“. Die Wirkung ist nicht garantiert. |

Englische Prompts mit einem Motiv und einer eindeutigen Bewegung sind ein guter Ausgangspunkt. Raven übersetzt nicht automatisch. Die Prozentanzeige bezieht sich auf die Rechenschritte. Anschließend muss ComfyUI die Einzelbilder und die MP4 erzeugen.

## Projekte, Daten und Updates

Jeder neue Auftrag erhält einen Unterordner in `Projekte`. Ein erfolgreiches Projekt enthält die MP4, den tatsächlich gesendeten Text in `Prompt.txt`, die Einstellungen in `Projekt.json` und den ComfyUI-Auftrag in `Workflow.json`. Unter **Prompt und Modellnachweis** erscheinen die im Auftragsverlauf hinterlegten Modellnamen, sofern verfügbar.

ComfyUI behält eine zweite Kopie in `ComfyUI/output/Raven`. **MP4 importieren** kopiert ältere Videos in die Projektliste. Frühere Einstellungen lassen sich daraus nicht wiederherstellen. Vor Updates den Ordner `Projekte` sichern und in die neue Raven-Version kopieren.

Raven nutzt für die Generierung den lokalen ComfyUI-Server. Der Modelldownload kontaktiert Hugging Face. Veröffentliche nur die gewünschten Videos. Projektdateien können private Prompts enthalten. Teile weder deinen Projektordner noch die temporäre Studio-Adresse.

## Wenn etwas nicht funktioniert

| Problem | Nächster Schritt |
|---|---|
| Raven startet nicht | Python mit Tcl/Tk prüfen. Im Raven-Ordner eine Eingabeaufforderung öffnen und `python Raven.py` ausführen, um den Fehler zu sehen. |
| Keine Verbindung | Beide Konsolen offen halten. ComfyUI auf Port 8188 starten und die neue Raven-Seite über `Start.cmd` öffnen. |
| Modell fehlt | Dateinamen und Zielordner mit der Tabelle vergleichen. Für A14B beide Phasen herunterladen. |
| Grafikspeicher voll | Zuerst „Klein“ und 2 Sekunden testen. Andere GPU-Programme schließen oder Wan 2.1 wählen. |
| Balken steht | Live-Protokoll und ComfyUI-Konsole prüfen. Laden und Export liefern nicht immer Prozentwerte. |
| Raven vorzeitig geschlossen | ComfyUI kann weiterrechnen. Die fertige Datei aus dem Ausgabeordner importieren. |

## Für Entwickler

`Raven.py` startet einen lokalen HTTP-Server, erstellt den Workflow und liest Live-Ereignisse über WebSocket sowie Ergebnisse aus dem ComfyUI-Verlauf. `Studio.html` enthält die Oberfläche. `models22.py` lädt die zwei großen Modelle auf Wunsch. Die Software lädt keine Modellgewichte ins Repository.

Weitere Informationen zu den separaten Komponenten und ihren Nutzungsbedingungen findest du bei [ComfyUI](https://github.com/Comfy-Org/ComfyUI), [Wan 2.1](https://github.com/Wan-Video/Wan2.1) und [Wan 2.2](https://github.com/Wan-Video/Wan2.2).
