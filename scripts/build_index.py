"""把 .research 里的元数据整理成网站用的 src/data/episodes.json。只含元数据，不含文稿正文。
python3 -I scripts/build_index.py ."""
import json, re, sys, time, pathlib, datetime as D, collections
root = pathlib.Path(sys.argv[1]); R = root/'.research'
I = json.loads((R/'data/index.json').read_text()); T = json.loads((R/'data/texts.json').read_text()); B = json.loads((R/'data/bili.json').read_text())
KW = {
'industry':'工业化 产业升级 芯片 光刻机 半导体 晶圆 汉芯 弘芯 制造业 产业链 钢铁 机床 工厂 富士康 汽车厂 产能 大基金 正威 国产替代 贸易战 关税 稀土 代工 国企',
'population':'生育 社会化抚养 人口 出生率 三孩 二孩 彩礼 结婚 离婚 冷静期 拐卖 托儿所 托育 育儿 堕胎 产假 单身 老龄化 不婚 抚养',
'land':'房价 房地产 开发商 恒大 碧桂园 融创 烂尾楼 保交楼 法拍房 宅基地 农村 农民 种地 耕地 合村并居 大城市 户籍 落户 城市化 城中村 房产 物业 公屋 楼市 土地拍卖',
'finance':'地方债 城投 独山 土地财政 转移支付 高铁 地铁 轻轨 机场 运河 基建 隧道 大桥 债务 隐性债务 铁路 财政收入 化债 烂尾',
'welfare':'个税 税收 房产税 遗产税 消费税 增值税 税务 逃税 偷税 社保 养老金 退休 养老 共同富裕 低保 福利 茅台 烟草 彩票 长护险 贫富',
'medicine':'医院 医生 医保 药企 集采 疫苗 中医 中药 连花清瘟 以岭 临床 双盲 病毒 疫情 防疫 新冠 核酸 患者 乙肝 狂犬 癌症 药品 仿制药 感染',
'education':'高考 学生 老师 教师 衡水 学校 大学 中学 小学 考研 高校 教育 补习 学区 专业 职业教育 张雪峰 考公 文科 本科 校园',
'labor':'劳动法 996 加班 工会 外卖 骑手 工资 就业 失业 拼多多 阿里 腾讯 平台 反垄断 裁员 打工人 内卷 劳动者 罢工 资本家 剥削 以工代赈 互联网公司 直播带货',
'world':'俄罗斯 乌克兰 美国 特朗普 拜登 普京 日本 韩国 印度 台湾 以色列 伊朗 欧盟 总统 选举 制裁 军队 导弹 莫迪 非洲 越南 民进党 国民党 欧洲 土耳其',
'culture':'传统文化 国学 儒家 孔子 电影 导演 票房 马克思 唯物主义 苏联 戈尔巴乔夫 考古 文物 历史 明朝 清朝 小说 科幻 三体 女权 性别 民族主义 宗教 佛教 寺庙 游戏 玩家 文化 剧本',
'media':'媒体 记者 新闻 舆论 信息公开 律师函 法院 判决 警察 冤案 死刑 刑讯 隐私 调查报道 爆料 造谣 监督 司法 律师 案件 公开 网暴 统计局 数据造假 举报',
'future':'火箭 航天 卫星 SpaceX 马斯克 核电 核聚变 光伏 风电 氢能 电动车 锂电池 人工智能 ChatGPT DeepSeek 大模型 机器人 水电站 新能源 登月 火星 空间站 自动驾驶 电网 英伟达',
}
for p in (R/'themes').glob('*.json'):           # 精读代理给出的关键词并入
    try: j = json.loads(p.read_text()); KW[j['slug']] = ' '.join(dict.fromkeys(KW[j['slug']].split() + [k for k in j.get('keywords', []) if len(k) > 1]))
    except Exception as e: print('跳过', p.name, e)
KW = {k: v.split() for k, v in KW.items()}
N = len(T); df = collections.Counter()
for t in T.values():
    for w in {w for v in KW.values() for w in v}:
        if w in t: df[w] += 1
