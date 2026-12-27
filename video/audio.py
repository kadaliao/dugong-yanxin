"""合成配乐和音效，再和旁白混音，输出 out/mix.wav。全部由程序生成，没有外部素材。"""
import json, math, subprocess, pathlib
import numpy as np
D = pathlib.Path(__file__).parent; SR = 48000; T = 93.0; N = int(SR * T); rng = np.random.default_rng(7); t = np.arange(N) / SR
cues = json.load(open(D / 'cues.json'))

def fft_band(x, lo, hi, soft=0.35):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); g = 1 / (1 + (np.maximum(f, 1) / hi) ** (2 / soft)) * (1 / (1 + (lo / np.maximum(f, 1)) ** (2 / soft)) if lo else 1)
    return np.fft.irfft(X * g, len(x))
def curve(ks): return np.interp(t, [k[0] for k in ks], [k[1] for k in ks])
def put(buf, at, x, g=1.0):
    i = int(at * SR); n = min(len(x), N - i)
    if n > 0: buf[i:i + n] += x[:n] * g
hz = lambda m: 440 * 2 ** ((m - 69) / 12)

# —— 配乐：慢速铺底，四个和弦循环；上面零星几颗拨弦 ——
CH = [[38, 57, 62, 64, 69], [34, 58, 62, 65, 69], [41, 57, 60, 64, 69], [36, 55, 62, 64, 67]]; BAR = 93 / 12
pad = [np.zeros(N), np.zeros(N)]
for b in range(12):
    ch = CH[b % 4] if b < 11 else [38, 57, 62, 66, 69]; a = b * BAR; L = BAR + 3.2; n = int(L * SR); x = np.arange(n) / SR
    env = np.clip(x / 2.4, 0, 1) ** 1.5 * np.clip((L - x) / 3.2, 0, 1) ** 1.3
    for j, m in enumerate(ch):
        for side in (0, 1):
            w = sum(np.sin(2 * np.pi * hz(m) * h * (1 + (0.0011 if side else -0.0011) * (j + 1) / 3) * x + rng.uniform(0, 6.28)) / h ** 2.1 for h in range(1, 6 if j else 3))
            put(pad[side], a, w * env * (1 + 0.14 * np.sin(2 * np.pi * (0.11 + 0.03 * j) * x + side)), 0.055 if j else 0.1)
def pluck(m, dur=3.0):
    n = int(dur * SR); x = np.arange(n) / SR; f = hz(m)
    return sum(np.sin(2 * np.pi * f * h * (1 + 0.0004 * h * h) * x) * np.exp(-x * (1.7 + 1.5 * h)) / h ** 1.35 for h in range(1, 8)) * np.clip(x / 0.004, 0, 1)
for b in range(12):
    ch = CH[b % 4] if b < 11 else [38, 57, 62, 66, 69]
    for q, k in ((0.0, 4), (1.5, 2), (2.5, 3), (4.0, 1), (5.5, 2)):
        if b in (0,) or (b == 10 and q > 2): continue
        at = b * BAR + q * BAR / 8 * 1.333; p = pluck(ch[k] + 12); pan = 0.5 + 0.28 * math.sin(b * 1.7 + q)
        for side, g in ((0, 1 - pan), (1, pan)): put(pad[side], at, p, 0.075 * g); put(pad[side], at + 0.31, p, 0.02 * (1 - g))
fade = curve([(0, 0), (2.0, 1), (88.5, 1), (92.8, 0)]); dark = curve([(0, 0), (81.35, 0), (81.9, 1), (93, 1)])
music = [(p * (1 - dark) + fft_band(p, 0, 650) * 1.25 * dark) * fade for p in pad]

# —— 钻探声：响度跟着滚动速度走，到断口就停 ——
fx = np.zeros(N); noise = rng.standard_normal(N)
ks = [(14.7, 0), (16.0, 0.35), (22.9, 1), (23.9, 1.08), (26.7, 1.2), (30.6, 3.2), (31.4, 3.2)]
v = np.zeros(N)
for (a, x0), (b, x1) in zip(ks, ks[1:]):
    m = (t >= a) & (t < b); u = (t[m] - a) / (b - a); v[m] = (x1 - x0) / (b - a) * (np.pi / 2) * np.sin(np.pi * u)
