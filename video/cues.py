"""按旁白里的停顿给字幕对时间：先按字数估，再吸附到最近的停顿。输出 cues.json"""
import json, re, subprocess, pathlib
D = pathlib.Path(__file__).parent; cues, voices = [], []
for l in json.load(open(D / 'script.json')):
    f = D / f"vo/{l['id']}.wav"
    dur = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f]))
    log = subprocess.run(['ffmpeg', '-hide_banner', '-i', f, '-af', 'silencedetect=noise=-36dB:d=0.14', '-f', 'null', '-'], capture_output=True, text=True).stderr
    st = [float(x) for x in re.findall(r'silence_start: ([\d.]+)', log)]; en = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', log)]
    gaps = [(a, b) for a, b in zip(st, en) if a > 0.3 and b < dur - 0.2]
    tot, acc, at = sum(w for _, w in l['parts']), 0, 0.0
    for i, (text, w) in enumerate(l['parts']):
        acc += w; end = dur + 0.25; nxt = dur
        if i < len(l['parts']) - 1:
            est = dur * acc / tot; left = [g for g in gaps if g[0] > at + 0.5]
            g = min(left, key=lambda g: abs((g[0] + g[1]) / 2 - est) - 1.2 * (g[1] - g[0]), default=None)
            nxt, end = (g[1] - 0.05, g[1] - 0.05) if g and abs((g[0] + g[1]) / 2 - est) < 1.6 else (est, est)
        cues.append({'a': round(l['start'] + at, 3), 'b': round(l['start'] + end, 3), 't': text}); at = nxt
    voices.append({'id': l['id'], 'start': l['start'], 'end': round(l['start'] + dur, 3)})
json.dump({'cues': cues, 'voices': voices}, open(D / 'cues.json', 'w'), ensure_ascii=False, indent=1)
for v in voices: print(v)
for c in cues: print(f"{c['a']:6.2f} {c['b']:6.2f}  {c['t']}")
