"""分期总结：备料、核对、合并。文稿和中间文件都在 .research/sum（不进仓库），只有总结写进 src/data/summaries.json。
python3 scripts/summaries.py prep [期号 id ...]   把还没总结的期切成批，放到 .research/sum/in/<批>/
python3 scripts/summaries.py check <批>           核对 .research/sum/out/<批>.json，列出要改的地方
python3 scripts/summaries.py merge [批 ...]       把通过核对的合并进 src/data/summaries.json，不写批号就合并全部
"""
import json, pathlib, re, sys

root = pathlib.Path(__file__).resolve().parents[1]; W = root / '.research/sum'; OUT = root / 'src/data/summaries.json'
BATCH, PART, LINE = 65000, 14000, 400            # 每批、每个文件、每行的字数上限
norm = lambda s: re.sub(r'[\s“”"‘’\'「」《》〈〉，。、；：！？,.;:!?…—\-（）()·]', '', s).lower()


def source(i):
    """返回 (正文, 来源)：t 是存档文稿，s 是本机用音频转写的文字"""
    p, sub = root / f'.research/archive/{i}.md', W / f'subs/{i}.txt'; t = ''
    if p.exists() and (m := re.match(r'---\n(.*?)\n---\n(.*)', p.read_text(errors='replace'), re.S)):
        t = re.sub(r'<!--.*?-->|<[^>]+>|!\[[^\]]*\]\([^)]*\)|\{[.#][^}]*\}', '', m[2], flags=re.S); t = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', t); t = re.sub(r'https?://\S+', '', t)
        t = re.sub(r'^\s*>? *(以下文本为音频转录结果.*|#+ *(Tabs.*|B站|YouTube|播客|西瓜视频)?)\s*$', '', t, flags=re.M)
    if len(norm(t)) >= 600: kind = 't'
    elif sub.exists(): t, kind = sub.read_text(), 's'
    else: return '', ''
    out = []                                     # 语音转写的短行接起来，长段在句末断开
    for l in (x.strip() for x in t.splitlines()):
        if not l: continue
        if out and not l.startswith('#') and not out[-1].startswith('#') and not re.search(r'[。！？；：…”]$', out[-1]) and len(out[-1]) < LINE: out[-1] += ' ' + l
        else: out.append(l)
    return '\n'.join(s for l in out for s in re.findall(r'.{1,%d}(?:[。！？；]|$)|.{1,%d}(?!(?<=[\d.])[\d.])' % (LINE, LINE), l)), kind


def load(p, d): return json.loads(p.read_text()) if p.exists() else d


def prep(ids):
    E = json.loads((root / 'src/data/episodes.json').read_text()); have = load(OUT, {}); todo = []
    for e in E:
        if ids and e['id'] not in ids or not ids and e['id'] in have: continue
        t, k = source(e['id'])
        if t: todo.append((e, t, k))
    todo.sort(key=lambda x: (x[0]['s'], x[0]['id'])); batches, size = [], BATCH + 1
    for x in todo:
        if size + len(x[1]) > BATCH or batches[-1][-1][0]['s'] != x[0]['s']: batches.append([]); size = 0
        batches[-1].append(x); size += len(x[1])
    used = {int(p.name) for p in (W / 'in').glob('[0-9]*')} if (W / 'in').exists() else set(); n0 = max(used, default=0); made = []
    for n, b in enumerate(batches, n0 + 1):
        d = W / f'in/{n:03d}'; d.mkdir(parents=True); parts, cur = [], ''
        for e, t, k in b:
            s = f"\n\n######## {e['id']}\n栏目：{e['s']}　标题：{e['t']}　日期：{e.get('d', '不详')}{'　（自动语音转写，有错字，没有标出说话人）' if k == 's' else ''}\n" + t
            for l in s.splitlines(keepends=True):
                if len(cur) + len(l) > PART: parts.append(cur); cur = ''
                cur += l
        parts.append(cur)
        for j, c in enumerate(parts, 1): (d / f'{j}.txt').write_text(c)
        (d / 'ids.json').write_text(json.dumps([e['id'] for e, _, _ in b])); made.append({'batch': f'{n:03d}', 'parts': len(parts), 'eps': len(b), 'series': b[0][0]['s']})
    print(json.dumps(made, ensure_ascii=False))


def longest(a, b, k):                            # a 里和 b 连续相同、超过 k 字的最长一段
    best = ''; i = 0
    while i + k < len(a):
        if a[i:i + k + 1] in b:
            j = i + k + 1
            while j < len(a) and a[i:j + 1] in b: j += 1
            best = max(best, a[i:j], key=len); i = j
        else: i += 1
    return best


