# EIOS demo video

`eios-demo.mp4` (1920x1080, 25 fps, about 4:11, -16 LUFS) is the LinkedIn cut: the opening, the five guide clips (2-6) with three chapter cards, and the closing.
`eios-demo-clean.mp4` is the same picture with the narration only (no music bed). `eios-demo.srt` is the narration as subtitles. `eios-demo-thumb.png` is a cover frame.
`eios-demo.fcpxml` / `.edl` rebuild the 10 segments in DaVinci Resolve (hard cuts; see export_timeline.py for what the mp4 adds).

## Build order
The videos, narration, music and card art are too large for the repository and are not in a clone; the scripts need them in place. Set `GUIDE_FONTS` to a folder with Schibsted Grotesk as `Schibsted.ttf` and JetBrains Mono as `JBMono.ttf`.

1. `compose_opening.py <work> ../slide-06/slide-06.mp4 <silent.mp4>` renders the opening picture; its audio (voice + music) is in opening/assets (mixed with ffmpeg, voices at 0.6, 7.6, 13.4, 24.4 s).
2. `build_clips.py` makes clips/clipN.mp4 from sources/ (trim, drop duplicate lines, time-lapse the waits, lay the narration down).
3. `compose_cards.py cards/assets <dir>` renders the three chapter cards and the closing with their audio.
4. `assemble.py <cards_dir> <out.mp4>` joins everything (dissolves, "3x speed" labels, music bed, loudness).
5. `make_subtitles.py <out.segments.json> <cards_dir> <out.srt>`; `export_timeline.py <out.segments.json> . <cards_dir>`.

## Editing decisions (why the cut differs from the guide clips)
- Each line the chapter cards or the closing now say is cut from the clip that used to say it ("Now, the report.", "Next.", clip 3's "Now, try to catch it out.", clip 6's "AI proposes. Two people decide...").
- Waits longer than 2.6 s between spoken lines (typing a question, "Working, 3 s") run at 3x, eased, with a "3x speed" label; the answer still arrives at real speed.
- A clip that follows a dissolve holds its first frame for 0.5 s so its first word is not under the crossfade.
- The guide clips in ../slide-0N/ are unchanged.
