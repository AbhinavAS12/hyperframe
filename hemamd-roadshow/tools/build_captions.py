"""Builds compositions/captions.html from the timed caption spec below.

Each group: (start, end, [(style, text, in_time), ...]).
Styles mirror the reference video's caption language:
  s  - small white Montserrat bold lead-in
  si - small white Montserrat italic lead-in
  b  - big white Montserrat ExtraBold
  ec - big cyan Playfair Display bold-italic emphasis
  ey - big yellow Playfair Display bold-italic emphasis
  gc - huge cyan Montserrat Black (venue / company names)
  gg - huge orange->yellow gradient Montserrat Black (places, dates, times)
"""
import html, pathlib, re, sys

GROUPS = [
    (0.15, 0.95, [("ey", "Namaskara!", 0.15)]),
    (0.95, 2.05, [("s", "Nanu", 0.95), ("ec", "Hemant", 1.29)]),
    (2.10, 4.04, [("s", "I will be in", 2.10), ("gg", "BENGALURU", 3.46)], "mid"),
    (4.04, 6.40, [("s", "on", 4.04), ("gg", "12th & 13th", 4.08), ("ec", "December", 5.38)]),
    (6.40, 7.56, [("s", "from", 6.40), ("gg", "10 AM – 8 PM", 6.54)]),
    (7.56, 9.60, [("s", "and I would love to", 7.56), ("ec", "catch up", 8.95)]),
    (9.60, 11.94, [("s", "with you over a", 9.60), ("ey", "tea or coffee.", 10.71)]),
    (11.94, 13.09, [("s", "We can have a", 11.94), ("ec", "private,", 12.61)]),
    (13.09, 14.95, [("b", "no-pressure", 13.09), ("ey", "one-on-one discussion", 13.69)]),
    (14.99, 16.20, [("s", "about your", 14.99), ("gg", "UAE", 15.47), ("b", "portfolio", 15.65)]),
    (16.20, 18.25, [("s", "and", 16.20), ("b", "business setup", 16.38), ("ec", "opportunities", 17.34)], "mid"),
    (18.25, 19.20, [("s", "in", 18.25), ("gg", "DUBAI", 18.39)], "mid"),
    (19.20, 20.95, [("s", "and what to expect in", 19.20), ("gg", "2027", 20.03)]),
    (21.00, 22.95, [("s", "whether it makes sense", 21.00), ("b", "to exit", 22.24)]),
    (22.95, 24.46, [("si", "or", 23.06), ("ey", "double down.", 23.52)]),
    (24.46, 26.10, [("s", "Let me know", 24.46), ("ec", "what time suits you", 25.00)], "hip"),
    (26.10, 27.22, [("s", "and I'll", 26.10), ("ey", "reserve a slot", 26.69)], "hip"),
    (27.22, 29.40, [("s", "it would be great to", 27.22), ("ec", "catch up with you!", 28.06)], "hip"),
]

# "Ritz-Carlton" (source 2.70-3.2667 s) was cut out of the footage, so every
# time after the cut is shifted earlier by its length. Times above are in
# source-footage seconds; shift() maps them onto the edited timeline.
#
# Two edits of the same take ("python3 tools/build_captions.py a|b"):
#   a: cut 2.70 -> 3.2667 s (keeps a faint "-ton" before "Bengaluru")
#   b: cut 2.71 -> 3.4567 s audio / 2.70 -> 3.4667 s video, 20 ms crossfade;
#      the joined "in Bengaluru" with no remnant of "Carlton"
OPTIONS = {
    "a": dict(cut=(2.70, 3.266667), footage="assets/video/roadshow-edit.mp4"),
    "b": dict(cut=(2.70, 3.466667), footage="assets/video/roadshow-edit-b.mp4"),
    # c: the supplied ElevenLabs voiceover ("I will be in ITC Windsor, Bengaluru
    #    on 19th and 20th December") replaces source 2.0667-5.9667 s and runs
    #    2.0667-6.5 s on the new timeline, so later times move 0.5333 s later.
    "c": dict(insert=(2.066667, 5.966667, 6.5), footage="assets/video/roadshow-edit-c.mp4"),
}
VO_GROUPS = [  # option c, already in new-timeline seconds
    (2.07, 4.17, [("s", "I will be in", 2.09), ("gc", "ITC Windsor", 2.66), ("gg", "BENGALURU", 3.52)], "mid"),
    (4.17, 6.50, [("s", "on", 4.18), ("gg", "19th & 20th", 4.36), ("ec", "December", 5.70)], "mid"),
]
OPTION = sys.argv[1] if len(sys.argv) > 1 else "b"
if "insert" in OPTIONS[OPTION]:
    INS_AT, SRC_RESUME, NEW_RESUME = OPTIONS[OPTION]["insert"]
    CUT_IN, CUT_OUT = INS_AT, INS_AT - (NEW_RESUME - INS_AT) + (SRC_RESUME - INS_AT)
    def shift(t):
        if t >= SRC_RESUME:
            return t + (NEW_RESUME - SRC_RESUME)
        return INS_AT if t >= INS_AT else t
