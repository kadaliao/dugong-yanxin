"""按 picks.json 下载选中的照片，压成 WebP，并写出 src/data/photos.json（含作者和授权）。
uv run --with pillow python scripts/photos_get.py . <候选目录>
picks.json: {"主题/事件": 编号 或 "File:标题", ...}；alt 写在 [编号, "图注"] 里"""
import concurrent.futures as cf, json, sys, pathlib, urllib.request, urllib.parse, urllib.error, io, re, time, html, hashlib
from PIL import Image
root, cand = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]); UA = {'User-Agent': 'photo-credit-tool/1.0 (static site build script)'}
strip = lambda s: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', s or ''))).strip()
out = root/'public/img/scenes'; out.mkdir(parents=True, exist_ok=True); PJ = root/'src/data/photos.json'; done = json.loads(PJ.read_text())
t0 = time.time()
def get(u):
    for k in range(4):
        time.sleep(.3)
        try: return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=25).read()
        except urllib.error.HTTPError as e:
            if e.code != 429: raise
            time.sleep(min(20, int(e.headers.get('Retry-After') or 0) or 6 * (k + 1)))
    raise RuntimeError('限流')
def infos(titles):                       # 一次请求查完所有授权信息
    r = {}
    for i in range(0, len(titles), 40):
        p = dict(action='query', format='json', titles='|'.join(titles[i:i+40]), prop='imageinfo', iiprop='url|extmetadata|size|mime', iiurlwidth=1920)
        q = json.loads(get('https://commons.wikimedia.org/w/api.php?' + urllib.parse.urlencode(p)))['query']
        back = {n['to']: n['from'] for n in q.get('normalized', [])}
        for v in q['pages'].values():
            if v.get('imageinfo'): r[v['title']] = r[back.get(v['title'], v['title'])] = v['imageinfo'][0]
    return r
picks = json.loads((root/'scripts/picks.json').read_text()); todo = []
for key, (pick, alt) in picks.items():
    slug, name = key.split('/', 1); f = out/(slug + '-' + hashlib.md5(name.encode()).hexdigest()[:6] + '.webp')
    title = pick if isinstance(pick, str) else json.loads((cand/f'{slug}.json').read_text())[name][pick]['title']
    if key in done and done[key].get('title') == title and f.exists(): done[key]['alt'] = alt
    else: todo.append((key, title, alt, f))
I = infos([t[1] for t in todo]) if todo else {}
def one(t):
    key, title, alt, f = t
    if time.time() - t0 > 50: return key, None, '本轮时间到，再跑一次继续'
    try:
        i = I[title]; im = Image.open(io.BytesIO(get(i['thumburl']))).convert('RGB'); im.thumbnail((1600, 1200)); im.save(f, quality=80, method=4); m = i['extmetadata']
        return key, dict(title=title, src=f'/img/scenes/{f.name}', w=im.width, h=im.height, alt=alt, author=re.sub(r'\s*\[\d+\]|,\s*designed by.*$', '', strip(m.get('Artist', {}).get('value')))[:70] or '未署名', license=strip(m['LicenseShortName']['value']), licenseUrl=strip(m.get('LicenseUrl', {}).get('value')), page=i['descriptionurl']), ''
    except Exception as e: return key, None, repr(e)[:140]
with cf.ThreadPoolExecutor(3) as ex:
    for key, v, err in ex.map(one, todo):
        if v: done[key] = v; print('ok', key, v['license'], '|', v['author'][:30], flush=True)
        else: print('没下到', key, err, flush=True)
for k in [k for k in done if k not in picks]: del done[k]
PJ.write_text(json.dumps(done, ensure_ascii=False, indent=1)); print('共', len(done), '/', len(picks), f'{time.time()-t0:.0f}s')
