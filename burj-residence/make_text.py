"""Render the '<N> problems' countdown overlay (1080x1920 RGBA PNG per frame), timing sampled from the reference."""
import sys, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

font_path, out_dir, n_frames, fps = sys.argv[1], sys.argv[2], int(sys.argv[3]), float(sys.argv[4])
os.makedirs(out_dir, exist_ok=True)
# value shown in the reference at every 0.1s (t = i/10)
TABLE = [98,97,97,96,95, 94,93,92,91,90, 89,87,86,85,84, 83,82,81,79,78, 77,76,75,73,72,
         71,69,68,67,66, 64,63,62,60,59, 58,56,55,54,53, 51,50,49,47,46, 45,43,42,41,40,
         38,37,36,35,33, 32,31,30,29,27, 26,25,24,23,22, 21,20,19,18,17, 16,15,14,13,12,
         11,10,10,9,8, 7,7,6,5,5, 4,4,3,3,2, 2,2,1,1,1, 1,0,0,0,0]

font = ImageFont.truetype(font_path, 40)
font.set_variation_by_name("SemiBold")
# calibrate size so 'problems' is ~208px wide (reference 139px @720w, scaled to 1080w)
w = font.getlength("problems"); font = ImageFont.truetype(font_path, round(40 * 208 / w)); font.set_variation_by_name("SemiBold")
W, H, CY = 1080, 1920, 960
WORD_X, NUM_RIGHT = 460, 444

cache = {}
for f in range(n_frames):
    t = f / fps
    v = TABLE[min(int(t * 10), len(TABLE) - 1)]
    if v not in cache:
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        for layer, fill, off in ((sh, (0, 0, 0, 110), 2), (img, (255, 255, 255, 255), 0)):
            d = ImageDraw.Draw(layer)
            d.text((WORD_X + off, CY + off), "problems", font=font, fill=fill, anchor="lm")
            d.text((NUM_RIGHT + off, CY + off), str(v), font=font, fill=fill, anchor="rm")
        sh = sh.filter(ImageFilter.GaussianBlur(3))
        cache[v] = Image.alpha_composite(sh, img)
    cache[v].save(f"{out_dir}/{f:04d}.png")
print("frames", n_frames)