v[(t > 23.3) & (t < 26.75)] = 0; k = int(0.12 * SR); v = np.convolve(v, np.hanning(k) / np.hanning(k).sum(), 'same'); v /= v.max()
fx += fft_band(noise, 170, 900) * v ** 0.75 * 0.17 + fft_band(rng.standard_normal(N), 34, 85) * v ** 0.6 * 0.42
ph = np.cumsum(v) / SR * 34; hits = np.flatnonzero(np.diff(np.floor(ph)) > 0)
for i in hits: n = int(0.05 * SR); x = np.arange(n) / SR; put(fx, i / SR, np.sin(2 * np.pi * rng.uniform(700, 1300) * x) * np.exp(-x * 130), 0.05)
# 开场：越压越紧的低声，落成一声闷响
sw = curve([(0, 0), (7.4, 0), (11.6, 1), (12.55, 0.1), (12.7, 0), (93, 0)]); fx += fft_band(rng.standard_normal(N), 60, 420) * sw ** 1.6 * 0.24
x = np.arange(int(1.6 * SR)) / SR; put(fx, 12.55, np.sin(2 * np.pi * (46 * x + 26 * (1 - np.exp(-x * 14)) / 14)) * np.exp(-x * 4.2) * np.clip(x / 0.004, 0, 1), 0.42)
x = np.arange(int(0.09 * SR)) / SR; click = (np.sin(2 * np.pi * 1850 * x) * np.exp(-x * 190) + 0.5 * np.sin(2 * np.pi * 620 * x) * np.exp(-x * 90)) * np.clip(x / 0.0008, 0, 1)
for a in (33.5, 35.0, 43.0, 48.8, 72.95): put(fx, a, click, 0.13)
for a in (73.5, 73.85, 75.9): put(fx, a, click[::1] * np.exp(-x * 60), 0.09)
for a in (63.72, 66.34, 68.4):
    n = int(0.7 * SR); y = np.arange(n) / SR; put(fx, a - 0.05, fft_band(rng.standard_normal(n), 250, 1500) * np.sin(np.pi * np.clip(y / 0.62, 0, 1)) ** 2, 0.085)
put(fx, 81.33, click, 0.3); put(fx, 81.40, click * np.exp(-x * 30), 0.2); y = np.arange(int(0.5 * SR)) / SR; put(fx, 81.33, np.sin(2 * np.pi * 92 * y) * np.exp(-y * 16), 0.16)

# —— 旁白 ——
vo = np.zeros(N)
for l in cues['voices']:
    raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', D / f"vo/{l['id']}.wav", '-af', 'highpass=f=70,equalizer=f=250:t=q:w=1:g=-1.5,equalizer=f=4200:t=q:w=1.2:g=1.5,acompressor=threshold=-20dB:ratio=2.2:attack=12:release=160', '-ar', str(SR), '-ac', '1', '-f', 'f32le', '-'])
    s = np.frombuffer(raw, np.float32).astype(float); put(vo, l['start'], s * 0.115 / np.sqrt(np.mean(s[np.abs(s) > 0.01] ** 2)))
env = np.convolve(np.abs(vo), np.ones(4800) / 4800, 'same'); duck = 1 - 0.5 * np.clip(env / 0.03, 0, 1); k = int(0.35 * SR); duck = np.convolve(duck, np.hanning(k) / np.hanning(k).sum(), 'same')
MUSIC, FX = 0.34, 0.62; out = np.stack([vo + music[i] * MUSIC * duck + fx * FX * (0.55 + 0.45 * duck) for i in (0, 1)], 1); end = np.clip((T - t) / 1.2, 0, 1); out *= end[:, None]
print('峰值', np.abs(out).max().round(3), '旁白RMS', np.sqrt(np.mean(vo[vo != 0] ** 2)).round(3), '配乐RMS', np.sqrt(np.mean((music[0] * MUSIC) ** 2)).round(4), '音效RMS(钻探段)', np.sqrt(np.mean((fx[int(28 * SR):int(30 * SR)] * FX) ** 2)).round(4))
p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'pcm_s24le', D / 'out/mix-raw.wav'], stdin=subprocess.PIPE); p.communicate(out.astype(np.float32).tobytes())
flt = 'loudnorm=I=-16:TP=-1.5:LRA=11'
r = subprocess.run(['ffmpeg', '-hide_banner', '-i', D / 'out/mix-raw.wav', '-af', flt + ':print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr; m = json.loads(r[r.rindex('{'):r.rindex('}') + 1])
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', D / 'out/mix-raw.wav', '-af', f"{flt}:linear=true:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}", '-ar', '48000', '-c:a', 'pcm_s24le', D / 'out/mix.wav'], check=True)
print('响度', m['input_i'], '→ -16 LUFS')
