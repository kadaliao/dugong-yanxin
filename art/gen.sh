#!/bin/sh
# 用法: art/gen.sh <主题...>   同时最多 4 张，已有的图不会重复生成
cd "$(dirname "$0")/.." || exit 1
printf '%s\n' "$@" | xargs -P 4 -n 1 sh art/one.sh
