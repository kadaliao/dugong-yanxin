"""从社区文稿存档更新节目目录 src/data/episodes.json，由 .github/workflows/update.yml 每天运行。
python3 scripts/update.py [网站目录 [已下载的存档目录]]，都可以不写

- 文稿只用来算字数和主题，不写进仓库：云端用完即删，本机留在 .research/archive。
- 旧条目的日期和主题保持原样；新条目才归类，补上文稿或改了标题的重新归类。
- B 站会拦 GitHub 的机器（HTTP 412）。被拦就不再查，日期改用存档的创建日期并标“前后”；在本机跑一次会补上准确日期和播放量。
- 上游数据看起来不对（条目大量消失、期号跳得离谱等）就报错退出，不写文件。
"""
import collections, datetime as D, json, math, os, pathlib, re, subprocess, sys, tempfile, time, urllib.request

root = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path(__file__).resolve().parents[1]; OUT = root / 'src/data/episodes.json'
ARCHIVE = 'https://github.com/bedtimenews/bedtimenews-archive-contents'
SERIES = {'main': '睡前消息', 'reference': '参考信息', 'opinion': '高见', 'commercial': '讲点黑话', 'business': '产经破壁机', 'livestream': '直播问答'}
CORPUS = [*SERIES, 'shorts', 'daily']            # 只有前六个栏目上站，后两个只参与词频统计
SKIP = {'main/annual', 'main/prequel', 'main/summerbreak', 'main/winterbreak2023', 'main/prequel/0'}
MAX_NEW, MAX_JUMP, RECENT = 40, 12, 45           # 一次最多新增几条；期号最多往前跳几期；多少天内的节目算近期
CN = D.timezone(D.timedelta(hours=8)); today = D.datetime.now(CN).date()


def stop(why): sys.exit(f'中止，没有改动任何文件：{why}')


def clean(s, n):                                 # 上游是多人编辑的，标题只留纯文字
    return re.sub(r'\s*[\x00-\x1f\x7f]+\s*', ' ', re.sub(r'<[^>]*>', '', s)).strip()[:n]


def parse(p, rel):
    m = re.match(r'---\n(.*?)\n---\n(.*)', p.read_text(errors='replace'), re.S)
    if not m: return None
    fm = {a.strip(): b.strip().strip('"\'') for a, b in (l.split(':', 1) for l in m[1].splitlines() if ':' in l)}
    body = re.sub(r'<!--.*?-->', '', m[2], flags=re.S)
    bv = re.search(r'bvid=(BV\w{10})', body, re.A); yt = re.search(r'youtube-nocookie\.com/embed/([\w-]{11})', body, re.A)
    t = re.sub(r'!\[[^\]]*\]\([^)]*\)', '', re.sub(r'<[^>]+>', '', body)); t = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', t)
    t = re.sub(r'^\s*(#+ *(Tabs.*|B站|YouTube|播客|西瓜视频)?|\{.*\})\s*$', '', t, flags=re.M); t = re.sub(r'\n{2,}', '\n', t).strip()
    d = re.search(r'(20\d\d|\b1[89]|\b2\d)[/.\-年](\d{1,2})[/.\-月](\d{1,2})', fm.get('title', '')); date = None   # 只信标题里的日期，正文里的多半是别的事
    if d:
        try: date = D.date(int(d[1]) + (2000 if int(d[1]) < 100 else 0), int(d[2]), int(d[3]))
        except ValueError: pass
        if date and not D.date(2018, 1, 1) <= date <= today: date = None
    try: made = D.datetime.fromisoformat(fm.get('dateCreated', '').replace('Z', '+00:00')).astimezone(CN).date()
    except ValueError: made = None
    raw = clean(fm.get('title', ''), 200); lab = re.match(r'^【([^】]*)】', raw); n = re.fullmatch(r'main/[\d-]+/(\d+)', rel)
    return dict(id=rel, title=raw, t=re.sub(r'^【[^】]*】\s*', '', raw) or raw, l=lab[1] if lab else '', desc=fm.get('description', ''), n=int(n[1]) if n else None,
                bv=bv and bv[1], yt=yt and yt[1], c=len(t), date=date, made=made, live=fm.get('published') != 'false', text=t)


blocked = False


