from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
import textwrap

def make_text_card(text, output, subtitle=""):
    im=Image.new("RGB",(1200,800),(24,24,30))
    d=ImageDraw.Draw(im)
    try: font=ImageFont.truetype("DejaVuSans.ttf",54); small=ImageFont.truetype("DejaVuSans.ttf",30)
    except OSError: font=ImageFont.load_default(); small=font
    lines=textwrap.wrap(text, width=26)[:8]
    y=260-(len(lines)*38)
    for line in lines:
        box=d.textbbox((0,0),line,font=font)
        d.text(((1200-(box[2]-box[0]))/2,y),line,font=font,fill="white")
        y+=75
    if subtitle:
        box=d.textbbox((0,0),subtitle,font=small)
        d.text(((1200-(box[2]-box[0]))/2,690),subtitle,font=small,fill=(180,180,190))
    im.save(output)
    return str(output)
