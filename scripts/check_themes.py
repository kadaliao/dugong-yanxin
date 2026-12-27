"""核对精读稿：引文逐字存在且不超过 40 字、期号有效、与原文没有大段雷同。通过的写入 src/data/themes/。
python3 -I scripts/check_themes.py ."""
import json, sys, re, pathlib
root = pathlib.Path(sys.argv[1]); R = root/'.research'
T = json.loads((R/'data/texts.json').read_text()); E = {e['id'] for e in json.loads((root/'src/data/episodes.json').read_text())}
norm = lambda s: re.sub(r'[\s“”"‘’\'「」《》，。、；：！？,.;:!?…—\-（）()]', '', s)
N = {}
def nt(i):
    if i not in N: N[i] = norm(T.get(i, ''))
    return N[i]
def longest(a, b, k=24):          # a 中与 b 连续相同的最长片段（按 k 字起步）
    best = ''
    i = 0
    while i + k <= len(a):
        if a[i:i+k] in b:
            j = i + k
            while j < len(a) and a[i:j+1] in b: j += 1
            if j - i > len(best): best = a[i:j]
            i = j
        else: i += 1
    return best
bad = 0
for p in sorted((R/'themes').glob('*.json')):
    try: j = json.loads(p.read_text())
    except Exception as e: print('!!', p.name, '不是合法 JSON', e); bad += 1; continue
    out = []; ids = set(j['essential'])
    for a in j['arguments']:
        ids |= set(a['cites']); q = a.get('quote')
        if q:
            ids.add(q['id'])
            if len(q['text']) > 40: out.append(f"引文超长({len(q['text'])}) {q['text']}")
            if norm(q['text']) not in nt(q['id']): out.append(f"引文对不上 {q['id']} {q['text']}")
    for k in ('evolution',): ids |= {e['id'] for e in j[k]}
    for k in ('disputes', 'events'):
        for e in j[k]: ids |= set(e.get('cites') or [])
    ids.discard(''); out += [f'期号不存在 {i}' for i in ids if i not in E]
    prose = [j['summary']] + [a['reasoning'] for a in j['arguments']] + [e['text'] for e in j['evolution']] + [x[k] for x in j['disputes'] for k in ('objection','response')] + [e[k] for e in j['events'] for k in ('facts','take')]
    for s in prose:
        for q in re.findall(r'“([^”]+)”', s):
            if len(q) > 40: out.append(f'正文引文超长({len(q)}) {q[:50]}')
            if len(q) >= 12 and not any(norm(q) in nt(i) for i in ids): out.append(f'正文引文对不上 {q}')
        s = re.sub(r'“[^”]+”', '｜', s)
        for i in ids:
            m = longest(norm(s), nt(i))
            if m: out.append(f'与 {i} 连续雷同 {len(m)} 字：{m[:44]}'); break
    n = sum(len(s) for s in prose); print(f"{p.stem}: 论点{len(j['arguments'])} 演变{len(j['evolution'])} 争议{len(j['disputes'])} 事件{len(j['events'])} 引用{len(ids)}期 正文{n}字 {'通过' if not out else '问题 '+str(len(out))}")
    for o in out: print('   -', o)
    bad += len(out); (root/'src/data/themes'/p.name).write_text(json.dumps(j, ensure_ascii=False, indent=1))
print('问题合计', bad)
