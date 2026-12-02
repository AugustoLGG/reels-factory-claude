import sys
from multiprocessing import Pool
from PIL import Image, ImageDraw
import gato_video as g

def one(t):
    im = Image.frombytes("RGB", (g.W, g.H), g.render(int(round(t * g.FPS)))).resize((240, 427))
    d = ImageDraw.Draw(im); d.rectangle([0, 0, 64, 22], fill=(0, 0, 0)); d.text((4, 4), f"{t:.1f}s", fill=(255, 255, 0))
    return im

if __name__ == "__main__":
    a, b = float(sys.argv[1]), float(sys.argv[2])
    ts = [x / 2 for x in range(int(a * 2), int(b * 2))]
    with Pool(2) as p: ims = p.map(one, ts)
    cols = 10; rows = (len(ims) + cols - 1) // cols
    m = Image.new("RGB", (240 * cols, 427 * rows))
    for i, im in enumerate(ims): m.paste(im, ((i % cols) * 240, (i // cols) * 427))
    m.save(sys.argv[3])
