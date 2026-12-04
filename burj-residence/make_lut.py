"""Build a 3D LUT that moves the source footage's colour stats toward the reference (Reinhard transfer in Lab),
blended with strength + a filmic finish (lifted blacks, rolled-off highlights)."""
import sys, glob
import numpy as np
from PIL import Image

ref_dir, src_dir, out_cube, strength = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4])

def srgb2lin(c): return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def lin2srgb(c): c = np.clip(c, 0, 1); return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)
M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
Mi = np.linalg.inv(M)
W = np.array([0.95047, 1.0, 1.08883])
def f(t): d = 6 / 29; return np.where(t > d ** 3, np.cbrt(t), t / (3 * d * d) + 4 / 29)
def fi(t): d = 6 / 29; return np.where(t > d, t ** 3, 3 * d * d * (t - 4 / 29))
def rgb2lab(rgb):
    xyz = srgb2lin(rgb) @ M.T / W
    fx, fy, fz = f(xyz[..., 0]), f(xyz[..., 1]), f(xyz[..., 2])
    return np.stack([116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)], -1)
def lab2rgb(lab):
    fy = (lab[..., 0] + 16) / 116; fx = fy + lab[..., 1] / 500; fz = fy - lab[..., 2] / 200
    xyz = np.stack([fi(fx), fi(fy), fi(fz)], -1) * W
    return lin2srgb(xyz @ Mi.T)

def stats(d):
    px = np.concatenate([np.asarray(Image.open(p).convert("RGB"), dtype=np.float64).reshape(-1, 3) / 255 for p in sorted(glob.glob(d + "/*.png"))])
    lab = rgb2lab(px)
    return lab.mean(0), lab.std(0)

rm, rs = stats(ref_dir); sm, ss = stats(src_dir)
print("ref mean/std", rm.round(2), rs.round(2)); print("src mean/std", sm.round(2), ss.round(2))

N = 33
g = np.linspace(0, 1, N)
b, gg, r = np.meshgrid(g, g, g, indexing="ij")  # .cube order: r fastest
rgb = np.stack([r, gg, b], -1).reshape(-1, 3)
lab = rgb2lab(rgb)
# Don't fully copy the lightness distribution (keeps the daylight scene readable); full chroma transfer.
k = np.array([0.75, 0.45, 1.0]) * strength
tgt = (lab - sm) * (rs / ss) + rm
lab2 = lab + (tgt - lab) * k
out = lab2rgb(lab2)
# filmic finish: lift blacks, soften highlights
out = 0.045 + out * (0.93 - 0.045)
out = np.clip(out, 0, 1)
with open(out_cube, "w") as fh:
    fh.write(f"LUT_3D_SIZE {N}\n")
    for p in out: fh.write(f"{p[0]:.6f} {p[1]:.6f} {p[2]:.6f}\n")
print("wrote", out_cube)