else:
    CUT_IN, CUT_OUT = OPTIONS[OPTION]["cut"]
    def shift(t):
        if t >= CUT_OUT:
            return t - (CUT_OUT - CUT_IN)
        return CUT_IN if t >= CUT_IN else t
GROUPS = [(shift(s0), shift(e0), [(st, tx, shift(t)) for st, tx, t in ln], *o) for s0, e0, ln, *o in GROUPS]
if OPTION == "c":
    GROUPS[2:4] = VO_GROUPS
    # "from" now follows the voiceover directly (new 6.61 s): open that group as the voiceover ends.
    s4, e4, l4, *o4 = GROUPS[4]
    GROUPS[4] = (6.52, e4, [(l4[0][0], l4[0][1], 6.55)] + l4[1:], *o4)
DURATION = round(29.466667 - (CUT_OUT - CUT_IN), 2)

groups_html, lines_js = [], []
for gi, (start, end, lines, *opt) in enumerate(GROUPS):
    mid = f" {opt[0]}" if opt else ""
    rows = []
    for li, (style, text, t) in enumerate(lines):
        lid = f"c{gi}-{li}"
        rows.append(f'        <div id="{lid}" class="ln {style}"><span>{html.escape(text)}</span></div>')
        lines_js.append(f'    ["{lid}", "{style}", {t - start:.2f}],')
    groups_html.append(
        f'      <div id="cg{gi}" class="cg clip" data-start="{start:.2f}" data-duration="{end - start:.2f}" data-track-index="0">\n'
        f'       <div id="cg{gi}-in" class="cg-in{mid}">\n' + "\n".join(rows) + "\n       </div>\n      </div>"
    )

group_js = ",\n".join(f'    ["cg{gi}", {s:.2f}, {e:.2f}]' for gi, (s, e, *_) in enumerate(GROUPS))

