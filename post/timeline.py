# Which 2D overlay sits on which frame, with what opacity and lift (shared by the overlay check and the assembly).
# Caption timings as v2 Film2.tsx: in at cut + 0.3 s (0.6 s for B0), out over the last 0.3 s before the next cut.
FPS = 25
CUT = [0.0, 3.6, 6.0, 9.6, 13.8, 18.0, 22.2, 27.0, 31.8, 35.4, 38.4, 41.4, 46.8, 49.51]
LOGO, LINE, DESC, END = 49.51, 50.41, 54.61, 58.21
NFRAMES = 1456           # 0..1455 (58.24 s)
LAST3D = round(LOGO * FPS) - 1   # 1237
GREEN = (0x35, 0x41, 0x31)

def ramp(t, a, d):
    if d <= 0: return 1.0 if t >= a else 0.0
    x = max(0.0, min(1.0, (t - a) / d)); return x * x * (3 - 2 * x)

def overlays(f):
    """[(name, alpha, dy_px)] for frame f, bottom to top. A name with '@x' carries a left-to-right reveal (0..1)."""
    t = f / FPS; out = []
    if 38.4 <= t < 41.4:   # B10: the emotion curve draws on, markers drop on 39.6 and 40.2 (v2)
        k = 1 - ramp(t, 41.1, 0.3)
        out.append(('EMO@%.3f' % (0.08 + 0.54 * ramp(t, 38.6, 2.0)), k, 0))   # the curve runs from x 160 to 1180
        out.append(('MK1', ramp(t, 39.6, 0.25) * k, int(round(16 * (1 - ramp(t, 39.6, 0.25)))))); out.append(('MK2', ramp(t, 40.2, 0.25) * k, int(round(16 * (1 - ramp(t, 40.2, 0.25))))))
    if t < 3.6 and t >= 0.6: out.append(('BRK', 1.0, 0))
    if 10.2 <= t < 11.4: out.append(('SDH1', ramp(t, 10.2, 0.12), 0))
    if 11.4 <= t < 13.8: out.append(('SDH2', 1.0, 0))
    if 19.2 <= t < 22.2:
        k = ramp(t, 19.2, 0.3) * (1 - ramp(t, 21.9, 0.3))
        out.append(('OST0', k * (1 - ramp(t, 19.8, 0.3)), 0)); out.append(('OST1', k * ramp(t, 19.8, 0.3), 0))
    for i in range(13):
        a = CUT[i] + (0.6 if i == 0 else 0.3); b = CUT[i + 1]
        if a - 0.01 <= t < b:
            kin = ramp(t, a, 0.4); kout = ramp(t, b - 0.3, 0.3)
            out.append(('C%02d' % (i + 1), kin * (1 - kout), int(round(14 * (1 - kin) - 12 * kout))))
    if t >= LOGO:
        k = ramp(t, LOGO, 0.6) * (1 - ramp(t, END - 1.2, 1.2))
        e2 = ramp(t, LINE, 0.5); e3 = ramp(t, DESC, 0.5)
        out.append(('E1', k * (1 - e2), 0)); out.append(('E2', k * e2 * (1 - e3), 0)); out.append(('E3', k * e3, 0))
    return [o for o in out if o[1] > 0.002]

def dip(f):
    """Amount of brand green laid over the 3D picture: the dip before the end card."""
    t = f / FPS
    if f > LAST3D: return 1.0
    return ramp(t, LOGO - 0.32, 0.3)
