"""Draws the pocket device. Run: python build.py

One loop: the dial turns to a project, its key presses in, and the screen plays
a tiny demo. Four keys show at a time and flip over to show the next four.
Projects come from projects.json, plus any repo of yours tagged "showcase".
"""
import json, os, re, urllib.request
from html import escape
from pathlib import Path
import uharfbuzz as hb

ROOT = Path(__file__).parent
W, H, STEP = 880, 520, 4.4          # size, and seconds spent on each project
FEATURED = 8                        # projects that get a key and a demo; the rest go in the library
COLORS = ["#ff5a1f", "#8f7bff", "#4a93ff", "#22c58b", "#f0a500", "#e2559f", "#16b3c4", "#7cb518"]
ORANGE, INK = "#ff5a1f", "#23272b"

# ---------- text becomes outlines, because GitHub blocks web fonts in images ----------
class Pen:
    def __init__(self, k): self.k, self.x, self.d = k, 0, []
    def p(self, *v): return " ".join(f"{self.x + a * self.k if i % 2 == 0 else -a * self.k:.1f}" for i, a in enumerate(v))
DRAW = hb.DrawFuncs()
DRAW.set_move_to_func(lambda x, y, p: p.d.append("M" + p.p(x, y)))
DRAW.set_line_to_func(lambda x, y, p: p.d.append("L" + p.p(x, y)))
DRAW.set_quadratic_to_func(lambda a, b, x, y, p: p.d.append("Q" + p.p(a, b, x, y)))
DRAW.set_cubic_to_func(lambda a, b, c, d, x, y, p: p.d.append("C" + p.p(a, b, c, d, x, y)))
DRAW.set_close_path_func(lambda p: p.d.append("Z"))
FONTS = {}
for key, file in dict(mono="JetBrainsMono-500", monob="JetBrainsMono-700", sans="SchibstedGrotesk-500", sansb="SchibstedGrotesk-700").items():
    face = hb.Face(hb.Blob.from_file_path(str(ROOT / f"assets/{file}.ttf"))); FONTS[key] = (hb.Font(face), face.upem)

def outline(text, size, font, track=0.0):
    f, upem = FONTS[font]; pen = Pen(size / upem)
    buf = hb.Buffer(); buf.add_str(text); buf.guess_segment_properties(); hb.shape(f, buf, {"liga": False, "calt": False})
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        if info.codepoint == 0: raise SystemExit(f"The font cannot draw a character in {text!r}. Use plain English letters.")
        f.draw_glyph(info.codepoint, DRAW, pen); pen.x += pos.x_advance * pen.k + track * size
    return "".join(pen.d), pen.x - track * size

def text(t, x, y, size, font, fill, track=0.0, anchor="start", fit=None):
    while fit and outline(t, size, font, track)[1] > fit: size -= .5
    d, w = outline(t, size, font, track); x -= w / 2 if anchor == "middle" else 0
    return f'<path transform="translate({x:.1f} {y})" fill="{fill}" d="{d}"/>'

