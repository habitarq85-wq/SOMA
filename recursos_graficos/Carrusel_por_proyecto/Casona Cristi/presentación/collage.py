from PIL import Image, ImageDraw, ImageFont
import os, math

DIR = "/home/juan/Documentos/PROYECTO SOMA/recursos_graficos/Carrusel_por_proyecto/Casona Cristi"
OUTPUT = os.path.join(DIR, "presentación", "collage_casona_cristi.jpg")

W, H = 1920, 1080
BG = "#0f0f1a"
ACCENT = "#c9a84c"
TITLE = "CASONA CRISTI"
SUBTITLE = "Proyecto SOMA"

horizontals = ["Cocina.jpg", "Comedor.jpg", "Lateral.jpg"]
verticals   = ["Escalera.jpg", "Patio.jpg", "Salón.jpg", "Tragaluz.jpg"]

imgs = {}
for f in horizontals + verticals:
    imgs[f] = Image.open(os.path.join(DIR, f)).convert("RGB")

canvas = Image.new("RGB", (W, H), BG)
draw = ImageDraw.Draw(canvas)

# fonts
try:
    f_title = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 72)
    f_sub   = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 32)
except:
    f_title = f_sub = ImageFont.load_default()

# title
bt = draw.textbbox((0, 0), TITLE, font=f_title)
tw = bt[2] - bt[0]
draw.text(((W - tw) // 2, 30), TITLE, fill=ACCENT, font=f_title)

bs = draw.textbbox((0, 0), SUBTITLE, font=f_sub)
sw = bs[2] - bs[0]
draw.text(((W - sw) // 2, 110), SUBTITLE, fill="#888888", font=f_sub)

MARGIN = 70
GAP = 18
cw = W - 2 * MARGIN  # content width

# row 1 – horizontals
n_h = len(horizontals)
hw = (cw - (n_h - 1) * GAP) // n_h
hh = int(hw * 1080 / 1920)

# row 2 – verticals
n_v = len(verticals)
rem_h = H - (130 + hh + GAP + MARGIN)  # available height for verticals
vh = rem_h
vw = int(vh * 1440 / 2560)
# check if they fit in width
total_vw = n_v * vw + (n_v - 1) * GAP
if total_vw > cw:
    vw = (cw - (n_v - 1) * GAP) // n_v
    vh = int(vw * 2560 / 1440)

# paste row 1
y1 = 140
for i, name in enumerate(horizontals):
    img = imgs[name].resize((hw, hh), Image.LANCZOS)
    x = MARGIN + i * (hw + GAP)
    canvas.paste(img, (x, y1))

# paste row 2 (centered)
y2 = y1 + hh + GAP
row2_w = n_v * vw + (n_v - 1) * GAP
x_offset = MARGIN + (cw - row2_w) // 2
for i, name in enumerate(verticals):
    img = imgs[name].resize((vw, vh), Image.LANCZOS)
    x = x_offset + i * (vw + GAP)
    canvas.paste(img, (x, y2))

canvas.save(OUTPUT, quality=95)
print(f"Collage guardado: {OUTPUT}")
