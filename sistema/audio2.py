import os
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt
import plantilla2 as R

SR = 44100
T = R.TOTAL
N = int(T * SR) + SR
rng = np.random.default_rng(3)
t = np.arange(N) / SR
out = np.zeros((N, 2))

def note(m):
    return 440.0 * 2 ** ((m - 69) / 12)

def add(sig, start, gain=1.0, pan=0.0):
    i = int(start * SR)
    j = min(N, i + len(sig))
    if i >= N:
        return
    s = sig[: j - i] * gain
    out[i:j, 0] += s * (1 - pan) * 0.5 ** 0.5 * 1.2
    out[i:j, 1] += s * (1 + pan) * 0.5 ** 0.5 * 1.2

def env(n, a, r):
    e = np.ones(n)
    na, nr = int(a * SR), int(r * SR)
    e[:na] = np.linspace(0, 1, na)
    e[-nr:] *= np.linspace(1, 0, nr)
    return e

def bp(x, lo, hi):
    return sosfilt(butter(2, [lo, hi], btype="band", fs=SR, output="sos"), x)

def lp(x, f):
    return sosfilt(butter(2, f, btype="low", fs=SR, output="sos"), x)

# ---- music: 96 bpm, Fmaj7 - Dm9 - Bbmaj7 - C6, soft pad + bell arpeggio + shaker
MUSICAS = {
    'suave': (84, [[50, 54, 57, 61], [47, 50, 54, 57], [43, 47, 50, 54], [45, 49, 52, 54]]),
    'alegre': (104, [[48, 52, 55, 59], [45, 48, 52, 55], [41, 45, 48, 52], [43, 47, 50, 53]]),
    'misterio': (76, [[45, 48, 52, 55], [41, 45, 48, 52], [43, 46, 50, 53], [40, 44, 47, 50]]),
    'elegante': (92, [[53, 57, 60, 64], [50, 53, 57, 60], [46, 50, 53, 57], [48, 52, 55, 57]]),
}
bpm, _CH = MUSICAS.get(R.GUION.get('musica', 'suave'), MUSICAS['suave'])
beat = 60 / bpm
bar = beat * 4
chords = _CH
nbars = int(np.ceil(T / bar))
for b in range(nbars):
    ch = chords[b % 4]
    n = int(bar * SR * 1.15)
    tt = np.arange(n) / SR
    pad = np.zeros(n)
    for m in ch:
        f = note(m)
        pad += np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * 2 * f * tt + 0.3) + 0.15 * np.sin(2 * np.pi * f * 1.003 * tt)
    pad = lp(pad, 1800) * env(n, 0.6, 0.8)
    add(pad / len(ch), b * bar, 0.16)
    # bass
    f = note(ch[0] - 12)
    nb = int(bar * SR)
    tb = np.arange(nb) / SR
    bass = np.sin(2 * np.pi * f * tb) * np.exp(-tb * 1.2)
    add(bass, b * bar, 0.22)
    # bell arpeggio in eighths
    arp = [ch[i % len(ch)] + 12 for i in (0, 1, 2, 3, 2, 1, 2, 3)]
    for k, m in enumerate(arp):
        nn = int(0.9 * SR)
        tn = np.arange(nn) / SR
        f = note(m)
        bell = (np.sin(2 * np.pi * f * tn) + 0.35 * np.sin(2 * np.pi * 2.76 * f * tn) * np.exp(-tn * 6)) * np.exp(-tn * 3.5)
        add(bell, b * bar + k * beat / 2, 0.07, pan=0.35 if k % 2 else -0.35)
    # shaker on off-beats
    for k in range(8):
        nn = int(0.08 * SR)
        sh = bp(rng.standard_normal(nn), 5000, 11000) * np.exp(-np.arange(nn) / SR * 60)
        add(sh, b * bar + k * beat / 2 + beat / 4, 0.05 if k % 2 else 0.03, pan=0.2)
    # soft kick on beats 1 and 3
    for k in (0, 2):
        nn = int(0.3 * SR)
        tk = np.arange(nn) / SR
        kick = np.sin(2 * np.pi * (50 + 80 * np.exp(-tk * 30)) * tk) * np.exp(-tk * 9)
        add(kick, b * bar + k * beat, 0.25)

# fade music in/out
fade = np.ones(N)
fade[: int(0.8 * SR)] = np.linspace(0, 1, int(0.8 * SR))
end_i = int(T * SR)
fade[end_i - int(1.5 * SR): end_i] = np.linspace(1, 0, int(1.5 * SR))
fade[end_i:] = 0
out *= fade[:, None]

# ---- sound effects ----
def whoosh(d=0.6):
    n = int(d * SR)
    x = rng.standard_normal(n)
    y = np.zeros(n)
    seg = 512
    for s in range(0, n, seg):
        k = s / n
        fc = 300 + 3500 * np.sin(np.pi * k)
        y[s:s + seg] = bp(x[s:s + seg], fc * 0.7, min(fc * 1.4, 20000))
    return y * np.sin(np.pi * np.linspace(0, 1, n)) ** 2

def chime(base=84):
    nn = int(1.4 * SR)
    tn = np.arange(nn) / SR
    s = np.zeros(nn)
    for k, m in enumerate((base, base + 4, base + 7, base + 12)):
        d = int(k * 0.06 * SR)
        f = note(m)
        s[d:] += (np.sin(2 * np.pi * f * tn[: nn - d]) * np.exp(-tn[: nn - d] * 4))
    return s

