# Render every text state of tex/tex.html and overlay/*.html with headless Chrome, then build the letter masks.
# For each 3D text texture NAME.png it also writes NAME_m.png: RGBA, white where a letter is, black elsewhere,
# alpha = the texture's alpha. Letters are found by rendering the same state with letters hidden (#NAME.L)
# and taking the pixels that differ. Usage: python3 tools/make_tex.py OUTDIR
import os, re, subprocess, sys, json
import numpy as np
from PIL import Image

OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CH = ['google-chrome', '--headless=new', '--disable-gpu', '--hide-scrollbars', '--allow-file-access-from-files',
      '--force-device-scale-factor=1', '--default-background-color=00000000', '--virtual-time-budget=6000']

def shot(page, hashv, w, h, dest):
    subprocess.run(CH + ['--window-size=%d,%d' % (w, h), '--screenshot=' + dest, 'file://%s#%s' % (page, hashv)],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

page = os.path.join(ROOT, 'tex', 'tex.html')
html = open(page, encoding='utf-8').read()
secs = re.findall(r'<section id="(\w+)" style="width:(\d+)px;height:(\d+)px"', html)
report = {}
for name, w, h in secs:
    w, h = int(w), int(h)
    a = os.path.join(OUT, name + '.png'); b = os.path.join(OUT, name + '.L.png')
    shot(page, name, w, h, a); shot(page, name + '.L', w, h, b)
    A = np.asarray(Image.open(a).convert('RGBA')).astype(np.int16)
    B = np.asarray(Image.open(b).convert('RGBA')).astype(np.int16)
    diff = np.abs(A - B).max(axis=2) > 40
    m = np.zeros(A.shape, np.uint8)
    m[..., :3] = np.where(diff[..., None], 255, 0)
    m[..., 3] = np.where(diff, 255, A[..., 3]).astype(np.uint8)
    Image.fromarray(m).save(os.path.join(OUT, name + '_m.png'))
    os.remove(b)
    report[name] = int(diff.sum())
    print('tex', name, w, h, 'letter px', int(diff.sum()), flush=True)
json.dump(report, open(os.path.join(OUT, 'letters.json'), 'w'))

# full-frame 2D overlays (captions, brackets, cues, end card): one PNG per state, no mask (they sit on top)
op = os.path.join(ROOT, 'tex', 'overlay.html')
ohtml = open(op, encoding='utf-8').read()
for name in re.findall(r'<section id="(\w+)"', ohtml):
    shot(op, name, 1920, 1080, os.path.join(OUT, 'o_' + name + '.png'))
    print('overlay', name, flush=True)