def bili(bv):                                    # 查不到就返回 None，不影响更新
    global blocked
    if blocked: return None
    q = urllib.request.Request(f'https://api.bilibili.com/x/web-interface/view?bvid={bv}', headers={'User-Agent': 'Mozilla/5.0', 'Referer': 'https://www.bilibili.com/'})
    for k in range(2):
        try:
            j = json.load(urllib.request.urlopen(q, timeout=10))
            if j['code'] == 0: return dict(d=str(D.datetime.fromtimestamp(j['data']['pubdate'], CN).date()), v=j['data']['stat']['view'], m=j['data']['duration'])
            why = f"代码 {j['code']}"; blocked = j['code'] in (-352, -412)
        except Exception as e: why = str(e); blocked = getattr(e, 'code', 0) in (403, 412, 429)
        if blocked: print(f'  B 站拒绝查询（{why}），这次不再查'); return None
        if k == 0: time.sleep(2)
    print(f'  B 站查不到 {bv}：{why}'); return None


def main(src):
    old = {r['id']: r for r in json.loads(OUT.read_text())}; rows, corpus = {}, []
    for top in CORPUS:
        for p in sorted((src / top).rglob('*.md')):
            rel = p.relative_to(src).as_posix()[:-3]; r = parse(p, rel)
            if not r: continue
            corpus.append(r['text'])
            if top not in SERIES or rel in SKIP or top in ('main', 'reference') and re.fullmatch(r'[a-z]+/[\d-]+', rel): continue
            if rel in old or r['live'] and r['title'] and re.fullmatch(r'[a-z]+(/[\w.-]+)+', rel, re.A): rows[rel] = {**r, 's': SERIES[top]}
    fix = json.loads((root / 'scripts/links.json').read_text()); own = {}   # 存档有时沿用上一期的视频链接：先按 links.json 改正，再把重复的只留给编号最靠前的那期
    for i in sorted(rows, key=lambda i: (list(SERIES).index(i.split('/')[0]), [int(k) if k.isdecimal() else 0 for k in re.split(r'\D+', i)], i)):
        r = rows[i]; r['bv'] = fix.get(i, r['bv'])
        if r['bv'] and own.setdefault(r['bv'], i) != i: print(f"{i} 的视频链接和 {own[r['bv']]} 相同，先去掉"); r['bv'] = None
    banned = set(re.findall(r'\]\(/?([\w\-/]+?)(?:\.md)?\)', (src / 'banned.md').read_text())) if (src / 'banned.md').exists() else None

    gone = [i for i in old if i not in rows]; new = [r for i, r in rows.items() if i not in old]; top_n = max(r.get('n', 0) for r in old.values())
    if len(gone) > 5: stop(f'存档里少了 {len(gone)} 条原有节目，例如 {gone[:3]}')
    if gone: print('存档里没有了，保留原样：', gone)
    if len(new) > MAX_NEW: stop(f'一次多出 {len(new)} 条，超过 {MAX_NEW} 条')
    if far := [r['n'] for r in new if r['n'] and not 0 < r['n'] <= top_n + MAX_JUMP]: stop(f'期号不对：{far}，现在最新是第 {top_n} 期')

    kw = {k: v.split() for k, v in json.loads((root / 'scripts/keywords.json').read_text()).items()}; df = None
    def themes(r):
        nonlocal df
        if df is None: df = collections.Counter(w for w in {w for v in kw.values() for w in v} for t in corpus if w in t)
        t, ti, L, s = r['text'], r['title'] + ' ' + r['desc'], max(len(r['text']), 1500), {}
        for k, ws in kw.items():
            v = 0
            for w in ws:
                idf = math.log(len(corpus) / (1 + df[w])); c = t.count(w)
                v += (idf * math.log1p(c) * 1500 / L ** .5 / 38 if c else 0) + idf * 6 * ti.count(w)
            s[k] = v / len(ws) ** .5
        o = sorted(s.items(), key=lambda x: -x[1])
        return [k for k, v in o[:3] if v >= .55 * o[0][1]] if o[0][1] > .3 else []

    num = lambda i: int(k) if (k := i.rsplit('/', 1)[-1]).isdecimal() else 0; latest = collections.Counter()
    for i in old: latest[i.split('/')[0]] = max(latest[i.split('/')[0]], num(i))

    def near(n):                                 # 没有日期的旧期号：取上一期的日期
        p = max((x for x in old.values() if x.get('n', 0) and x['n'] < n and x.get('d')), key=lambda x: x['n'], default=None); return p and p['d']

    out, log = {i: dict(r) for i, r in old.items()}, []
    for i, r in rows.items():
        a, o = old.get(i), out.setdefault(i, {}); fresh = a is None
        text_in = not fresh and a.get('c', 0) < 800 <= r['c']; retitled = not fresh and a['t'] != r['t']
        o.update(id=i, s=r['s'], n=r['n'], t=r['t'], l=r['l'], bv=r['bv'], yt=r['yt'], c=r['c'], x=(1 if i in banned else 0) if banned is not None else o.get('x'))
        if fresh or text_in or retitled: o['th'] = themes(r)
        if moved := not fresh and a.get('bv') != r['bv']: o.update(v=None, m=None, e=None if r['date'] else 1)   # 换了视频，原来查到的播放量、时长和日期都不算数
        recent = o.get('d') and (today - D.date.fromisoformat(o['d'])).days <= RECENT
        if r['bv'] and (fresh or moved or o.get('e') and recent and not o['x']):
            b = bili(r['bv'])
            if b: o.update(b); o.pop('e', None)
        if fresh and not o.get('d'):
            made = r['made'] if num(i) > latest[i.split('/')[0]] - 10 and r['made'] and 0 <= (today - r['made']).days <= RECENT else None   # 只有最新的几期才可信，旧节目是后来补录的
            if d := r['date'] or made or r['n'] and near(r['n']): o.update(d=str(d), e=None if r['date'] else 1)
        out[i] = o = {k: o[k] for k in ('id', 's', 'n', 't', 'l', 'd', 'e', 'bv', 'yt', 'c', 'th', 'x', 'v', 'm') if o.get(k) not in (None, 0, '', [])}
        if o != a: log.append(f"{'新增' if fresh else '更新'} {i}《{o['t']}》" + (f"{o.get('d', '无日期')}{'（推算）' if o.get('e') else ''} 主题 {o.get('th', '未归类')}" if fresh else ' ' + '、'.join(k for k in {**a, **o} if a.get(k) != o.get(k))))
    if not log: print(f'没有变化，仍是 {len(old)} 条，最新第 {top_n} 期'); return
    for o in out.values():                       # 有更新时，顺便刷新近期节目的播放量
        if o['id'] in old and o.get('bv') and not o.get('x') and o.get('d') and (today - D.date.fromisoformat(o['d'])).days <= RECENT and (b := bili(o['bv'])): o['v'], o['m'] = b['v'], b['m']
    done = sorted(out.values(), key=lambda r: (r.get('d') or '0', r.get('n') or 0), reverse=True)
    OUT.write_text(json.dumps(done, ensure_ascii=False, separators=(',', ':')))
    print('\n'.join(log)); print(f"共 {len(done)} 条，最新第 {max(r.get('n', 0) for r in done)} 期")
    names = [f"第 {r['n']} 期" if r['n'] else r['l'] or r['t'] for r in new]
    msg = ('目录更新：加入' + '、'.join(names[:5]) + (f' 等 {len(names)} 条' if len(names) > 5 else '')) if names else f'目录更新：{len(log)} 条节目信息有变化'
    if f := os.environ.get('GITHUB_OUTPUT'): open(f, 'a').write(f'changed=true\nmessage={clean(msg, 200)}\n')
    else: print('提交说明：', msg)


def git(*a):
    try: subprocess.run(['git', *a], check=True, timeout=900)
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired): stop('存档下载失败，检查网络后重试')


if len(sys.argv) > 2: main(pathlib.Path(sys.argv[2]))
elif (root / '.research').is_dir():              # 本机留一份存档（不进仓库），以后只下载变化的部分
    keep = root / '.research/archive'
    if not (keep / '.git').is_dir(): print('第一次运行，下载存档，约十几 MB', flush=True); git('clone', '--template=', '--depth', '1', ARCHIVE, str(keep))
    else: git('-C', str(keep), 'fetch', '-q', '--depth', '1', 'origin', 'HEAD'); git('-C', str(keep), 'reset', '-q', '--hard', 'FETCH_HEAD')
    main(keep)
else:
    with tempfile.TemporaryDirectory() as t: git('clone', '-q', '--depth', '1', ARCHIVE, t + '/a'); main(pathlib.Path(t + '/a'))
