#!/bin/sh
# 生成一张主题插图: art/one.sh <主题>
k="$1"; [ -f "art/raw/$k.png" ] && { echo "skip $k"; exit 0; }
s=$(date +%s)
if python3 "$HOME/.claude/skills/image-gen/scripts/gen_image.py" --prompt-file "art/prompts/$k.txt" --out "art/raw/$k.png" --model gpt-image-2.6-sunburst --size 1536x1024 --quality high --background transparent >"art/raw/$k.log" 2>&1
then echo "ok $k $(( $(date +%s)-s ))s"; else echo "FAIL $k: $(tail -c 200 "art/raw/$k.log")"; fi
