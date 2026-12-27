"""把朱雀仿宋压窄成工程图用的长仿宋，并只保留网站标题会用到的字。
uv run --with fonttools --with brotli python scripts/build_font.py .   (每次文案变动后重跑)"""
import sys, pathlib, json, re
from fontTools.ttLib import TTFont
from fontTools import subset
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.transformPen import TransformPen
root = pathlib.Path(sys.argv[1]); X = 0.76
chars = set(map(chr, range(0x20, 0x7f))) | set('，。、；：？！“”‘’（）《》〈〉【】…—·％°×＋－／～￥')
for p in (root/'src').rglob('*'):
    if p.suffix in ('.astro', '.ts'): chars |= set(p.read_text(errors='ignore'))
E = {e['id']: e for e in json.loads((root/'src/data/episodes.json').read_text())}
for n in ('stops', 'method', 'turns'): chars |= set((root/f'src/data/{n}.json').read_text())
for p in (root/'src/data/themes').glob('*.json'):      # 只收用长仿宋显示的字段
    j = json.loads(p.read_text()); chars |= set(j['name'] + j['oneLine'])
    for a in j['arguments']: chars |= set(a['claim'] + ((a.get('quote') or {}).get('text') or ''))
    for e in j['events']: chars |= set(e['name'])
    for i in j['essential']: chars |= set(E[i]['t'])
f = TTFont(root/'art/font/zhuque/ZhuqueFangsong-Regular.ttf')
o = subset.Options(); o.layout_features = ['kern', 'locl', 'ccmp']; o.name_IDs = ['*']; o.notdef_outline = True; o.hinting = False
s = subset.Subsetter(o); s.populate(unicodes=[ord(c) for c in chars if ord(c) > 31]); s.subset(f)
gs = f.getGlyphSet(); g = f['glyf']; new = {}
for n in f.getGlyphOrder():
    pen = TTGlyphPen(None)
    from fontTools.pens.recordingPen import DecomposingRecordingPen
    r = DecomposingRecordingPen(gs); gs[n].draw(r); r.replay(TransformPen(pen, (X, 0, 0, 1, 0, 0))); new[n] = pen.glyph()
for n, gl in new.items(): g[n] = gl
for n, (w, l) in list(f['hmtx'].metrics.items()):
    gl = g[n]; gl.recalcBounds(g); f['hmtx'].metrics[n] = (round(w * X), getattr(gl, 'xMin', 0) if gl.numberOfContours else 0)
for t in ('GPOS', 'GSUB', 'vhea', 'vmtx', 'VORG'):
    if t in f: del f[t]
for rec in f['name'].names:
    if rec.nameID in (1, 4, 16): rec.string = 'Yanxin Long Fangsong'
    if rec.nameID == 6: rec.string = 'YanxinLongFangsong'
f.flavor = 'woff2'; out = root/'public/fonts/yanxin-fangsong.woff2'; f.save(out)
print('字形', len(new), '大小', out.stat().st_size // 1024, 'KB')