def faults(x, main):
    i = x.get('id'); t, _ = source(i); raw = re.sub(r'(?<=\d)[,，](?=\d{3}(?!\d))', '', t); low = raw.lower(); n = norm(t); bad = []
    g, P = x.get('gist', ''), x.get('points', [])
    if not 14 <= len(g) <= 50: bad.append(f'gist {len(g)} 字，要 14 到 50 字')
    if not 2 <= len(P) <= 8: bad.append(f'points {len(P)} 条，要 2 到 8 条')
    for q in P:
        if not 2 <= len(q.get('h', '')) <= 18: bad.append(f"小标题“{q.get('h')}”{len(q.get('h', ''))} 字，要 2 到 18 字")
        if not 35 <= len(q.get('t', '')) <= 170: bad.append(f"“{q.get('h')}”正文 {len(q.get('t', ''))} 字，要 35 到 170 字")
    size, need = sum(len(q.get('t', '')) for q in P), min(420, int(len(n) * .08))
    if size < need: bad.append(f'正文合计 {size} 字，文稿有 {len(n)} 字，至少写 {need} 字：回文稿补上漏掉的事实和理由，不要注水')
    s = '\n'.join([g, *(f"{q.get('h', '')}：{q.get('t', '')}" for q in P)])
    for v in sorted(set(re.findall(r'\d+(?:\.\d+)?', re.sub(r'(?<=\d)[,，](?=\d{3}(?!\d))', '', s)))):
        if not re.search(r'(?<![\d.])' + re.escape(v) + r'(?!\d|\.\d)', raw): bad.append(f'数字 {v} 在文稿里找不到，照抄文稿里的写法或删掉')
    for q in set(re.findall(r'“([^”]{2,})”|《([^》]{2,})》', s)):
        q = q[0] or q[1]
        if norm(q) not in n: bad.append(f'引号或书名号里的“{q}”在文稿里找不到，改成转述')
        if len(q) > 40: bad.append(f'引文“{q[:12]}…”超过 40 字')
    for w in sorted(set(re.findall(r'[A-Za-z][A-Za-z\d\-+.]*[A-Za-z\d]', s))):
        if w.lower() not in low and norm(w) not in n: bad.append(f'{w} 在文稿里找不到')
    if (o := longest(norm(s), n, 26)): bad.append(f'和文稿连续 {len(o)} 字相同：“{o[:40]}”，换自己的话说')
    if re.match(r'(本期|这期|这一期|节目)', g): bad.append('gist 不要用“本期/节目”开头，直接说事')
    if re.search(r'——|总之|综上|值得注意的是|不仅.{1,20}更是', s): bad.append('有破折号或套话（总之、综上、值得注意的是、不仅…更是）')
    if not main and re.search(r'督工|马前卒', s) and not re.search(r'督工|马前卒', t): bad.append('这个栏目不一定是督工主讲，写“节目”，不要写督工')
    return bad


def check(b):
    want = json.loads((W / f'in/{b}/ids.json').read_text()); p = W / f'out/{b}.json'
    try: got = {x['id']: x for x in json.loads(p.read_text())}
    except Exception as e: sys.exit(f'{p} 读不了：{e}')
    bad = {i: ['缺这一期'] for i in want if i not in got}; bad |= {i: f for i in want if i in got and (f := faults(got[i], i.startswith('main/')))}
    return want, got, bad


cmd = sys.argv[1]
if cmd == 'prep': prep(set(sys.argv[2:]))
elif cmd == 'check':
    want, got, bad = check(sys.argv[2])
    for i, f in bad.items(): print(i); [print('  -', x) for x in f]
    print(f'{len(want) - len(bad)}/{len(want)} 期通过' + ('' if bad else '，全部通过')); sys.exit(bool(bad))
elif cmd == 'merge':
    S = load(OUT, {}); add = skip = 0
    for p in [W / f'out/{b}.json' for b in sys.argv[2:]] or sorted((W / 'out').glob('*.json')):
        if not p.exists(): print('没写出来', p.stem); continue
        want, got, bad = check(p.stem)
        for i in want:
            if i in bad: skip += 1; print('没合并', p.stem, i, bad[i][0])
            else: S[i] = {'g': got[i]['gist'], 'p': [[q['h'], q['t']] for q in got[i]['points']], **({'k': 's'} if source(i)[1] == 's' else {})}; add += 1
    OUT.write_text('{\n' + ',\n'.join(f'{json.dumps(k)}:{json.dumps(S[k], ensure_ascii=False, separators=(",", ":"))}' for k in sorted(S)) + '\n}\n'); print(f'写入 {add} 期，没通过 {skip} 期，共 {len(S)} 期')
