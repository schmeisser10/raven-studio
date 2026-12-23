<img src="Raven.png" width="92" alt="Violetter Rabe mit grünem Wiedergabesymbol">

# Raven Studio 0.8 · Videos auf deinem Windows-PC

Beschreibe eine Szene oder animiere ein Foto. Raven erstellt den Clip mit deiner Grafikkarte. Musik und Sprechertext kannst du direkt im Programm hinzufügen. Du brauchst weder ein Konto noch ein Abo.

**[Windows-Download](https://github.com/schmeisser10/raven-studio/releases/latest)** · [Anleitung](Anleitung.txt) · [Gut zu wissen](Hinweise.txt) · [MIT-Lizenz](LICENSE)

## Wo finde ich was?

| Reiter | Was du dort machst |
|---|---|
| **Studio** | Motiv beschreiben, Startbild wählen, Übersetzung prüfen und einen Clip erstellen. |
| **Feinschliff** | Bildstil, Kamerabewegung, Seed und Rechenschritte anpassen. |
| **Ton** | Musik oder Windows-Stimme hinzufügen. Hier lassen sich auch fertige MP4-Dateien vertonen. |
| **Projekte** | Clips abspielen, Ordner öffnen oder Einstellungen für eine neue Variante übernehmen. |
| **Einrichtung** | ComfyUI-Ordner und GPU wählen, Modelle laden und das Design umschalten. |

**F1** erklärt den gerade geöffneten Reiter. Du kannst jederzeit zwischen Hell und Dunkel wechseln. Raven merkt sich deine Wahl. Das Rabenmotiv erscheint auch in der Windows-Taskleiste.

## Installation und Update

1. Laufende Downloads beenden lassen. Das Archiv vollständig in einen **neuen Ordner** entpacken. Bei geschlossenem Raven die bisherigen Ordner Projekte und Tools sowie Lokal.json bei Bedarf kopieren. Die Modelle bleiben im bisherigen ComfyUI-Ordner.
2. Python 3.12 oder 3.13 (64 Bit, mit Tcl/Tk) und das portable Windows-Paket von ComfyUI für deine GPU verwenden. Start.cmd öffnen. Unter Einrichtung den Ordner mit ComfyUI und python_embeded auswählen. Raven verwendet den lokalen Port 8188.
3. Unter Einrichtung die gewünschte Karte auswählen und **GPU auswählen** klicken. Bei einer einzigen Karte genügt die automatische Prüfung. Raven kann nur seinen eigenen Server umschalten. Für einen expliziten Wechsel einen manuell gestarteten Server erst schließen. Bei laufenden Jobs ist der Wechsel gesperrt.
4. Im Studio unter **Modell prüfen** zuerst vorhandene Modelle testen. Zusätzliche Pakete unter **Einrichtung → Modellpaket → Laden und prüfen** installieren. Downloads passieren erst nach Bestätigung. Programmänderungen erfordern keinen erneuten Download vorhandener Modelle.
5. Mit Klein, 2–3 Sekunden und 24 Schritten testen. Für Ton und Projekte siehe Anleitung.txt.

## Deutsch schreiben

Im Studio etwa „Ein rotes Fahrrad fährt langsam durch eine regennasse Gasse. Die Kamera folgt von hinten.“ eingeben und **Deutsch → Englisch** drücken. Die erste Einrichtung lädt das Sprachmodell (rund 299 MB) sowie Python-Pakete in den Ordner Sprache. Danach funktioniert die Übersetzung offline, auch ohne freie GPU. Sie läuft auf der CPU. Übersetzung prüfen, bei Bedarf im Vorschaufenster bearbeiten und übernehmen. **Original zurück** stellt den vorherigen Text wieder her. Stil und Kamera werden beim Rendern als englische Anweisungen ergänzt. Keine automatische Übersetzung bei bloßem Klick auf Video erstellen.

Das Sprachmodul nutzt [OPUS-MT Deutsch–Englisch von Helsinki-NLP](https://huggingface.co/Helsinki-NLP/opus-mt-de-en), [CTranslate2-Konvertierung von Sams200](https://huggingface.co/Sams200/opus-mt-de-en), CC BY 4.0, sowie SentencePiece. Es ist ein Übersetzer. Die Modellwahl und die optionale Bewegungsergänzung sind lokale Regeln. Bei Installationsfehlern lässt sich Raven weiterhin mit englischem Text nutzen.

## GPU-Filter

Raven prüft die vom portablen PyTorch erkannten CUDA-/HIP-Geräte einzeln mit einer kleinen FP16-Matrixoperation. Es folgt ein Abgleich mit der aktiven ComfyUI-Karte und den verfügbaren Knoten. Die Auswahl im Studio, der Tipp, der Download und der Renderstart berücksichtigen diese Prüfung. Ohne GPU-Bestätigung bleibt die Liste leer. Frühere Projekte bleiben zum Abspielen erhalten.

| Paket | Eingabe | Richtwert in GiB |
|---|---|---:|
| Wan 2.1 1.3B | Text | 8 |
| LTX-Video 2B 0.9.5 | Ausführlicher Text | 10 |
| Wan 2.2 5B | Text oder Bild | 12 |
| Wan 2.1 14B | Text | 18 |
| Wan 2.1 Bild 480p | Startbild erforderlich | 20 |
| Wan 2.1 Bild 720p | Startbild erforderlich | 24 |
| Wan 2.2 A14B | Text | 24 |

Die Werte sind Raven-Voreinstellungen für kurze Tests. Es sind keine zertifizierten Mindestwerte. Die Modellnamen 480p/720p kennzeichnen Modellvarianten. Die Ausgabegröße wird im Studio separat gewählt. Die VRAM-Prüfung kennt weder den Speicherbedarf jeder Szene noch sämtliche Treiberfehler. Auch passende Modelle können scheitern, und Modelle unterhalb einer Schwelle werden selbst bei möglichem Offloading ausgeblendet. Jeweils eine Karte pro Auftrag, kein gleichzeitiges Rendern oder Addieren von Speicher. Sichtbar sind nur Geräte desselben aktiven PyTorch-Backends. Kein Mischbetrieb von CUDA und HIP in einer Installation. Für NVIDIA ist mindestens CUDA Compute Capability 7 vorgesehen.

Für GPU-Wechsel den von Raven gestarteten Server nutzen und keine anderen Aufträge parallel starten. Videos mit Ton liegen im Projektordner. Vor dem Teilen persönliche Projekte, Protokolle und lokale Pfade entfernen. Beachte die Bedingungen der separat geladenen Modelle von [Comfy-Org](https://huggingface.co/Comfy-Org) und [Lightricks](https://huggingface.co/Lightricks/LTX-Video).


## Kostenlos nutzen und mitmachen

Die [MIT-Lizenz](LICENSE) gilt für den Raven-Code und die zugehörige Dokumentation, soweit die Mitwirkenden eigene Rechte daran haben. Für rein KI-generierte Bestandteile, das Rabenmotiv, Modelle, Programme anderer Anbieter und deine Videos beanspruchen wir kein eigenes Urheberrecht. Die [Hinweise](Hinweise.txt) erklären die lokale Speicherung und was beim Teilen hilfreich ist.

Raven nutzt separat installierte Komponenten. Hier findest du die jeweiligen Quellen und Bedingungen für [ComfyUI](https://github.com/Comfy-Org/ComfyUI), [Wan 2.1](https://github.com/Wan-Video/Wan2.1), [Wan 2.2](https://github.com/Wan-Video/Wan2.2), [LTX-Video](https://huggingface.co/Lightricks/LTX-Video), [Mochi-Textencoder](https://huggingface.co/Comfy-Org/Mochi-Preview), [CTranslate2](https://github.com/OpenNMT/CTranslate2), [SentencePiece](https://github.com/google/sentencepiece), [imageio-ffmpeg](https://github.com/imageio/imageio-ffmpeg) und [FFmpeg](https://ffmpeg.org/legal.html).

Fehler lassen sich über [GitHub Issues](https://github.com/schmeisser10/raven-studio/issues) melden. Entferne persönliche Daten, Dateipfade und private Prompts vor dem Hochladen.