# ---------- the little demos on the screen, drawn in a 190 x 170 box ----------
def demo(kind, p, on, css, total):
    """on = second in the loop when this project starts."""
    c = p.get("color", ORANGE); pc = lambda s: f"{100 * s / total:.2f}%"
    if kind == "wave":
        hs = [44, 86, 128, 70, 150, 104, 58, 132, 80, 40]
        return "".join(f'<rect class="bar" x="{8 + i * 18}" y="{85 - h / 2}" width="8" height="{h}" rx="4" fill="{ORANGE if i == 4 else "#e9eeea"}" style="animation-duration:{.9 + i % 4 * .17:.2f}s;animation-delay:-{i * .21:.2f}s"/>' for i, h in enumerate(hs))
    if kind == "file":
        css.append(f"@keyframes wipe{{0%,{pc(on + 1.0)}{{clip-path:inset(0 0 100% 0)}}{pc(on + 2.3)},100%{{clip-path:inset(0 0 0 0)}}}}@keyframes scan{{0%,{pc(on + .95)}{{transform:none;opacity:0}}{pc(on + 1.0)}{{transform:none;opacity:1}}{pc(on + 2.3)}{{transform:translateY(156px);opacity:1}}{pc(on + 2.4)},100%{{transform:translateY(156px);opacity:0}}}}")
        page = "M36 7h82l36 36v120H36z"
        lines = "".join(f'<rect x="54" y="{y}" width="{w}" height="8" rx="4" fill="#15191b"/>' for y, w in ((86, 80), (104, 62), (122, 74), (140, 48)))
        return f'<path d="{page}" fill="{c}"/><path d="M118 7v36h36z" fill="#fff" fill-opacity=".45"/>{text("PDF", 95, 112, 38, "monob", "#15191b", 0, "middle")}<g style="animation:wipe {total:g}s cubic-bezier(.5,0,.3,1) infinite"><path d="{page}" fill="#f3f6f4"/><path d="M118 7v36h36z" fill="#b9c2bd"/>{text("#", 52, 70, 38, "monob", c)}{lines}</g><rect x="22" y="5" width="146" height="4" rx="2" fill="#fff" style="animation:scan {total:g}s cubic-bezier(.5,0,.3,1) infinite" opacity="0"/>'
    if kind == "council":
        out = ""
        for i, (x, y) in enumerate(((26, 24), (164, 24), (26, 146), (164, 146))):
            css.append(f"@keyframes v{i}{{0%,{pc(on + 1.7)}{{transform:none}}{pc(on + 2.4)},100%{{transform:translate({95 - x}px,{85 - y}px)}}}}")
            out += f'<path d="M{x} {y}L95 85" stroke="{c}" stroke-opacity=".5" stroke-width="3" stroke-dasharray="5 7" class="dash"/>'
            out += f'<g style="animation:v{i} {total:g}s cubic-bezier(.6,0,.2,1) infinite"><circle cx="{x}" cy="{y}" r="18" fill="{("#8f7bff", "#ff5a1f", "#4a93ff", "#22c58b")[i]}"/></g>'
        css.append(f"@keyframes ok{{0%,{pc(on + 2.3)}{{transform:scale(0)}}{pc(on + 2.75)},100%{{transform:scale(1)}}}}")
        return out + f'<g style="transform-origin:95px 85px;animation:ok {total:g}s cubic-bezier(.2,.9,.3,1) infinite"><circle cx="95" cy="85" r="44" fill="#f3f6f4"/><path d="M76 86l13 14 26-29" fill="none" stroke="#15191b" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/></g>'
    if kind == "island":
        css.append(f"@keyframes isl{{0%,{pc(on + .8)}{{transform:scale(.42,.5)}}{pc(on + 1.35)},{pc(on + 3.6)}{{transform:none}}{pc(on + 4)},100%{{transform:scale(.42,.5)}}}}@keyframes islin{{0%,{pc(on + 1.2)}{{opacity:0}}{pc(on + 1.5)},{pc(on + 3.5)}{{opacity:1}}{pc(on + 3.6)},100%{{opacity:0}}}}")
        bars = "".join(f'<rect class="bar" x="{92 + i * 13}" y="42" width="6" height="30" rx="3" fill="{c}" style="animation-duration:{.7 + i % 3 * .2:.1f}s;animation-delay:-{i * .19:.2f}s"/>' for i in range(6))
        return f'<rect x="2" y="16" width="186" height="118" rx="12" fill="{c}" fill-opacity=".22" stroke="#e9eeea" stroke-width="4"/><path d="M62 156h66M95 134v22" stroke="#e9eeea" stroke-width="6" stroke-linecap="round"/><g style="transform-origin:95px 32px;animation:isl {total:g}s cubic-bezier(.3,1.25,.4,1) infinite"><rect x="16" y="30" width="158" height="54" rx="27" fill="#000" stroke="#ffffff" stroke-opacity=".25" stroke-width="1.5"/></g><g style="animation:islin {total:g}s linear infinite"><circle cx="46" cy="57" r="14" fill="{c}"/><path d="M42 50l11 7-11 7z" fill="#fff"/>{bars}</g>'
    if kind == "signal":
        dots = "".join(f'<circle class="hop" cx="58" cy="85" r="6" fill="{c}" style="animation-delay:-{i * .5:.1f}s"/>' for i in range(3))
        return f'<rect x="4" y="40" width="50" height="92" rx="10" fill="none" stroke="#e9eeea" stroke-width="5"/><rect x="136" y="40" width="50" height="92" rx="10" fill="none" stroke="#e9eeea" stroke-width="5"/><rect x="15" y="56" width="28" height="13" rx="5" fill="{c}"/><rect x="15" y="76" width="20" height="13" rx="5" fill="#e9eeea" fill-opacity=".5"/><rect x="147" y="56" width="20" height="13" rx="5" fill="#e9eeea" fill-opacity=".5"/><rect x="147" y="76" width="28" height="13" rx="5" fill="{c}"/>{dots}'
    return f'<circle cx="95" cy="85" r="72" fill="{c}"/>' + text(p["name"][0].upper(), 95, 116, 88, "sansb", "#fff", 0, "middle")