doc = f"""<template>
  <style>
    #root {{ position: absolute; inset: 0; overflow: visible; }}
    .cg {{ position: absolute; left: 0; right: 0; top: 0; bottom: 0; overflow: visible; }}
    .cg-in {{
      position: absolute; left: 0; right: 0; bottom: 690px;
      display: flex; flex-direction: column; align-items: center;
      text-align: center; overflow: visible; padding-right: 36px;
      filter: drop-shadow(0 4px 14px rgba(0, 0, 0, 0.55)) drop-shadow(0 1px 2px rgba(0, 0, 0, 0.6));
    }}
    /* last shot (standing by the awards): sit the captions at hip height */
    .cg-in.hip {{ bottom: 810px; }}
    .cg-in.mid {{ top: 0; bottom: 0; justify-content: center; }}
    .ln {{ display: block; white-space: nowrap; line-height: 0.98; color: #ffffff; }}
    .ln span {{ display: inline-block; }}
    .s  {{ font-family: "Montserrat"; font-weight: 700; font-size: 50px; letter-spacing: -0.01em; margin-bottom: 4px; }}
    .si {{ font-family: "Montserrat"; font-weight: 600; font-style: italic; font-size: 50px; margin-bottom: 4px; }}
    .b  {{ font-family: "Montserrat"; font-weight: 800; font-size: 100px; letter-spacing: -0.02em; }}
    .ec, .ey {{ font-family: "Playfair Display"; font-weight: 800; font-style: italic; font-size: 112px; letter-spacing: -0.01em; line-height: 1.02; }}
    .ec, .ey {{ margin-top: 8px; }}
    .b, .gc, .gg {{ margin-top: 4px; }}
    .ec {{ color: #2ef3f0; }}
    .ey {{ color: #f0f53a; }}
    .gc {{ font-family: "Montserrat"; font-weight: 900; font-size: 128px; letter-spacing: -0.03em; color: #2ef3f0; }}
    .gg {{ font-family: "Montserrat"; font-weight: 900; font-size: 126px; letter-spacing: -0.03em; }}
    .gg span {{
      background: linear-gradient(90deg, #f7a42b 0%, #f4c928 45%, #e9f43a 100%);
      -webkit-background-clip: text; background-clip: text; color: transparent;
      padding: 0 0.04em;
    }}
  </style>
  <div id="root" data-composition-id="captions" data-width="1080" data-height="1920">
{chr(10).join(groups_html)}
  </div>
  <script>
    const GROUPS = [
{group_js}
    ];
    const LINES = [
{chr(10).join(lines_js)}
    ];
    const FONT = {{
      s: ["Montserrat", 700, 50], si: ["Montserrat", 600, 50], b: ["Montserrat", 800, 100],
      ec: ["Playfair Display", 800, 112], ey: ["Playfair Display", 800, 112],
      gc: ["Montserrat", 900, 128], gg: ["Montserrat", 900, 126],
    }};
    const hf = window.__hyperframes;
    LINES.forEach(([id, style]) => {{
      const el = document.getElementById(id);
      const [fontFamily, fontWeight, base] = FONT[style];
      if (hf && hf.fitTextFontSize) {{
        const r = hf.fitTextFontSize(el.textContent, {{ fontFamily, fontWeight, maxWidth: 780, baseFontSize: base, minFontSize: 40, step: 2 }});
        el.style.fontSize = Math.min(base, r.fontSize) + "px";
      }}
    }});

    const tl = gsap.timeline({{ paused: true }});
    const groupStart = Object.fromEntries(GROUPS.map(([id, s]) => [id, s]));
    LINES.forEach(([id, style, t]) => {{
      const gid = id.split("-")[0].replace("c", "cg");
      const at = groupStart[gid] + t;
      const big = style !== "s" && style !== "si";
      tl.fromTo("#" + id,
        {{ opacity: 0, y: big ? 46 : 22, scale: big ? 0.82 : 0.94 }},
        {{ opacity: 1, y: 0, scale: 1, duration: big ? 0.32 : 0.22, ease: big ? "back.out(1.7)" : "power3.out" }},
        at);
    }});
    GROUPS.forEach(([id, s, e]) => {{
      const inner = "#" + id + "-in";
      tl.fromTo(inner, {{ opacity: 1 }}, {{ opacity: 0, duration: 0.14, ease: "power2.in" }}, e - 0.14);
      tl.set(inner, {{ opacity: 0, visibility: "hidden" }}, e);
    }});
    tl.set({{}}, {{}}, {DURATION});
    window.__timelines["captions"] = tl;
  </script>
</template>
"""
SQUARE = len(sys.argv) > 2 and sys.argv[2] == "square"
if SQUARE:
    # 1080x1080 cut: same captions, placed for the square frame (see ../hemamd-roadshow-square).
    doc = doc.replace('data-height="1920"', 'data-height="1080"')
    doc = doc.replace("bottom: 690px;", "bottom: 110px;").replace(".cg-in.hip {{ bottom: 810px; }}".replace("{{", "{").replace("}}", "}"), ".cg-in.hip { bottom: 130px; }")
    # Smaller type for the square frame: every caption size x TEXT_SCALE.
    TEXT_SCALE = 0.8
    doc = re.sub(r"font-size: (\d+)px", lambda m: f"font-size: {round(int(m.group(1)) * TEXT_SCALE)}px", doc)
    doc = re.sub(r'(\["(?:Montserrat|Playfair Display)", \d+, )(\d+)\]', lambda m: f"{m.group(1)}{round(int(m.group(2)) * TEXT_SCALE)}]", doc)
    doc = doc.replace("minFontSize: 40", "minFontSize: 32")
    out = pathlib.Path(__file__).resolve().parent.parent.parent / "hemamd-roadshow-square" / "compositions" / "captions.html"
else:
    out = pathlib.Path(__file__).resolve().parent.parent / "compositions" / "captions.html"
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(doc)
print("wrote", out, len(GROUPS), "groups")
if SQUARE:
    sys.exit(0)

# Keep index.html in step with the chosen edit.
idx = pathlib.Path(__file__).resolve().parent.parent / "index.html"
h = idx.read_text()
# The city/hotel cutaway: Bangalore aerial for a/b, the ITC Windsor clip for c.
bng_end = NEW_RESUME if OPTION == "c" else GROUPS[2][1]
cover_src = "assets/video/hotel-broll.mp4" if OPTION == "c" else "assets/video/bangalore-broll.mp4"
h = re.sub(r'(id="bangalore"[\s\S]*?src=")[^"]+', lambda m: m.group(1) + cover_src, h)
h = re.sub(r'src="assets/video/roadshow-edit[^"]*"', f'src="{OPTIONS[OPTION]["footage"]}"', h)
h = re.sub(r'data-duration="2[89]\.\d+"', f'data-duration="{DURATION:.2f}"', h)
h = re.sub(r'(id="bangalore"[\s\S]*?data-duration=")[\d.]+', lambda m: m.group(1) + f"{bng_end - 2.05:.2f}", h)
h = re.sub(r'(id="dubai"[\s\S]*?data-start=")[\d.]+', lambda m: m.group(1) + f"{shift(16.20):.2f}", h)
h = re.sub(r'duration: [\d.]+, ease: "power1.inOut" \}, 2\.05\)', f'duration: {bng_end - 2.05:.2f}, ease: "power1.inOut" }}, 2.05)', h)
h = re.sub(r'tl\.set\(\{\}, \{\}, [\d.]+\);', f"tl.set({{}}, {{}}, {DURATION});", h)
idx.write_text(h)
print("option", OPTION, "duration", DURATION, "bangalore", 2.05, "->", round(bng_end, 3), "dubai", round(shift(16.20), 3))
