# Demo-video cards and closing (2026-10-21)

- Stills (assets/trip3, doc2, lev1, chn1.png): Magnific `images_generate`, mode auto, 16:9, 3 variants per prompt (75 credits each), style references = the two landing-orbit style images used for slide 7. Generated art, no text in the images.
- Motion (assets/trip, doc, lev, chn.mp4): Magnific `video_generate`, bytedance-seedance-pro-2.5, 1080p, 5 s, no music, start frame = the still above. 3,950 credits each. The compose step gates the generator's ground/halo and caps highlights.
- Voice (V1-V3, E1, E2.mp3): Magnific `audio_tts`, voice 1421 (catalog), eleven_v3, stability 0.6 (same as every clip). Lines: "First, try to catch it out." / "Now, the report." / "Now ask it to act." / "The AI proposed. Two people decided. And the record can't be quietly changed." / "This is EIOS."
- Music (endmusic.mp3): Magnific `audio_music_generate`, google-lyria-3, 30 s instrumental, 80 credits. Under the closing at 0.22.
- Built by ../compose_cards.py; joined and loudness-normalised (-16 LUFS) by ../assemble.py; ../export_timeline.py writes the Resolve FCPXML and EDL.
- Spend this segment: images 12 x 75 = 900, video 4 x 3,950 = 15,800, voice about 34, music 80.

## Added 2026-10-21 (second pass)
- assets/bed.mp3: Magnific `audio_music_generate`, google-lyria-3-pro, 144 s instrumental ambient bed, 160 credits (two earlier prompts were rejected by the content policy). Runs under clips 2-6 at -32 dB, ducked under the narration.
- AI upscaling was tested (Topaz Proteus/Gaia, 3 s samples, 180 credits each, 720 in total) and not used: no visible gain on the text over Lanczos + unsharp, with ghosting in flat areas.
- The cards, opening and closing are rendered natively at 1920x1080; the app clips are 1280x720 recordings scaled up.
