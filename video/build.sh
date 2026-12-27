#!/bin/sh
# 先 pnpm build 出网站，再跑这个：字幕时间 → 分段渲染（并行）→ 声音 → 合成 out/督工岩芯-介绍.mp4
cd "$(dirname "$0")" || exit 1; mkdir -p out
[ "$1" = mux ] || { python3 cues.py >/dev/null; for g in "B" "D A" "H C" "F E G"; do node render.mjs seg $g & done; uv run -q --with numpy python audio.py; wait; }
cd out && for s in A B C D E F G H; do echo "file seg-$s.mp4"; done > list.txt
ffmpeg -v error -y -f concat -safe 0 -i list.txt -i mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -movflags +faststart -metadata title="督工岩芯：把七年的《睡前消息》压成一根岩芯" "督工岩芯-介绍.mp4"
