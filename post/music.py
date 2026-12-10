# Original score for film v3, composed in code (as the B r2 orchestral sample): MIDI written here, rendered on the
# runner with FluidSynth and the FluidR3_GM soundfont (MIT). 100 BPM, so every v2 cut lands on a beat (0.6 s);
# D Hijaz colour; the big hit lands on the logo at 49.5 s; silence by 58.2 s. Usage: python3 music.py OUT.mid
import mido, sys
BPM = 100; TPB = 480; BEAT = 60 / BPM
mid = mido.MidiFile(ticks_per_beat=TPB)
EV = {}
def note(ch, b, dur, pitch, vel):
    vel = max(1, min(127, int(vel)))
    EV.setdefault(ch, []).append((int(b * TPB), 1, pitch, vel)); EV.setdefault(ch, []).append((int((b + dur) * TPB), 0, pitch, 0))
def cc(ch, b, ctl, v):
    EV.setdefault(ch, []).append((int(b * TPB), 2, ctl, int(v)))

D = 50  # D3
H = {'D': 0, 'Eb': 1, 'F#': 4, 'G': 5, 'A': 7, 'Bb': 8, 'C': 10}
END = 97          # beats (58.2 s)
HIT = 82.5        # 49.5 s
CUTS = [6, 10, 16, 23, 30, 37, 45, 53, 59, 64, 69, 78]
def sect(b):
    if b < 6: return 'intro'
    if b < 16: return 'build'
    if b < 45: return 'groove'
    if b < 59: return 'qc'
    if b < 64: return 'light'
    if b < 69: return 'thin'
    if b < 78: return 'search'
    if b < HIT: return 'riser'
    return 'end'

# chords per 4-beat bar (root offsets from D): i, bVI, bVII, i ...
PROG = [0, 0, -4, -2]
# 1 warm pad (strings ensemble 2 / pad), whole film
for bar in range(0, 25):
    b = bar * 4
    if b >= END: break
    r = PROG[bar % 4]
    s = sect(b)
    vel = {'intro': 46, 'build': 52, 'groove': 58, 'qc': 56, 'light': 50, 'thin': 44, 'search': 50, 'riser': 62, 'end': 0}[s]
    if s == 'end': continue
    for p in (D + r, D + r + (4 if r == 0 else 3), D + r + 7, D + 12 + r):
        note(3, b, 3.95, p, vel)
# 0 strings ostinato
ost = [0, 7, 0, 1, 0, 7, 8, 7]
b = 6.0
while b < HIT - 0.01:
    s = sect(b)
    if s in ('thin',):
        b += 0.5; continue
    step = 0.25 if s in ('groove', 'qc', 'riser') else 0.5
    i = int(round(b / step))
    iv = ost[i % len(ost)]
    v = {'build': 62, 'groove': 74, 'qc': 78, 'light': 60, 'search': 56, 'riser': 70 + (b - 78) * 9}[s]
    if i % 4 == 0: v += 12
    note(0, b, step * 0.8, D + 12 + iv, v)
    b += step
# 1 bass, one note per bar, plus the hit
for bar in range(0, 21):
    b = bar * 4
    if b < 6 or b >= HIT: continue
    if sect(b) == 'thin': continue
    note(1, b, 3.9, D - 12 + PROG[bar % 4], 92)
note(1, HIT, 6, D - 12, 118); note(1, HIT, 6, D - 24, 110)
# 2 plucked melody (oud colour) in the groove and the search
mel = [(0, 'A', 1), (1, 'Bb', 0.5), (1.5, 'A', 0.5), (2, 'G', 0.5), (2.5, 'F#', 0.5), (3, 'Eb', 1),
       (4, 'D', 0.5), (4.5, 'Eb', 0.5), (5, 'F#', 0.5), (5.5, 'G', 0.5), (6, 'A', 2),
       (8, 'C', 0.5), (8.5, 'Bb', 0.5), (9, 'A', 0.5), (9.5, 'G', 0.5), (10, 'F#', 0.75), (10.75, 'G', 0.25), (11, 'A', 1),
       (12, 'Bb', 0.5), (12.5, 'A', 0.5), (13, 'G', 0.5), (13.5, 'F#', 0.5), (14, 'Eb', 0.5), (14.5, 'F#', 0.5), (15, 'D', 1)]
