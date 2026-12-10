#!/usr/bin/env bash
# Collect: probe sheet, or the full assembly with the score and every program check.
# Usage: bash post/collect.sh MODE DL TEX THUMBS RES
set -uo pipefail
MODE=$1; DL=$2; TEX=$3; TH=$4; RES=$5
mkdir -p "$RES"
cat "$DL"/time-*.txt > "$RES/timings.txt" 2>/dev/null || true
cat "$DL"/covered-*.csv 2>/dev/null | sort -n > "$RES/covered.csv" || true
cp "$DL"/mA*.png "$RES/" 2>/dev/null || true
python3 - "$RES/covered.csv" > "$RES/covered_summary.txt" <<'EOF'
import sys
rows = [[int(x) for x in l.split(',')] for l in open(sys.argv[1]).read().split()]
bad_o = [r[0] for r in rows if r[2] > 3]; bad_v = [r[0] for r in rows if len(r) > 3 and r[3] > 3]
print('frames with 3D text checked:', len(rows))
print('frames with a letter covered by an object (more than 3 px):', len(bad_o), bad_o[:60])
print('frames with a letter covered by a 2D overlay (more than 3 px):', len(bad_v), bad_v[:60])
print('max covered px, objects:', max([r[2] for r in rows], default=0), ' overlays:', max([r[3] for r in rows if len(r) > 3], default=0))
EOF
cat "$RES/covered_summary.txt"
cp "$TH"/*.png "$RES/" 2>/dev/null; mkdir -p "$RES/thumbs" && mv "$RES"/harbour.png "$RES"/two.png "$RES"/phone.png "$RES"/hall.png "$RES"/audience.png "$RES"/street.png "$RES/thumbs/" 2>/dev/null
if [ "$MODE" = "probe" ]; then
  mkdir -p "$RES/probe"; cp "$DL"/f*.jpg "$RES/probe/"
  python3 - "$RES/probe" "$TEX" <<'EOF'
import glob, os, sys
sys.path.insert(0, 'post')
import numpy as np
from PIL import Image
import timeline as T
d, tex = sys.argv[1], sys.argv[2]
fs = sorted(glob.glob(os.path.join(d, 'f*.jpg')))
# each probe frame with its overlays laid on, as the viewer will see it
for p in fs:
    f = int(os.path.basename(p)[1:5]); img = np.asarray(Image.open(p).convert('RGB')).astype(np.float32) / 255
    for name, a, dy in T.overlays(f):
        name, _, xr = name.partition('@')
        o = np.asarray(Image.open(os.path.join(tex, 'o_%s.png' % name)).convert('RGBA')).astype(np.float32) / 255
        if dy: o = np.roll(o, dy, axis=0)
        if xr: o[:, int(float(xr) * o.shape[1]):, 3] = 0
        k = o[..., 3:4] * a; img = img * (1 - k) + o[..., :3] * k
    Image.fromarray((img * 255 + 0.5).astype(np.uint8)).save(p.replace('.jpg', '_c.jpg'), quality=92)
cs = sorted(glob.glob(os.path.join(d, 'f*_c.jpg')))
W = 6; th = [Image.open(p).resize((480, 270)) for p in cs]
sheet = Image.new('RGB', (W * 486, -(-len(th) // W) * 276), (243, 240, 231))
for i, t in enumerate(th): sheet.paste(t, ((i % W) * 486, (i // W) * 276))
sheet.save(os.path.join(d, '..', 'probe sheet.jpg'), quality=90)
print('probe frames', len(cs))
EOF
  exit 0
fi
# ---- full: score, assembly, checks
python3 post/music.py film.mid
fluidsynth -ni -g 0.8 -r 48000 -F raw.wav /usr/share/sounds/sf2/FluidR3_GM.sf2 film.mid > /dev/null 2>&1
ffmpeg -loglevel error -y -i raw.wav -af "atrim=0:58.24,afade=t=in:d=0.4,afade=t=out:st=56.6:d=1.6,loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json" -f null - 2> ln.json || true
python3 - <<'EOF' > lnargs.txt
import json, re
s = open('ln.json').read(); j = json.loads(s[s.index('{'):s.rindex('}') + 1])
print('measured_I=%s:measured_TP=%s:measured_LRA=%s:measured_thresh=%s:offset=%s' % (j['input_i'], j['input_tp'], j['input_lra'], j['input_thresh'], j['target_offset']))
EOF
ffmpeg -loglevel error -y -i raw.wav -af "atrim=0:58.24,afade=t=in:d=0.4,afade=t=out:st=56.6:d=1.6,loudnorm=I=-16:TP=-1.5:LRA=11:linear=true:$(cat lnargs.txt),alimiter=limit=0.84:level=false,aresample=48000" -ar 48000 score.wav
OUT="$RES/Mantuq video intelligence v3 B 16x9.mp4"
python3 post/compose.py "$DL" "$TEX" score.wav "$OUT" | tail -3
{
  echo "== ffprobe"; ffprobe -v error -show_entries format=duration:stream=codec_name,profile,width,height,r_frame_rate,pix_fmt,sample_rate -of compact "$OUT"
  echo "== frames"; ffprobe -v error -count_frames -select_streams v -show_entries stream=nb_read_frames -of csv=p=0 "$OUT"
  echo "== faststart (first atoms)"; python3 -c "
import struct,sys
f=open(sys.argv[1],'rb');o=[]
while len(o)<6:
  h=f.read(8)
  if len(h)<8: break
  n,t=struct.unpack('>I4s',h);o.append(t.decode());f.seek(n-8 if n>=8 else 0,1)
print(o)" "$OUT"
  echo "== loudness"; ffmpeg -hide_banner -i "$OUT" -af ebur128=peak=true -f null - 2>&1 | grep -E "^\s+(I:|Peak:|LRA:)"
} > "$RES/probe.txt"
cat "$RES/probe.txt"
ffmpeg -loglevel error -y -i "$OUT" -vf "fps=0.5,scale=480:-1,tile=6x5:padding=6:color=0xF3F0E7" -frames:v 1 "$RES/Mantuq video intelligence v3 B 16x9 contact sheet 1 frame per 2s.jpg"
mkdir -p "$RES/stills"
for t in 1.5 4.8 8.4 12.0 16.4 21.0 23.5 25.4 26.7 29.5 34.0 37.5 40.6 45.6 48.4 50.2 53.0 56.0; do ffmpeg -loglevel error -y -ss $t -i "$OUT" -frames:v 1 "$RES/stills/still ${t}s.png"; done
ffmpeg -loglevel error -i "$OUT" -vf "signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=luma.txt" -f null -
python3 - luma.txt > "$RES/luma scan.txt" <<'EOF'
import re, sys
y = [float(m) for m in re.findall(r'YAVG=([\d.]+)', open(sys.argv[1]).read())]
cuts = {round(t * 25) for t in [3.6, 6.0, 9.6, 13.8, 18.0, 22.2, 27.0, 31.8, 35.4, 38.4, 41.4, 46.8]} | {round(22.9 * 25)}
j = [(i, round(y[i] - y[i - 1], 1)) for i in range(1, len(y)) if abs(y[i] - y[i - 1]) > 6 and i not in cuts and not 1225 <= i <= 1250]
d = [i for i in range(1, len(y) - 1) if (y[i - 1] - y[i] > 4 and y[i + 1] - y[i] > 4) or (y[i] - y[i - 1] > 4 and y[i] - y[i + 1] > 4)]
print('frames %d; jumps over 6 outside the cuts and the dip: %s; one-frame dips or spikes over 4: %s' % (len(y), j, d))
EOF
cat "$RES/luma scan.txt"
cp score.wav "$RES/score.wav" 2>/dev/null; ffmpeg -loglevel error -y -i score.wav -b:a 192k "$RES/score.mp3" && rm -f "$RES/score.wav"
