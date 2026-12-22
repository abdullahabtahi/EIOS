#!/bin/sh
# The opening's audio: four voice lines (L1-L4) at fixed starts under a 30 s music bed played twice (crossfaded 2 s), 0.20 volume, faded in and out.
# usage: mix_opening_audio.sh <silent_video.mp4> <out.mp4>   (run from demo-video/opening/assets)
cd "$(dirname "$0")/assets" || exit 1
dur=34.8
ffmpeg -nostdin -v error -y -i "$1" -i L1.mp3 -i L2.mp3 -i L3.mp3 -i L4.mp3 -i music.mp3 -i music.mp3 -filter_complex \
"[1:a]adelay=600|600[v1];[2:a]adelay=7600|7600[v2];[3:a]adelay=13400|13400[v3];[4:a]adelay=24400|24400[v4];\
[5:a][6:a]acrossfade=d=2,volume=0.20,afade=t=in:d=1.2,afade=t=out:st=31.3:d=3.5[m];\
[v1][v2][v3][v4][m]amix=inputs=5:normalize=0:duration=longest,apad=whole_dur=$dur[a]" \
-map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k -t $dur "$2"
