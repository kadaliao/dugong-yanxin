"""没有文稿的期：下载 B 站音频，在本机转成文字，存到 .research/sum/subs（不进仓库），转完删掉音频。不需要登录。
ASR=/path/venv/bin/python；$ASR scripts/transcribe.py [--max-minutes 150] [--only id ...]
B 站返回限流或风控时立即停下，不重试，退出码 3。
"""
import argparse, difflib, json, os, pathlib, re, sys, time, urllib.error, urllib.request

root = pathlib.Path(__file__).resolve().parents[1]; SUB = root / '.research/sum/subs'
ASR = pathlib.Path(os.environ.get('ASR_HOME', '/Volumes/Data-External/MacCache/asr')); MODEL = ASR / 'whisper-large-v3-turbo'
UA = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36', 'Referer': 'https://www.bilibili.com/'}
STOP = {-352, -401, -412, -509, -799}            # 风控、限流


class Blocked(Exception): pass


def api(path):
    try: j = json.load(urllib.request.urlopen(urllib.request.Request('https://api.bilibili.com' + path, headers=UA), timeout=30))
    except urllib.error.HTTPError as e:
        if e.code in (403, 412, 429): raise Blocked(f'HTTP {e.code}')
        raise
    if j['code'] in STOP: raise Blocked(f"{j['code']} {j.get('message')}")
    if j['code']: raise LookupError(f"{j['code']} {j.get('message')}")
    return j['data']


def same(e, title):
    """存档偶尔沿用上一期的链接，转写前先确认视频就是这一期：睡前消息认期号，其他栏目认标题（B 站上的期号有标错的）"""
    if e.get('n') and (k := re.search(r'睡前消息\s*(\d+)', title)): return int(k[1]) == e['n']
    n = lambda s: re.sub(r'\W|睡前消息|参考信息|第\d+期|高见|讲点黑话|产经破壁机|\d{3,4}', '', s); return difflib.SequenceMatcher(None, n(e['t']), n(title)).ratio() > .5


def audio(e):
    """下载每个分 P 的最低码率音轨，返回文件列表"""
    tmp = ASR / 'tmp'; tmp.mkdir(parents=True, exist_ok=True); out = []; bv = e['bv']; v = api(f'/x/web-interface/view?bvid={bv}')
    if not same(e, v['title']): raise LookupError(f"链接指向另一期：{v['title']}")
    for p in v['pages']:
        time.sleep(2); a = (api(f"/x/player/playurl?bvid={bv}&cid={p['cid']}&fnval=16").get('dash') or {}).get('audio')
        if not a: raise LookupError('没有单独的音轨')
        a = min(a, key=lambda x: x['bandwidth']); f = tmp / f"{bv}-{p['cid']}.m4s"; out.append(f)
        with urllib.request.urlopen(urllib.request.Request(a['baseUrl'], headers=UA), timeout=60) as r, f.open('wb') as w:
            while b := r.read(1 << 20): w.write(b)
    return out


def tidy(segs):
    """去掉片头片尾音乐里常见的幻觉句和连续重复句"""
    out = []
    for s in segs:
        t = s['text'].strip()
        if not t or re.search(r'字幕(由|志愿者|提供|制作)|请不吝点赞|明镜与点点|明鏡與點點|谢谢(观看|收看)|Amara\.org', t) and len(t) < 40 or out and t == out[-1]: continue
        out.append(t)
    return '\n'.join(out)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--max-minutes', type=float, default=150); ap.add_argument('--only', nargs='*'); a = ap.parse_args()
    sys.argv = ['summaries.py', 'none']; g = {'__file__': str(root / 'scripts/summaries.py')}; exec((root / 'scripts/summaries.py').read_text().split('cmd = sys.argv[1]')[0], g)
    E = json.loads((root / 'src/data/episodes.json').read_text()); have = g['load'](g['OUT'], {}); badf = root / '.research/sum/no_audio.json'; bad = g['load'](badf, {})
    todo = [e for e in E if (e['id'] in a.only if a.only else e['id'] not in have and bad.get(e.get('bv'), 0) < 3 and not g['source'](e['id'])[0]) and e.get('bv') and not e.get('x')]
    todo.sort(key=lambda e: e.get('d') or '', reverse=True); print(f'要转写 {len(todo)} 期', flush=True)
    for f in (ASR / 'tmp').glob('BV*.m4s'): f.unlink()      # 上次中途被打断留下的音频
    import mlx_whisper
    t0 = time.time(); n = 0
    for e in todo:
        if (time.time() - t0) / 60 >= a.max_minutes: print('到时间了，剩下的下次再做'); break
        files = []
        try:
            files = audio(e); t1 = time.time(); text = []
            for f in files:
                r = mlx_whisper.transcribe(str(f), path_or_hf_repo=str(MODEL), language='zh', initial_prompt=f"以下是普通话节目《睡前消息》的文稿，有完整的标点。本期：{e['t']}。督工，静静。", condition_on_previous_text=False)
                text.append(tidy(r['segments']))
            p = SUB / f"{e['id']}.txt"; p.parent.mkdir(parents=True, exist_ok=True); p.write_text('\n'.join(text)); n += 1
            print(f"{e['id']} 音频 {e.get('m') or 0} 秒，转写用了 {time.time() - t1:.0f} 秒，{len(p.read_text())} 字", flush=True)
        except Blocked as x: print(f"B 站限流或风控（{x}），停下"); sys.exit(3)
        except Exception as x: bad[e['bv']] = bad.get(e['bv'], 0) + 1; badf.write_text(json.dumps(bad, ensure_ascii=False)); print(f"{e['id']} 没转成：{type(x).__name__} {x}", flush=True)
        finally:
            for f in files: f.unlink(missing_ok=True)
        time.sleep(8)
    print(f'转写完成 {n} 期')
