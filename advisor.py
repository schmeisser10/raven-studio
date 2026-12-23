"""Small, offline, explainable defaults. No prompt leaves Raven for advice."""
import re

def suggest(text,image=False,seconds=3,vram=0,style=0,camera=0):
    s=text.casefold()
    if image:
        return 0,'Das Startbild braucht den Bildmodus. Den unterstützt hier nur 5B.'
    if re.search(r'\b(test|preview|entwurf|vorschau|draft|storyboard|skizze|probefahrt)\b',s):
        return 1,'Für eine Vorschau kannst du den Bildaufbau mit dem kleinen Modell prüfen.'
    if vram and vram<10:
        return 1,'Unter 10 GiB Grafikspeicher ist ein kurzer Entwurf der vorsichtige Einstieg.'
    if seconds>5:
        return 0,'Langer Clip: zuerst klein testen. 5B vermeidet den Wechsel zwischen zwei großen Modellen.'
    if not s.strip():
        return 0,'Beschreibe dein Motiv oder wähle ein Bild. Die Empfehlung passt sich an.'
    many=re.search(r'\b(crowd|menge|mehrere|several|multiple|verfolgungsjagd|chase|dancers|tänzer|interacting|interagieren)\b',s)
    moves=camera>=2 or re.search(r'\b(tracking|orbit|panning|zoom|fährt|rennen|sprintet|läuft|running|runs|driving|drives|flies|fliegt|jump\w*|schwenk\w*|kamerafahrt\w*)\b',s)
    detail=style==2 or re.search(r'\b(detail\w*|portr\w*|close[ -]?up|macro|makro\w*|nahaufnahme\w*|textur\w*|photoreal\w*|fotoreal\w*)\b',s)
    if many and moves and vram>=24:
        return 3,'Mehrere Motive in Bewegung und viel VRAM: A14B ist einen Vergleich wert. Hoher Speicherbedarf.'
    if detail and not moves and vram>=18:
        return 2,'Ruhige Detailaufnahme: 14B als Versuch mit einem einzelnen großen Modell.'
    if many or moves:
        return 0,'Für Bewegung empfiehlt sich ein erster Versuch mit 5B ohne A14B-Modellwechsel.'
    return 0,'5B ist ein guter Ausgangspunkt für kurze Textclips. Erst klein testen.'