PALETTES = {
    "light": dict(ink="#23272b", soft="#4b5257", hole="#6d747a", off="#7f868c", edge="#ffffff", edge_a=".95", under="#8d949a",
                  body=("#eef0f1", "#dde0e2", "#c8cdd0"), side=("#a5abb0", "#70777d"), cap=("#fbfcfc", "#e3e6e8"), well=("#7d848a", "#9ea5aa", "#f4f6f7")),
    "dark": dict(ink="#eef1f2", soft="#b4bbc0", hole="#0b0d0f", off="#14171a", edge="#ffffff", edge_a=".2", under="#16191c",
                 body=("#3b4146", "#2f3438", "#24282c"), side=("#191c1f", "#0a0c0d"), cap=("#4b5258", "#3a4046"), well=("#0e1012", "#17191c", "#4a5157")),
}

def build(cfg, theme):
    P = PALETTES[theme]; INK = P["ink"]; every = cfg["projects"]; ps = every[:FEATURED]; n = len(ps)
    if not n: raise SystemExit("Add at least one project.")
    library = len(every) > n; banks = (n + 3) // 4
    # the loop: hello, one stop per featured project, then the library if there are more
    stops = [dict(kind="home", bank=0, dur=STEP, color=ORANGE)] + [dict(kind="project", i=i, bank=i // 4, dur=STEP, color=p["color"]) for i, p in enumerate(ps)]
    if library: stops.append(dict(kind="library", bank=banks - 1, dur=min(9, 3 + .45 * len(every)), color="#f3f6f4"))
    t = 0
    for st in stops: st["a"] = t; t += st["dur"]; st["b"] = t
    total, m = t, len(stops); css = []; pc = lambda v: f"{100 * v / total:.2f}%"
    run = f"{total:.2f}s"

    def shown(name, a, b, first=False):
        """Visible only between seconds a and b."""
        if first: css.append(f"@keyframes {name}{{0%,{pc(b - .3)}{{opacity:1}}{pc(b - .2)},{pc(total - .08)}{{opacity:0}}100%{{opacity:1}}}}")
        else: css.append(f"@keyframes {name}{{0%,{pc(a - .02)}{{opacity:0}}{pc(a + .06)},{pc(b - .3)}{{opacity:1}}{pc(b - .2)},100%{{opacity:0}}}}")

    # dial: always turns forward, one click per stop, so it never has to rewind
    turn = 360 / m
    css.append("@keyframes dial{" + "".join(f"{pc(st['a'])},{pc(st['b'] - .5)}{{transform:rotate({k * turn:.2f}deg);animation-timing-function:cubic-bezier(.45,0,.2,1.2)}}" for k, st in enumerate(stops)) + "100%{transform:rotate(360deg)}}")

    # ---------- screen ----------
    screens = ""
    for k, st in enumerate(stops):
        shown(f"w{k}", st["a"], st["b"], k == 0); c = st["color"]
        if st["kind"] == "library":
            row = 34; view = 196; shift_by = max(0, len(every) * row - view + 14)
            css.append(f"@keyframes lib{{0%,{pc(st['a'] + .7)}{{transform:none}}{pc(st['b'] - .9)},100%{{transform:translateY(-{shift_by}px)}}}}")
            names = "".join(f'<circle cx="352" cy="{78 + r * row}" r="6" fill="{p["color"]}"/>' + text(p["name"], 370, 86 + r * row, 22, "sansb", "#f3f6f4", -.01, fit=190) for r, p in enumerate(every))
            inner = text(str(len(every)), 68, 150, 112, "sansb", "#f3f6f4", -.03) + text("tools built,", 72, 190, 23, "mono", "#b7c1bc", -.02) + text("more coming.", 72, 222, 23, "mono", "#b7c1bc", -.02)
            inner += f'<path d="M322 62V240" stroke="#fff" stroke-opacity=".14" stroke-width="2"/><g mask="url(#fade)"><g style="animation:lib {run} cubic-bezier(.4,0,.4,1) infinite">{names}</g></g>'
        else:
            p = ps[st["i"]] if st["kind"] == "project" else {"name": cfg["name"], "screen": cfg["line"], "color": ORANGE, "demo": "wave"}
            lines = p["screen"].split("|"); tall = len(lines) > 2
            inner = text(p["name"], 70, 114 if tall else 126, 58, "sansb", "#f3f6f4", -.02, fit=268)
            inner += "".join(text(l, 72, (152 if tall else 168) + 32 * q, 23, "mono", "#b7c1bc", -.02) for q, l in enumerate(lines))
            inner += f'<g transform="translate(368 70)">{demo(p.get("demo", ""), p, st["a"], css, total)}</g>'
        css.append(f"@keyframes b{k}{{0%,{pc(st['a'])}{{transform:scaleX(0)}}{pc(st['b'] - .3)},100%{{transform:scaleX(1)}}}}")
        inner += f'<rect x="72" y="264" width="488" height="4" rx="2" fill="#fff" fill-opacity=".12"/><rect x="72" y="264" width="488" height="4" rx="2" fill="{c}" style="transform-origin:72px 0;animation:b{k} {run} linear infinite"/>'
        screens += f'<g opacity="{0 if k else 1}" style="animation:w{k} {run} linear infinite">{inner}</g>'

    # ---------- keys: four slots, each holding one cap per bank ----------
    gap = 14; kw = (W - 80 - gap * 3) / 4; keys = ""
    turns = [(st["a"], stops[k - 1]["bank"], st["bank"]) for k, st in enumerate(stops) if k and st["bank"] != stops[k - 1]["bank"]]
    if banks > 1: turns.append((total, stops[-1]["bank"], 0))
    for slot in range(4):
        x = 40 + slot * (kw + gap); caps = ""; lag = slot * .05
        for b in range(banks):
            i = b * 4 + slot; cap = ""
            face = f'<rect x="{x + 1:.1f}" y="328" width="{kw - 2:.1f}" height="136" rx="14" fill="{P["under"]}"/><rect x="{x + 1:.1f}" y="320" width="{kw - 2:.1f}" height="136" rx="14" fill="url(#cap)"/><rect x="{x + 1.8:.1f}" y="320.8" width="{kw - 3.6:.1f}" height="134.4" rx="13.2" fill="none" stroke="{P["edge"]}" stroke-opacity="{P["edge_a"]}" stroke-width="1.6"/>'
            if i < n:
                p, st = ps[i], stops[i + 1]; a, z, c = st["a"], st["b"], p["color"]; icon = p.get("icon", "")
                css.append(f"@keyframes k{i}{{0%,{pc(a - .06)}{{transform:none}}{pc(a + .06)}{{transform:translateY(7px)}}{pc(a + .2)},{pc(z - .45)}{{transform:translateY(5px)}}{pc(z - .33)},100%{{transform:none}}}}")
                css.append(f"@keyframes g{i}{{0%,{pc(a)}{{opacity:0}}{pc(a + .08)},{pc(z - .45)}{{opacity:1}}{pc(z - .35)},100%{{opacity:0}}}}")
                art = lambda col: f'<g transform="translate({x + 14:.1f} 334) scale(.98)" fill="none" stroke="{col}" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round">{icon}</g>' if icon else text(p["name"][0].upper(), x + 21, 383, 48, "sansb", col)
                led = f'cx="{x + kw - 24:.1f}" cy="350" r="5.5"'
                cap = f'<g style="animation:k{i} {run} linear infinite">{face}{art(INK)}{text(p["name"], x + 20, 434, 23, "sansb", INK, -.015, fit=kw - 38)}<circle {led} fill="{P["off"]}"/><g opacity="0" style="animation:g{i} {run} linear infinite">{art(c)}<circle cx="{x + kw - 24:.1f}" cy="350" r="19" fill="{c}" fill-opacity=".34" filter="url(#blur)"/><circle {led} fill="{c}"/><circle cx="{x + kw - 25.5:.1f}" cy="348.4" r="1.8" fill="#fff" fill-opacity=".85"/></g></g>'
            else:                                          # an empty key, waiting for the next project
                cx = x + kw / 2; cap = f'{face}<path d="M{cx:.1f} 374v28M{cx - 14:.1f} 388h28" stroke="{INK}" stroke-opacity=".3" stroke-width="4" stroke-linecap="round"/>'
            if banks > 1:                                  # flip away when its bank leaves, flip in when it returns
                frames = f"0%{{transform:scaleY({1 if b == 0 else .004});opacity:{0 if b else 1}}}"
                for at, old, new in turns:
                    mid = at - .3 + lag
                    if b == old: frames += f"{pc(mid - .13)}{{transform:scaleY(1);opacity:1;animation-timing-function:ease-in}}{pc(mid)}{{transform:scaleY(.004);opacity:1}}{pc(mid + .02)}{{transform:scaleY(.004);opacity:0}}"
                    if b == new: frames += f"{pc(mid - .02)}{{transform:scaleY(.004);opacity:0}}{pc(mid)}{{transform:scaleY(.004);opacity:1;animation-timing-function:ease-out}}{pc(mid + .15)}{{transform:scaleY(1);opacity:1}}"
                css.append(f"@keyframes f{slot}_{b}{{{frames}100%{{transform:scaleY({1 if b == 0 else .004});opacity:{0 if b else 1}}}}}")
                cap = f'<g opacity="{0 if b else 1}" transform="{"" if b == 0 else "translate(0 392) scale(1 .004) translate(0 -392)"}" style="transform-origin:0 392px;animation:f{slot}_{b} {run} linear infinite">{cap}</g>'
            caps += cap
        keys += f'<rect x="{x - 3:.1f}" y="317" width="{kw + 6:.1f}" height="152" rx="17" fill="url(#well)"/>{caps}'
    pages = ""
    if banks > 1:                                          # small lights that show which set of keys is up
        for b in range(banks):
            cx = W / 2 + (b - (banks - 1) / 2) * 18; pages += f'<circle cx="{cx}" cy="482" r="3.6" fill="{P["off"]}"/>'
            mine = [st for st in stops if st["bank"] == b]; name = f"pg{b}"
            if b == 0: css.append(f"@keyframes {name}{{0%,{pc(mine[-1]['b'] - .3)}{{opacity:1}}{pc(mine[-1]['b'] - .2)},{pc(total - .2)}{{opacity:0}}{pc(total - .1)},100%{{opacity:1}}}}")
            else: css.append(f"@keyframes {name}{{0%,{pc(mine[0]['a'] - .3)}{{opacity:0}}{pc(mine[0]['a'] - .2)},{pc(mine[-1]['b'] - .3)}{{opacity:1}}{pc(mine[-1]['b'] - .2)},100%{{opacity:0}}}}")
            pages += f'<circle cx="{cx}" cy="482" r="3.6" fill="{ORANGE}" opacity="{0 if b else 1}" style="animation:{name} {run} linear infinite"/>'

    # ---------- dial with one light per stop ----------
    dx, dy, r = 728, 146, 80
    knurl = "".join(f'<path d="M0 -{r}V-{r - 9}" transform="rotate({q * 5})"/>' for q in range(72)); lights = ""
    for k, st in enumerate(stops):
        shown(f"l{k}", st["a"], st["b"], k == 0); spot = f'transform="rotate({k * turn:.2f})"'; c = st["color"] if st["kind"] != "library" else ORANGE
        lights += f'<g {spot}><circle cy="-{r + 17}" r="4" fill="{P["off"]}"/><g opacity="{0 if k else 1}" style="animation:l{k} {run} linear infinite"><circle cy="-{r + 17}" r="11" fill="{c}" fill-opacity=".45" filter="url(#blur2)"/><circle cy="-{r + 17}" r="4.4" fill="{c}"/></g></g>'
    dial = f'''<g transform="translate({dx} {dy})">{lights}<circle r="{r + 6}" fill="url(#well)"/>
<ellipse cy="16" rx="{r}" ry="{r}" fill="#0c0e10" fill-opacity=".45" filter="url(#blur)"/>
<g style="animation:dial {run} infinite"><circle r="{r}" fill="#c93a06"/><g stroke="#8f2600" stroke-width="2.6">{knurl}</g></g>
<circle r="{r - 11}" fill="url(#knob)"/><circle r="{r - 12}" fill="none" stroke="#ffd2bd" stroke-opacity=".85" stroke-width="1.6"/><circle r="{r - 24}" fill="url(#dish)"/>
<g style="animation:dial {run} infinite"><rect x="-4.5" y="-{r - 17}" width="9" height="28" rx="4.5" fill="#7a2100" fill-opacity=".55"/><rect x="-3.6" y="-{r - 18}" width="7.2" height="26" rx="3.6" fill="#fff"/></g></g>'''
    screw = lambda x, y, a: f'<g transform="translate({x} {y}) rotate({a})"><circle r="6.5" fill="#6d747a"/><circle r="5.6" fill="url(#screw)"/><path d="M-3.4 0H3.4M0 -3.4V3.4" stroke="#4b5257" stroke-width="1.7" stroke-linecap="round"/></g>'
    grille = "".join(f'<circle cx="{790 + q * 9}" cy="{264 + w * 9}" r="2.1"/>' for w in range(4) for q in range(6))
    label = escape(f'A pocket device. {cfg["name"]}: {cfg["line"]} '.replace("|", " ") + " ".join(f'{p["name"]}: {p["screen"]}'.replace("|", " ") for p in ps), quote=True)
    css += ["@keyframes bar{0%,100%{transform:scaleY(.28)}50%{transform:scaleY(1)}}.bar{transform-box:fill-box;transform-origin:center;animation:bar 1s ease-in-out infinite}",
            "@keyframes hop{0%{transform:none;opacity:0}15%,85%{opacity:1}100%{transform:translateX(74px);opacity:0}}.hop{animation:hop 1.5s linear infinite}",
            "@keyframes dash{to{stroke-dashoffset:-24}}.dash{animation:dash 1s linear infinite}"]
    def ramp(i, colors, x2="0"): return f'<linearGradient id="{i}" x1="0" y1="0" x2="{x2}" y2="1">' + "".join(f'<stop offset="{q / (len(colors) - 1):.2f}" stop-color="{c}"/>' for q, c in enumerate(colors)) + "</linearGradient>"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{label}"><style>{"".join(css)}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style><defs>
{ramp("body", P["body"], ".25")}{ramp("cap", P["cap"])}{ramp("well", P["well"])}{ramp("glass", ("#1a2022", "#0c1011"))}{ramp("screw", ("#f2f4f5", "#a8afb4"), "1")}
<linearGradient id="side" x1="0" y1="0" x2="0" y2="1"><stop offset=".9" stop-color="{P["side"][0]}"/><stop offset="1" stop-color="{P["side"][1]}"/></linearGradient>
<radialGradient id="knob" cx=".36" cy=".26" r=".95"><stop stop-color="#ff8a55"/><stop offset=".45" stop-color="{ORANGE}"/><stop offset="1" stop-color="#d94006"/></radialGradient>
<linearGradient id="dish" x1=".2" y1="0" x2=".7" y2="1"><stop stop-color="#e54a10"/><stop offset="1" stop-color="#ff7a42"/></linearGradient>
<linearGradient id="shine" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#fff" stop-opacity=".13"/><stop offset=".42" stop-color="#fff" stop-opacity=".03"/><stop offset=".421" stop-color="#fff" stop-opacity="0"/></linearGradient>
<linearGradient id="fg" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#000"/><stop offset=".08" stop-color="#fff"/><stop offset=".9" stop-color="#fff"/><stop offset="1" stop-color="#000"/></linearGradient><mask id="fade" maskUnits="userSpaceOnUse" x="330" y="54" width="250" height="200"><rect x="330" y="54" width="250" height="200" fill="url(#fg)"/></mask>
<filter id="blur" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="7"/></filter><filter id="blur2" x="-100%" y="-100%" width="300%" height="300%"><feGaussianBlur stdDeviation="4"/></filter></defs>
<rect x="10" y="16" width="860" height="496" rx="32" fill="url(#side)"/><rect x="10" y="8" width="860" height="490" rx="32" fill="url(#body)"/><rect x="11.2" y="9.2" width="857.6" height="487.6" rx="30.8" fill="none" stroke="{P["edge"]}" stroke-width="2.2" stroke-opacity="{P["edge_a"]}"/>
{screw(29, 27, 20)}{screw(851, 27, 65)}{screw(29, 480, 50)}{screw(851, 480, 8)}
<rect x="40" y="38" width="552" height="258" rx="20" fill="url(#well)"/><rect x="43" y="41" width="546" height="252" rx="17" fill="#050707"/><rect x="50" y="48" width="532" height="238" rx="12" fill="url(#glass)"/>
{screens}<rect x="43" y="41" width="546" height="252" rx="17" fill="url(#shine)"/>
{dial}{text(cfg["name"], 624, 278, 27, "sansb", INK, -.01)}{text(cfg["about"], 625, 297, 14.5, "sans", P["soft"], 0, fit=150)}<g fill="{P["hole"]}">{grille}</g>
{keys}{pages}</svg>'''

# ---------- new projects can add themselves ----------
def plain(t): return re.sub(r"\s+", " ", (t or "").encode("ascii", "ignore").decode()).strip()

def fit_screen(t, width=20, rows=3):
    out = [""]
    for word in plain(t).split():
        trial = (out[-1] + " " + word).strip()
        if len(trial) <= width or not out[-1]: out[-1] = trial[:width]
        else: out.append(word[:width])
    if len(out) > rows:
        out = out[:rows]; last = out[-1]
        while len(last) > width - 3: last = last.rpartition(" ")[0] or last[:width - 3]
        out[-1] = last.rstrip(" ,.") + "..."
    return "|".join(out)

def discover(repos, known):
    """Turn repos tagged 'showcase' into projects, newest first."""
    have = {p["repo"].lower().rstrip("/") for p in known}; new = []
    for r in sorted(repos, key=lambda r: r["created_at"], reverse=True):
        if "showcase" not in (r.get("topics") or []) or r.get("fork") or r["html_url"].lower() in have: continue
        name = plain(r["name"].replace("-", " ").replace("_", " ")); name = name[:1].upper() + name[1:]
        what = plain(r.get("description")) or "New project"
        new.append(dict(name=name, screen=fit_screen(what), about=what.replace("|", "/"), built_with=r.get("language") or "", repo=r["html_url"], live=r.get("homepage") or "", color="", icon="", demo=""))
    return new

def my_repos(owner):
    out, page = [], 1
    while True:
        req = urllib.request.Request(f"https://api.github.com/users/{owner}/repos?per_page=100&page={page}", headers={"Authorization": f'Bearer {os.environ["GITHUB_TOKEN"]}', "Accept": "application/vnd.github+json"})
        batch = json.load(urllib.request.urlopen(req, timeout=30)); out += batch; page += 1
        if len(batch) < 100: return out

def readme(cfg):
    def table(ps):
        rows = ["| Project | What it does | Built with |", "|---|---|---|"]
        for p in ps:
            live = f' ([try it]({p["live"]}))' if p.get("live") else ""
            rows.append(f'| [**{p["name"]}**]({p["repo"]}){live} | {p["about"]} | {p["built_with"]} |')
        return "\n".join(rows)
    ps = cfg["projects"]; out = table(ps[:FEATURED]); rest = ps[FEATURED:]
    if rest: out += f"\n\n<details><summary>{len(rest)} more</summary>\n\n{table(rest)}\n\n</details>"
    path = ROOT / "README.md"; t = path.read_text(encoding="utf-8")
    path.write_text(re.sub(r"(<!-- projects:start -->).*?(<!-- projects:end -->)", lambda m: m[1] + "\n" + out + "\n" + m[2], t, flags=re.S), encoding="utf-8")

def main(repos=()):
    cfg = json.loads((ROOT / "projects.json").read_text(encoding="utf-8"))
    cfg["projects"] += discover(repos, cfg["projects"])
    for i, p in enumerate(cfg["projects"]):
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", p.get("color") or ""): p["color"] = COLORS[i % len(COLORS)]
    for theme in PALETTES: (ROOT / f"device-{theme}.svg").write_text(build(cfg, theme), encoding="utf-8")
    readme(cfg); print(f'Done: {len(cfg["projects"])} projects')

if __name__ == "__main__":
    owner = os.environ.get("GITHUB_REPOSITORY_OWNER")
    main(my_repos(owner) if owner and os.environ.get("GITHUB_TOKEN") else ())
