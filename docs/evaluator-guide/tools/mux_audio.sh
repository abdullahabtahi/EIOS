#!/bin/sh
# The audio is padded with silence and the clip is cut at the VIDEO's own length (-t), so the tail where the camera returns to the full frame is kept.
# apad uses whole_dur so the padded audio is finite (a bare apad is endless and has run away to tens of MB).
# usage: mux_audio.sh video.mp4 out.mp4 "delay_ms:file" ...   mixes narration lines at fixed start times (no normalisation)
video="$1"; out="$2"; shift 2
dur=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$video")
inputs=""; filt=""; labels=""; i=1
for spec in "$@"; do
  d="${spec%%:*}"; f="${spec#*:}"
  inputs="$inputs -i $f"
  filt="$filt[$i:a]adelay=${d}|${d},volume=1.0[a$i];"
  labels="$labels[a$i]"; i=$((i+1))
done
n=$((i-1))
ffmpeg -nostdin -v error -y -i "$video" $inputs -filter_complex "${filt}${labels}amix=inputs=$n:normalize=0:duration=longest,apad=whole_dur=$dur[a]" \
  -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 128k -t "$dur" -movflags +faststart "$out"
