# Assembly: 3D segments + 2D overlays + the dip to brand green + the end card, then the score, into one MP4.
# Usage: python3 compose.py SEGDIR TEXDIR AUDIO.wav OUT.mp4
import glob, os, subprocess, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import timeline as T

SEG, TEX, WAV, OUT = sys.argv[1:5]
W, H = 1920, 1080
segs = sorted(glob.glob(os.path.join(SEG, 'seg-*.mp4')), key=lambda p: int(os.path.basename(p)[4:8]))
starts = [int(os.path.basename(p)[4:8]) for p in segs]
assert starts and starts[0] == 0, starts

def frames():
    """Every 3D frame in film order, decoded from the segments (each named seg-FFFF.mp4 by its first frame)."""
    n = 0
    for p, s in zip(segs, starts):
        assert s == n, 'gap before %s (expected frame %d)' % (p, n)
        pr = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-i', p, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
        while True:
            b = pr.stdout.read(W * H * 3)
            if len(b) < W * H * 3: break
            yield np.frombuffer(b, np.uint8).reshape(H, W, 3); n += 1
        pr.wait()
    assert n == T.LAST3D + 1, '3D frames %d, expected %d' % (n, T.LAST3D + 1)

cache = {}
def ov(name):
    if name not in cache:
        a = np.asarray(Image.open(os.path.join(TEX, 'o_%s.png' % name)).convert('RGBA')).astype(np.float32) / 255
        cache[name] = (a[..., :3], a[..., 3:4])
    return cache[name]

green = np.array(T.GREEN, np.float32) / 255
enc = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', '25', '-i', '-',
                        '-i', WAV, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-pix_fmt', 'yuv420p',
                        '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv',
                        '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-shortest', '-movflags', '+faststart', '-map_metadata', '-1', OUT],
                       stdin=subprocess.PIPE)
src = frames()
for f in range(T.NFRAMES):
    if f <= T.LAST3D:
        img = next(src).astype(np.float32) / 255
    else:
        img = np.empty((H, W, 3), np.float32); img[:] = green
    d = T.dip(f)
    if 0 < d < 1 or (d >= 1 and f <= T.LAST3D): img = img * (1 - d) + green * d
    for name, a, dy in T.overlays(f):
        name, _, xr = name.partition('@')
        c, al = ov(name)
        if dy: c = np.roll(c, dy, axis=0); al = np.roll(al, dy, axis=0)
        if xr:
            al = al.copy(); al[:, int(float(xr) * W):] = 0
        k = al * a
        img = img * (1 - k) + c * k
    enc.stdin.write((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8).tobytes())
    if f % 100 == 0: print('composed', f, flush=True)
enc.stdin.close(); enc.wait()
print('written', OUT)
