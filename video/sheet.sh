#!/bin/sh
# 把 out/still-*.jpg 拼成总览图
cd "$(dirname "$0")/out" && ffmpeg -v error -y -pattern_type glob -i 'still-*.jpg' -vf "scale=960:-1,tile=${1:-3x3}:padding=6" -frames:v 1 sheet.jpg
