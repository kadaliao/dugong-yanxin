# 督工岩芯

把马督工（马前卒 / 任冲昊）和《睡前消息》七年的节目，整理成一份能查出处的思想资料站。每期节目是岩芯里的一层：颜色是主题，厚度是文稿长度，断口是停更。

在线看：https://kadaliao.github.io/dugong-yanxin/

介绍视频（B 站，93 秒）：https://www.bilibili.com/video/BV1TR25zRErd/

粉丝自制，与马前卒工作室、睡前消息编辑部没有关系。

## 运行

    pnpm install
    pnpm dev                                  # 本地开发
    SITE_URL=https://你的域名 pnpm build       # 产物在 dist/，纯静态，任何静态托管都能放
    pnpm check                                # 类型检查

## 部署

线上：https://kadaliao.github.io/dugong-yanxin/ 。推到 `main` 后由 `.github/workflows/pages.yml` 自动检查、构建并发布。

部署到子路径时加 `BASE_PATH`，比如 `SITE_URL=https://kadaliao.github.io BASE_PATH=/dugong-yanxin pnpm build`。站内地址一律用 `src/lib/url.ts` 的 `url()` 生成，不要直接写 `/xxx`，否则在子路径下会断。

访问统计用 Cloudflare Web Analytics（主机名 `kadaliao.github.io`），代码在 `src/layouts/Base.astro`，只有 `SITE_URL` 是 https 的线上构建才会输出。

## 内容在哪

| 位置 | 内容 |
|---|---|
| `src/data/episodes.json` | 全部节目的标题、日期、链接、主题（不含文稿），每天自动更新 |
| `src/data/summaries.json` | 每一期的总结：`g` 一句话，`p` 分点，`k: s` 表示依据的是自动语音转写 |
| `scripts/keywords.json` | 给节目归主题用的关键词 |
| `src/data/themes/*.json` | 12 个主题的概括、主张、变化、争议、事件 |
| `src/data/turns.json`、`method.json`、`stops.json` | 首页的观点变化、思路、岩芯旁注 |
| `src/data/photos.json` | 现场照片的作者、授权和图注，由脚本生成 |
| `src/lib/themes.ts` | 主题名称、颜色，以及停更区间 |

## 每天自动更新

`.github/workflows/update.yml` 每天北京时间 23:37 运行 `scripts/update.py`：读社区文稿存档，把新节目加进 `episodes.json`，检查和构建都通过才提交并发布；没有变化就什么都不做。存档数据不正常时（比如条目大量消失）会报错停下，线上保持原样。

- 社区存档有时会沿用上一期的视频链接。更新时，同一个链接只留给编号最靠前的那期，其余的去掉；查到正确的 BV 号，就写进 `scripts/links.json`（`"节目 id": "BV…"`），它优先于存档。
- 手动跑：`gh workflow run update.yml`，或在本机 `python3 scripts/update.py`。
- B 站不让 GitHub 的机器查询，所以云端加的新节目，日期取自存档并标“前后”，没有播放量。在本机跑一次 `python3 scripts/update.py` 再提交，会补上近 45 天的准确日期和播放量。
- 只更新目录。主题里的主张、引文、观点变化和停更区间（`src/lib/themes.ts` 的 `GAPS`）仍要人工改。
- 仓库连续 60 天没有提交时，GitHub 会停掉定时任务，到仓库的 Actions 页面重新启用即可。

## 分期总结

GitHub 上的每日更新只加标题、日期和链接。总结由本机的定时任务每晚补：

```bash
python3 scripts/nightly.py start --push   # 放到后台跑；不加 --push 就只提交、不推送
python3 scripts/nightly.py report         # 看最近一次的结果
```

它依次做这些事，仓库里有没提交的改动时会直接停下：

1. 刷新 `.research/archive` 里的社区存档。带 `--push` 时先跑一遍 `scripts/update.py`，目录有变化就提交并推送：GitHub 的定时任务常晚到几个小时，等它的话，新节目要隔一天才有总结。
2. 存档里没有文稿的期，用 `scripts/transcribe.py` 下载 B 站音频，在本机转成文字，转完删掉音频。不需要登录；遇到限流或风控就停。
3. `scripts/summaries.py prep` 把要写的期切成批，由 Claude Code 按 `scripts/summary-guide.md` 写总结，再用 `check` 核对：数字、引文、外文名必须在文稿里找得到，不能和文稿大段相同。
4. 检查和构建都通过，才提交 `src/data/summaries.json`。带 `--push` 就推送上线；本机有别的没推送的提交时不推。

文稿、转写的文字和中间文件都在 `.research/`，不进仓库。语音识别的环境在 `/Volumes/Data-External/MacCache/asr`（`mlx-whisper` 和 `whisper-large-v3-turbo` 模型），换位置就设环境变量 `ASR_HOME`。

没有总结的期，点开仍是原来的弹窗，不会有单独的页面。

## 改内容

1. 主题正文先改 `.research/themes/`，再跑 `python3 scripts/check_themes.py .`。它会逐字核对引用，然后**覆盖** `src/data/themes/`。
2. 加照片：在 `scripts/picks.json` 里写 `"主题/事件名": ["File:维基共享文件名.jpg", "图注"]`，再跑 `uv run --with pillow python scripts/photos_get.py . <候选目录>`。
3. 改过标题类文案后重建字体：`uv run --with fonttools --with brotli python scripts/build_font.py .`

`.research/` 里是文稿原文和中间数据，只在本机用，不进仓库、不发布。

## 介绍视频

已发布在 B 站：https://www.bilibili.com/video/BV1TR25zRErd/ 。`video/` 里是这个视频（93 秒，1080p60）的全部源文件。画面是真实页面逐帧渲染的，旁白是合成语音，配乐和音效由 `audio.py` 生成。

    pnpm build                          # 先出网站
    cd video && pnpm install --ignore-workspace && sh build.sh   # 成片在 video/out/

改旁白：改 `script.json` 的字幕，换掉 `vo/` 里对应的录音，再跑 `build.sh`。镜头和时间表在 `stage.js`；抽查某几秒的画面用 `node render.mjs still 12 40`。封面用 `node cover.mjs <网站地址>` 生成（比如 `pnpm preview` 起的本地地址），输出 `out/cover.jpg`。

## 来源与授权

- 节目目录和文稿：社区维护的睡前消息文稿存档，站内只放概括、短引文和原文链接。
- 照片：维基共享资源，逐张署名，见 `/about#photo`。
- 标题字体：朱雀仿宋（SIL OFL 1.1）压窄后取子集。
- 12 张主题插图由 AI 生成，提示词在 `art/prompts/`。
