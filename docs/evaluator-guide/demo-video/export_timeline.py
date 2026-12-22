"""Write an FCPXML 1.9 (and a CMX3600 EDL) for DaVinci Resolve from the segments the assembler joined.

The segments are the same files the assembler used, so Resolve relinks by path. The mp4 joins segments with a 0.4 s dissolve (10 frames, picture and
sound) at every join except clip 3 into clip 4; here they are hard cuts, so put a 10-frame cross dissolve on each and overlap the audio. The app clips are
1280x720 (scale them to the 1920x1080 timeline), the mp4 has the music bed, the "3x speed" labels and -16 LUFS loudness, and these source clips do not.
Usage: python3 export_timeline.py <segments.json> <out_dir>
"""
import json
import sys
from pathlib import Path

FPS = 25
HERE = Path(__file__).resolve().parent
GUIDE = HERE.parent
seg_json, out_dir = Path(sys.argv[1]), Path(sys.argv[2])
cards = Path(sys.argv[3]) if len(sys.argv) > 3 else HERE / "cards"
data = json.loads(seg_json.read_text())
FILES = {
    "opening": HERE / "opening" / "opening.mp4", "clip2": HERE / "clips" / "clip2.mp4", "card1": cards / "card1.mp4",
    "clip3": HERE / "clips" / "clip3.mp4", "clip4": HERE / "clips" / "clip4.mp4", "card2": cards / "card2.mp4",
    "clip5": HERE / "clips" / "clip5.mp4", "card3": cards / "card3.mp4", "clip6": HERE / "clips" / "clip6.mp4", "closing": cards / "closing.mp4",
}
FORMAT = {n: ("r2" if n.startswith("clip") else "r1") for n in FILES}   # r1 1920x1080 (timeline), r2 1280x720 (the app clips)


def frames(sec):
    return round(sec * FPS)


def tc(n):
    return f"{n // (FPS * 3600):02d}:{n // (FPS * 60) % 60:02d}:{n // FPS % 60:02d}:{n % FPS:02d}"


names = list(FILES)
lens = [frames(data["durations"][n]) for n in names]
res, spine, edl, cursor = [], [], ["TITLE: EIOS demo", "FCM: NON-DROP FRAME", ""], 0
for i, (n, L) in enumerate(zip(names, lens), 1):
    res.append(f'<asset id="a{i}" name="{n}" start="0s" duration="{L}/{FPS}s" hasVideo="1" hasAudio="1" format="{FORMAT[n]}" audioChannels="1" audioRate="44100">'
               f'<media-rep kind="original-media" src="{FILES[n].resolve().as_uri()}"/></asset>')
    spine.append(f'<asset-clip ref="a{i}" name="{n}" offset="{cursor}/{FPS}s" start="0s" duration="{L}/{FPS}s" format="{FORMAT[n]}"/>')
    edl += [f"{i:03d}  {n[:8].upper():<8} AA/V  C        {tc(0)} {tc(L)} {tc(cursor)} {tc(cursor + L)}", f"* FROM CLIP NAME: {FILES[n].name}", ""]
    cursor += L
xml = f'''<?xml version="1.0" encoding="UTF-8"?>
<fcpxml version="1.9"><resources><format id="r1" name="FFVideoFormat1080p25" frameDuration="1/{FPS}s" width="1920" height="1080"/><format id="r2" name="FFVideoFormat720p25" frameDuration="1/{FPS}s" width="1280" height="720"/>
{chr(10).join(res)}
</resources><library><event name="EIOS demo"><project name="EIOS demo"><sequence format="r1" duration="{cursor}/{FPS}s" tcStart="0s" tcFormat="NDF">
<spine>
{chr(10).join(spine)}
</spine></sequence></project></event></library></fcpxml>
'''
out_dir.mkdir(parents=True, exist_ok=True)
(out_dir / "eios-demo.fcpxml").write_text(xml)
(out_dir / "eios-demo.edl").write_text("\n".join(edl))
print(f"wrote {out_dir}/eios-demo.fcpxml and .edl ({cursor / FPS:.1f} s, {len(names)} segments)")
