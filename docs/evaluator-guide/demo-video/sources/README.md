# Clip sources for the demo video

Each clipN/ holds the silent composed render of the guide clip (silent.mp4, 1280x720 25 fps), the narration start times (lines.json, seconds into the
silent render) and the narration lines (vo/L<n>.mp3, Magnific audio_tts voice 1421, eleven_v3, stability 0.6).
`../build_clips.py` re-times the long waits (retime.py), lays the narration down without overlap (tools/mux_safe.py) and writes ../clips/clipN.mp4.

Demo-only differences from the guide clips (the guide clips in ../../slide-0N/ are unchanged):
- clip4: the last line is cut after "A device, a payment, and a clock." (the chapter card now says "Now, the report."), and the silent render ends 1.6 s
  after that line (the picture is static from 48.2 s to 53.0 s).
- clip5: the last line is cut after "...just like freezing the money." (it ended on "Next."), and 1.3 s of the static hold (47.4 s to 48.7 s) is removed.