import math
def score(r):
    t, ti = T[r['id']], r['title'] + ' ' + r['desc']; L = max(len(t), 1500)
    s = {}
    for k, ws in KW.items():
        v = 0
        for w in ws:
            idf = math.log(N / (1 + df[w])); c = t.count(w)
            if c: v += idf * math.log1p(c) * 1500 / L ** .5 / 38
            v += idf * 6 * ti.count(w)
        s[k] = v / len(ws) ** .5
    o = sorted(s.items(), key=lambda x: -x[1])
    if o[0][1] <= .3: return []
    return [k for k, v in o[:3] if v >= .55 * o[0][1]]
def bdate(r):
    b = B.get(r['bv'] or '', {}); return time.strftime('%Y-%m-%d', time.gmtime(b['ts'] + 28800)) if 'ts' in b else None
SHOW = ['睡前消息', '参考信息', '高见', '讲点黑话', '产经破壁机', '直播问答']
rows = []
for r in I:
    if r['series'] not in SHOW or re.fullmatch(r'[a-z]+/[\d-]+', r['id']) and r['series'] in ('睡前消息', '参考信息') or r['id'] in ('main/annual', 'main/prequel', 'main/summerbreak', 'main/winterbreak2023', 'main/prequel/0'): continue
    m = re.fullmatch(r'main/[\d-]+/(\d+)', r['id'])
    title = re.sub(r'^【[^】]*】\s*', '', r['title']).strip() or r['title']; label = (re.match(r'^【([^】]*)】', r['title']) or [None, ''])[1]
    b = B.get(r['bv'] or '', {})
    rows.append(dict(id=r['id'], s=r['series'], n=int(m[1]) if m else None, t=title, l=label, d=bdate(r) or r['date'], sure=bool(bdate(r)), bv=r['bv'], yt=r['yt'], c=r['chars'], th=score(r), x=1 if r['banned'] else 0, v=b.get('view'), m=b.get('dur')))
main = sorted((r for r in rows if r['n']), key=lambda r: r['n']); fixed = guessed = 0
P = lambda s: D.date.fromisoformat(s)
known = [(r['n'], P(r['d'])) for r in main if r['sure']]
def bracket(n):
    lo = [k for k in known if k[0] < n]; hi = [k for k in known if k[0] > n]
    return (lo[-1] if lo else None), (hi[0] if hi else None)
for r in main:                                    # 文稿年份笔误：用相邻期号的发布日期校正
    if r['sure']: continue
    lo, hi = bracket(r['n'])
    est = lo[1] + (hi[1] - lo[1]) * ((r['n'] - lo[0]) / (hi[0] - lo[0])) if lo and hi else (lo or hi)[1]
    if r['d']:
        c = [y for y in (-1, 0, 1) for _ in [0] if abs((P(r['d']).replace(year=P(r['d']).year + y, day=min(P(r['d']).day, 28)) - est).days) < 25]
        if c and c[0]: r['d'] = str(P(r['d']).replace(year=P(r['d']).year + c[0])); fixed += 1
        elif not c: r['d'] = str(est); r['e'] = 1; guessed += 1
    else: r['d'] = str(est); r['e'] = 1; guessed += 1
for r in rows: r.pop('sure')
rows = [{k: v for k, v in r.items() if v not in (None, 0, '', [])} for r in rows]
rows.sort(key=lambda r: (r.get('d') or '0', r.get('n') or 0), reverse=True)
(root/'src/data/episodes.json').write_text(json.dumps(rows, ensure_ascii=False, separators=(',', ':')))
print('条目', len(rows), '年份校正', fixed, '日期推算', guessed, '无日期', sum('d' not in r for r in rows), '无主题', sum('th' not in r for r in rows))
mm = [r for r in rows if r.get('n')]; mm.sort(key=lambda r: r['n']); print('仍倒序', [(a['n'], a['d'], b['d']) for a, b in zip(mm, mm[1:]) if b['d'] < a['d']])
print('主节目主主题分布', collections.Counter(r['th'][0] for r in mm if 'th' in r).most_common())
import random; random.seed(4)
for r in random.sample(mm, 26): print(r['n'], r['d'], r['t'][:26], r.get('th'))
