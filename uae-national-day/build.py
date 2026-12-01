#!/usr/bin/env python3
"""Writes index.html for one version of the UAE National Day edit.

    python3 build.py --music khaleeji|heritage --zoom on|off

Every cut lands on a beat of the chosen track (beat times measured with
`hyperframes audio --only beats`), so each music option has its own cut list.
Footage is the original, unstabilised rough cut, trimmed into assets/clips/.
"""
import argparse, json

MUSIC = {
    # festive Khaleeji, 118 BPM
    "khaleeji": {
        "src": "assets/music/khaleeji-a.mp3",
        "volume": 0.8,
        "beats": [0.03, 0.55, 1.05, 1.56, 2.06, 2.58, 3.08, 3.6, 4.11, 4.62, 5.12, 5.62, 6.13, 6.64, 7.16,
                  7.67, 8.18, 8.69, 9.2, 9.7, 10.21, 10.71, 11.22, 11.73, 12.23, 12.74, 13.26, 13.77, 14.28,
                  14.78, 15.29, 15.79, 16.3, 16.82, 17.32, 17.84, 18.34, 18.86, 19.36, 19.86, 20.38, 20.89,
                  21.39, 21.91, 22.41, 22.91, 23.43, 23.93, 24.43, 24.94, 25.45],
    },
    # majestic Emirati Ayyala / Razfa, 100 BPM
    "heritage": {
        "src": "assets/music/emirati-heritage.mp3",
        "volume": 1.0,
        "beats": [0.04, 0.65, 1.25, 1.83, 2.44, 3.04, 3.65, 4.24, 4.84, 5.43, 6.04, 6.64, 7.24, 7.83, 8.45,
                  9.04, 9.64, 10.24, 10.85, 11.45, 12.04, 12.64, 13.24, 13.85, 14.45, 15.04, 15.64, 16.25,
                  16.84, 17.43, 18.04, 18.64, 19.25, 19.84, 20.45, 21.05, 21.64, 22.23, 22.84, 23.45, 24.05,
                  24.64, 25.25],
    },
}

# clip file, beats on khaleeji, beats on heritage, camera move, transform-origin
# Moves: push (slow push-in), pull (start close, ease out), punch (hold, beat punch-in)
SHOTS = [
    ("c01-wide", 5, 4, "push", "50% 40%"),
    ("c02-cake", 5, 4, "pull", "50% 55%"),
    # alternate: a reaction after taking the cake, then someone taking one
    ("c03-cream-pick", 3, 2, "push", "50% 40%"),  # reaching in, mouth closed
    ("c05-pink-take", 3, 3, "pull", "50% 60%"),
    ("r-beard-react", 3, 2, "punch", "55% 30%"),
    ("c06-maroon-take", 3, 3, "push", "50% 55%"),
    ("r-brown-react", 2, 2, "pull", "50% 35%"),
    ("c09-hijab-take", 2, 2, "push", "40% 55%"),
    ("r-burgundy-react", 3, 3, "punch", "50% 35%"),
    ("c10-white-take", 3, 2, "pull", "50% 55%"),
    ("r-glasses-react", 2, 2, "push", "45% 30%"),
    ("c08-navy-take", 3, 3, "pull", "45% 55%"),
    ("r-shirt-react", 3, 2, "punch", "50% 35%"),
    ("c13-floral-take", 3, 2, "push", "50% 55%"),
    ("c14-floral-smile", 5, 4, "push", "50% 32%"),
]
import subprocess
def clip_len(name):  # a clip shorter than its slot is slowed with data-playback-rate
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                          f"assets/clips/{name}.mp4"], capture_output=True, text=True).stdout
    return float(out)
OUTRO = 5.17
ZOOM_THROUGH_AFTER = {"c01-wide", "c06-maroon-take", "c10-white-take"}

ap = argparse.ArgumentParser()
ap.add_argument("--music", choices=MUSIC, default="khaleeji")
ap.add_argument("--zoom", choices=["on", "off"], default="on")
ap.add_argument("--swap", action="store_true", help="swap the 5s shot (cream pick) with the 11s shot (brown reaction)")
a = ap.parse_args()
m = MUSIC[a.music]
beats = m["beats"]
col = 1 if a.music == "khaleeji" else 2
if a.swap:  # each clip keeps its own slot length; only their places change
    SHOTS = list(SHOTS)
    i = next(k for k, s in enumerate(SHOTS) if s[0] == "c03-cream-pick")
    j = next(k for k, s in enumerate(SHOTS) if s[0] == "r-brown-react")
    SHOTS[i], SHOTS[j] = SHOTS[j], SHOTS[i]

# Cut list on the beat grid
cuts, bi = [], 0
for s in SHOTS:
    start = 0.0 if bi == 0 else beats[bi]
    bi += s[col]
    cuts.append((s, round(start, 3), round(beats[bi] - start, 3)))
content_end = round(beats[bi], 3)
total = round(content_end + OUTRO, 3)