def sizzle(d):
    n = int(d * SR)
    x = bp(rng.standard_normal(n), 2500, 9000)
    crack = (rng.random(n) > 0.9993) * rng.standard_normal(n) * 6
    return (x * 0.6 + lp(crack, 4000)) * env(n, 0.15, 0.3)

def pour(d):
    n = int(d * SR)
    x = lp(rng.standard_normal(n), 700)
    mod = 0.7 + 0.3 * np.sin(2 * np.pi * 7 * np.arange(n) / SR)
    return x * mod * env(n, 0.2, 0.4)

def plop():
    nn = int(0.15 * SR)
    tn = np.arange(nn) / SR
    return np.sin(2 * np.pi * (500 - 1800 * tn) * tn) * np.exp(-tn * 30)

def hum(d):
    n = int(d * SR)
    tn = np.arange(n) / SR
    return (np.sin(2 * np.pi * 90 * tn) + 0.5 * np.sin(2 * np.pi * 180 * tn) * (0.6 + 0.4 * np.sin(2 * np.pi * 3 * tn))) * env(n, 0.3, 0.4)


def tick():
    nn = int(0.05 * SR); tn = np.arange(nn) / SR
    return np.sin(2 * np.pi * 1600 * tn) * np.exp(-tn * 120)

def ding_ok():
    nn = int(1.0 * SR); tn = np.arange(nn) / SR
    s = np.zeros(nn)
    for k, m in enumerate((84, 88, 91, 96)):
        d = int(k * 0.07 * SR); f = note(m)
        s[d:] += np.sin(2 * np.pi * f * tn[: nn - d]) * np.exp(-tn[: nn - d] * 5)
    return s

def clink():
    nn = int(0.4 * SR); tn = np.arange(nn) / SR
    return (np.sin(2 * np.pi * 3100 * tn) + 0.6 * np.sin(2 * np.pi * 4700 * tn)) * np.exp(-tn * 18)

def rattle(d):
    n = int(d * SR); tn = np.arange(n) / SR
    out_ = np.zeros(n)
    for k in range(int(d * 14)):
        i = int(k / 14 * SR)
        c = clink()[: max(0, min(len(clink()), n - i))] * 0.5
        out_[i:i + len(c)] += c
    return out_ * np.linspace(1, 0.2, n)

def screw(d):
    n = int(d * SR)
    x = np.zeros(n)
    for k in range(int(d * 10)):
        i = int(k / 10 * SR); nn = int(0.03 * SR)
        x[i:i + nn] += bp(rng.standard_normal(nn), 1500, 6000) * np.exp(-np.arange(nn) / SR * 80)
    return x


st = R.starts
tipos = [d["tipo"] for d in R.GUION["escenas"]]
for i, s0 in enumerate(st[1:]):
    add(whoosh(), s0 - 0.2, 0.2, pan=-0.3 if i % 2 else 0.3)
add(chime(88), st[0] + 0.4, 0.07)
fx = [lambda s0: add(hum(7.0), s0 + 0.3, 0.06), lambda s0: add(pour(6.0) * 0.6, s0 + 0.5, 0.12),
      lambda s0: [add(plop(), s0 + 0.8 + k * 1.2, 0.1) for k in range(5)],
      lambda s0: [add(clink(), s0 + 1.5 + k * 2.0, 0.12) for k in range(3)]]
nv = 0
for i, (tp, s0) in enumerate(zip(tipos, st)):
    if tp == "quiz":
        for k in range(5):
            add(tick(), s0 + 0.8 + k * 1.0, 0.35)
            add(tick(), s0 + 1.3 + k * 1.0, 0.18)
        add(ding_ok(), s0 + 5.8, 0.16)
    elif tp == "video" and i > 0:
        fx[nv % len(fx)](s0)
        nv += 1
    elif tp in ("final", "final2"):
        for k in range(8):
            add(chime(96 + (k % 4) * 2), s0 + 0.4 + k * 0.35, 0.03, pan=-0.6 + k * 0.17)
        add(chime(84), s0 + 1.2, 0.10)

out = out[: int(T * SR)]
# ---- sonido real de los clips (ASMR) + música más baja
import subprocess as _sp
out *= 0.30
real = np.zeros_like(out)
for d, s0, (f, dur) in zip(R.GUION["escenas"], st, R.SCENES):
    if d["tipo"] not in ("plano", "final2"):
        continue
    ini = d.get("inicio", 2.0 if d["tipo"] == "final2" else 0.0)
    raw = _sp.run(["ffmpeg", "-v", "error", "-ss", str(ini), "-t", str(dur), "-i", R.SRC + "v_" + d["clip"] + ".mp4",
                   "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True).stdout
    a = np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).astype(np.float64)
    if len(a) == 0:
        continue
    rms = np.sqrt(np.mean(a ** 2)) + 1e-9
    a = a * min(0.12 / rms, 6.0)
    n = len(a); fd = int(0.08 * SR)
    e = np.ones(n); e[:fd] = np.linspace(0, 1, fd); e[-fd:] = np.linspace(1, 0, fd)
    i = int(s0 * SR); j = min(len(real), i + n)
    real[i:j] += a[: j - i] * e[: j - i, None]
out += real

out /= np.max(np.abs(out)) / 0.85
wavfile.write(os.environ.get("AUDIO_OUT", "audio.wav"), SR, (out * 32767).astype(np.int16))
print("ok", len(out) / SR)