for start in (16, 32):
    for st, n, du in mel:
        bb = start + st
        if bb >= 45: break
        note(2, bb, min(du, 0.5), D + 12 + H[n], 96)
        if du >= 1:
            for k in range(1, int(du * 4)): note(2, bb + k * 0.25, 0.2, D + 12 + H[n], 64)
for k, (st, n) in enumerate([(69, 'D'), (70, 'F#'), (71, 'A'), (72, 'C'), (73, 'A'), (74, 'F#'), (75, 'G'), (76, 'A')]):
    note(2, st, 0.9, D + 12 + H[n], 80)
# 4 bells: first kick, gauge ticks, locks, result, logo
for bb, p, v in [(0, 24 + 7, 70), (6, 24, 84), (16, 24 + 7, 80), (46, 24 + 12, 70), (47, 24 + 12, 74), (48, 24 + 12, 78), (49, 24 + 7, 96),
                 (75, 24 + 7, 96), (HIT, 24, 110), (HIT, 24 + 7, 100), (HIT + 4, 24 + 12, 70)]:
    note(4, bb, 3, D + p, v)
# 5 low strings swell in the riser
for k in range(int(HIT - 78) * 2):
    note(5, 78 + k * 0.5, 0.5, D - 12 + 7, 50 + k * 7)
# 9 percussion (GM): 36 kick, 41 low tom, 45 mid tom, 39 clap, 64 low conga, 63 high conga, 54 tambourine, 49 crash
for c in CUTS:
    note(9, c, 0.5, 36, 112)
for bb in range(16, 77):
    s = sect(bb)
    if s in ('thin', 'search', 'light') and bb % 4: continue
    if s in ('groove', 'qc'):
        note(9, bb, 0.2, 36, 108 if bb % 2 == 0 else 78)
        note(9, bb + 0.5, 0.2, 63, 70); note(9, bb + 0.75, 0.2, 64, 64)
        if bb % 4 == 3: note(9, bb + 0.5, 0.2, 39, 72)
        if s == 'qc':
            for q in range(4): note(9, bb + q * 0.25, 0.1, 54, 46 + (18 if q == 2 else 0))
    elif s in ('light', 'search'):
        note(9, bb, 0.2, 64, 60)
for q in range(16):
    note(9, 78 + q * 0.25, 0.1, 45 if q % 2 else 41, 60 + q * 3)
note(9, HIT, 2, 49, 120); note(9, HIT, 1, 36, 127); note(9, HIT, 1, 41, 110)
# expression: open the filter after the intro
progs = {0: (48, 'strings'), 1: (43, 'contrabass'), 2: (24, 'pluck'), 3: (49, 'pad'), 4: (14, 'bell'), 5: (44, 'tremolo'), 9: (0, 'drums')}
first = True
for ch in sorted(EV):
    t = mido.MidiTrack(); mid.tracks.append(t)
    t.append(mido.MetaMessage('track_name', name=progs[ch][1]))
    if first: t.append(mido.MetaMessage('set_tempo', tempo=mido.bpm2tempo(BPM))); first = False
    if ch != 9: t.append(mido.Message('program_change', channel=ch, program=progs[ch][0], time=0))
    t.append(mido.Message('control_change', channel=ch, control=91, value=50 if ch != 9 else 25, time=0))
    last = 0
    for tick, on, p, v in sorted(EV[ch], key=lambda e: (e[0], e[1] if e[1] != 2 else -1)):
        if on == 2: msg = mido.Message('control_change', channel=ch, control=p, value=v, time=tick - last)
        else: msg = mido.Message('note_on' if on else 'note_off', channel=ch, note=p, velocity=v, time=tick - last)
        t.append(msg); last = tick
mid.save(sys.argv[1] if len(sys.argv) > 1 else 'film.mid')
print('beats', END, 'seconds', END * BEAT)