videos, cams = [], []
for i, (s, start, dur) in enumerate(cuts, 1):
    name, *_, origin = s
    rate = ""
    L = clip_len(name)
    if L < dur + 0.02:
        rate = f' data-playback-rate="{max(0.8, round((L - 0.03) / dur, 3))}"'
    videos.append(
        f'      <div id="cam{i:02d}" class="cam" style="z-index: {i}; transform-origin: {origin}">'
        f'<video id="v{i:02d}" class="clip" src="assets/clips/{name}.mp4" data-start="{start}" '
        f'data-duration="{dur}" data-track-index="0"{rate} muted playsinline></video></div>'
    )
    cams.append([f"#cam{i:02d}", start, dur, s[3], name])

last_start, last_dur = cuts[-1][1], cuts[-1][2]
card_start = round(last_start + 0.05, 3)
card_dur = round(content_end - card_start, 3)

camera_js = ""
if a.zoom == "on":
    lines = []
    for sel, start, dur, move, name in cams:
        zt = name in ZOOM_THROUGH_AFTER
        d = round(dur - 0.16, 3) if zt else dur  # leave room for the zoom-through
        if move == "push":
            end = 1.13
            lines.append(f'tl.fromTo("{sel}", {{ scale: 1.02 }}, {{ scale: {end}, duration: {d}, ease: "power1.inOut" }}, {start});')
        elif move == "pull":
            end = 1.03
            lines.append(f'tl.fromTo("{sel}", {{ scale: 1.2 }}, {{ scale: {end}, duration: {d}, ease: "power2.out" }}, {start});')
        else:  # punch-in on the shot's middle beat
            end = 1.18
            mid = min((b for b in beats if b > start + dur * 0.4), default=start + dur / 2)
            lines.append(f'tl.fromTo("{sel}", {{ scale: 1.02 }}, {{ scale: 1.04, duration: {round(mid - start - 0.06, 3)}, ease: "none" }}, {start});')
            lines.append(f'tl.to("{sel}", {{ scale: {end}, duration: 0.16, ease: "expo.out" }}, {round(mid - 0.06, 3)});')
        if zt:
            lines.append(f'tl.to("{sel}", {{ scale: {round(end + 0.3, 2)}, duration: 0.16, ease: "power3.in" }}, {round(start + dur - 0.16, 3)});')
    camera_js = "\n      ".join(["// Optical zoom: slow pushes, pull-outs, beat punch-ins and zoom-through cuts."] + lines)

cake_cut = cuts[1][1]
html = f"""<!doctype html>
<!-- Generated by build.py (--music {a.music} --zoom {a.zoom}{" --swap" if a.swap else ""}). Edit build.py, then re-run it. -->
<html lang="en" data-resolution="portrait">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1080, height=1920" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ margin: 0; width: 1080px; height: 1920px; overflow: hidden; background: #0b0b0c; }}
      #root {{ position: relative; width: 100%; height: 100%; overflow: hidden; background: #0b0b0c; }}
      .cam {{ position: absolute; inset: 0; overflow: hidden; }}
      .cam video, #outro {{ position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }}
      #flash, #dip {{ position: absolute; inset: 0; opacity: 0; pointer-events: none; }}
      #flash {{ background: #fff; z-index: 40; }}
      #dip {{ background: #000; z-index: 60; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{total}" data-width="1080" data-height="1920">
      <!-- Wide on the Allegiance wall + cake, the cake close-up, then people taking the cake -->
{chr(10).join(videos)}

      <div id="flash"></div>

      <div id="endcard" data-composition-id="endcard" data-composition-src="compositions/endcard.html"
        data-start="{card_start}" data-duration="{card_dur}" data-track-index="1" data-track-kind="graphics"
        data-width="1080" data-height="1920" style="position: absolute; inset: 0; z-index: 50"></div>

      <div id="dip"></div>

      <!-- Allegiance outro -->
      <video id="outro" class="clip" src="assets/outro/allegiance-outro.mp4" data-start="{content_end}"
        data-duration="{OUTRO}" data-track-index="0" muted playsinline style="z-index: 70"></video>

      <!-- Music, fading out under the outro -->
      <audio id="music" src="{m['src']}" data-start="0" data-duration="{total}" data-track-index="2"
        data-volume="{m['volume']}" data-fade-out="3.2"></audio>
    </div>
    <script>
      const tl = gsap.timeline({{ paused: true }});
      {camera_js}

      // White flash on the cake reveal.
      tl.fromTo("#flash", {{ opacity: 0 }}, {{ opacity: 0.5, duration: 0.05, ease: "none" }}, {round(cake_cut - 0.05, 3)});
      tl.to("#flash", {{ opacity: 0, duration: 0.3, ease: "power2.out" }}, {cake_cut});

      // Dip to black into the outro.
      tl.fromTo("#dip", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.3, ease: "power2.in" }}, {round(content_end - 0.3, 3)});

      window.__timelines["main"] = tl;
    </script>
  </body>
</html>
"""
open("index.html", "w").write(html)

# Keep the end card's clip lengths equal to its slot.
ec = open("compositions/endcard.html").read()
import re
ec = re.sub(r'(id="ec-(?:scrim|block)" class="clip" data-start="0" data-duration=")[0-9.]+', rf"\g<1>{card_dur}", ec)
open("compositions/endcard.html", "w").write(ec)

print(json.dumps({"music": a.music, "zoom": a.zoom, "content_end": content_end, "total": total,
                  "cuts": [(c[0][0], c[1], c[2]) for c in cuts]}, indent=1))
