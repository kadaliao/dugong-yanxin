"""在维基共享资源为每个事件找候选照片，拼成带编号的对照表。
uv run --with pillow python scripts/photos_search.py . <输出目录> <主题...>"""
import json, sys, pathlib, urllib.request, urllib.parse, io, re, concurrent.futures as cf, html
from PIL import Image, ImageDraw, ImageFont
root, out, slugs = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), sys.argv[3:]
UA = {'User-Agent': 'photo-credit-tool/1.0 (static site build script)'}
OK = re.compile(r'^(CC0|CC BY( |-SA )[\d.]+|Public domain|PD|No restrictions|CC-BY)', re.I)
strip = lambda s: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', s or ''))).strip()
import time
CACHE = root/'.research/photo_cats_cache.json'; C = json.loads(CACHE.read_text()) if CACHE.exists() else {}
last = [0.0]
def get(u, gap=1.3):
    for k in range(5):
        time.sleep(max(0, last[0] + gap - time.time())); last[0] = time.time()
        try: return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=15).read()
        except urllib.error.HTTPError as e:
            if e.code != 429: raise
            w = min(60, int(e.headers.get('Retry-After') or 0) or 8 * 2 ** k); print('限流，等', w, '秒', flush=True); time.sleep(w)
    raise RuntimeError('一直限流')
def rows(j):
    r = []
    for pg in j.get('query', {}).get('pages', {}).values():
        if 'imageinfo' not in pg: continue
        i = pg['imageinfo'][0]; m = i.get('extmetadata', {}); lic = strip(m.get('LicenseShortName', {}).get('value'))
        if i['mime'] != 'image/jpeg' or i['width'] < 1100 or not 1.15 < i['width'] / i['height'] < 2.4 or not OK.match(lic): continue
        r.append(dict(title=pg['title'], thumb=i['thumburl'], url=i['url'], page=i['descriptionurl'], license=lic, licenseUrl=strip(m.get('LicenseUrl', {}).get('value')), author=strip(m.get('Artist', {}).get('value'))[:80], desc=strip(m.get('ImageDescription', {}).get('value'))[:160], date=strip(m.get('DateTimeOriginal', {}).get('value'))[:20]))
    return r
def category(q):
    if q in C: return C[q]
    p = dict(action='query', format='json', generator='categorymembers', gcmtitle='Category:' + q, gcmtype='file', gcmlimit=50, prop='imageinfo', iiprop='url|extmetadata|size|mime', iiurlwidth=250, maxlag=5)
    for k in range(4):
        j = json.loads(get('https://commons.wikimedia.org/w/api.php?' + urllib.parse.urlencode(p), .9))
        if 'error' not in j: break
        print('接口繁忙', q, j['error']['code'], flush=True); time.sleep(5 * (k + 1))
    else: return []
    C[q] = rows(j); CACHE.write_text(json.dumps(C, ensure_ascii=False)); return C[q]
CATS = json.loads((root/'scripts/photo_cats.json').read_text())
F = ImageFont.truetype('/System/Library/Fonts/STHeiti Medium.ttc', 15)
import urllib.error, threading
def thumb(u):
    for k in range(3):
        try: return Image.open(io.BytesIO(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=12).read())).convert('RGB')
        except urllib.error.HTTPError as e:
            if e.code != 429: return None
            time.sleep(5 * (k + 1))
        except Exception: pass
    return None
def one(slug):
    j = json.loads((root/'.research/themes'/f'{slug}.json').read_text()); allc = {}
    for r, e in enumerate(j['events']):
        seen, c = set(), []
        for q in CATS[slug][r]:
            for x in category(q)[:: max(1, len(category(q)) // 5)]:
                if x['title'] not in seen: seen.add(x['title']); c.append(x)
        allc[e['name']] = c[:7]
    jobs = [(r, k, x) for r, c in enumerate(allc.values()) for k, x in enumerate(c)]
    with cf.ThreadPoolExecutor(4) as ex: ims = list(ex.map(lambda t: thumb(t[2]['thumb']), jobs))
    W = Image.new('RGB', (1500, 215 * len(allc)), 'white'); d = ImageDraw.Draw(W)
    for r, e in enumerate(j['events']): d.text((6, r * 215 + 3), f"{e['name']}  {e['date']}  {e['place']}", fill='black', font=F)
    for (r, k, x), im in zip(jobs, ims):
        if im: im.thumbnail((208, 150)); W.paste(im, (k * 213 + 4, r * 215 + 24))
        d.text((k * 213 + 4, r * 215 + 176), f"{k} {x['title'][5:]}"[:22], fill='#b00', font=F); d.text((k * 213 + 4, r * 215 + 194), x['license'][:14] + ' ' + x['date'][:10], fill='#666', font=F)
    W.save(out/f'{slug}.jpg', quality=82); (out/f'{slug}.json').write_text(json.dumps(allc, ensure_ascii=False)); return slug, [len(v) for v in allc.values()], '缩略图缺', sum(i is None for i in ims), f'{time.time()-T0:.0f}s'
T0 = time.time()
import urllib.error
for g in slugs: print(*one(g), flush=True)
