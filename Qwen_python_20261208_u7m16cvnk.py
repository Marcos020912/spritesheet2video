import sys, subprocess
import numpy as np
from PIL import Image
from scipy import ndimage

sheet = Image.open(sys.argv[1]).convert("RGBA")
fps = int(sys.argv[2]) if len(sys.argv) > 2 else 12

alpha = np.array(sheet)[:, :, 3]
mask = alpha > 10

# componentes conectados = cada nave
labels, n = ndimage.label(mask, structure=np.ones((3, 3)))
boxes = ndimage.find_objects(labels)
boxes = [(b[1].start, b[0].start, b[1].stop, b[0].stop) for b in boxes if b]

# descartar motas de ruido (<5% del área mayor)
areas = [(x2-x1)*(y2-y1) for x1, y1, x2, y2 in boxes]
big = max(areas)
boxes = [b for b, a in zip(boxes, areas) if a > big * 0.05]

# ordenar por filas (tolerancia = media altura) y luego por X
h_med = np.mean([y2-y1 for _, y1, _, y2 in boxes])
boxes.sort(key=lambda b: (round(b[1] / h_med), b[0]))

# celda común centrada en cada nave (para que no "baile" en el video)
w = max(x2-x1 for x1, _, x2, _ in boxes)
h = max(y2-y1 for _, y1, _, y2 in boxes)
w += w % 2; h += h % 2  # H.264 exige dimensiones pares

print(f"Detectados {len(boxes)} sprites, celda {w}x{h}")

proc = subprocess.Popen(
    ["ffmpeg", "-y", "-f", "image2pipe", "-framerate", str(fps), "-i", "-",
     "-c:v", "libx264", "-pix_fmt", "yuv420p", "out.mp4"],
    stdin=subprocess.PIPE)

for x1, y1, x2, y2 in boxes:
    cx, cy = (x1+x2)//2, (y1+y2)//2
    cell = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    crop = sheet.crop((x1, y1, x2, y2))
    cell.paste(crop, ((w-crop.width)//2, (h-crop.height)//2))
    bg = Image.new("RGB", (w, h), (0, 0, 0))
    bg.paste(cell, mask=cell.split()[3])
    bg.save(proc.stdin, "PNG")

proc.stdin.close(); proc.wait()
print("Listo: out.mp4")