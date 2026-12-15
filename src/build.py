#!/usr/bin/env python3
"""Génère assets/*.svg (sombre + clair) et README.md depuis profile.toml.

    pip install fonttools brotli
    python src/build.py

Chaque SVG est autonome (police, icônes et animations incluses) : GitHub bloque
les ressources externes et les scripts dans les images d'un README.
"""
import base64
import datetime as dt
import io
import json
import math
import os
import re
import tomllib
import urllib.request
from html import escape
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
SRC, OUT = ROOT / "src", ROOT / "assets"
P = tomllib.loads((ROOT / "profile.toml").read_text(encoding="utf-8"))
W, CW = 880, 0.6

THEMES = {
    "dark": dict(bg="#120E14", panel="#19131B", line="#2E2430", fg="#F3E9EC", dim="#A08D99", off="#231A25",
                 hot="#FF6F8B", soft="#FFB3C0", sea="#5CC8BD", sea2="#23665F", sun="#FFC36B", ok="#8EDCA6",
                 g0="#FFB3C0", g1="#FF6F8B", g2="#1F7F78", glow=".75"),
    "light": dict(bg="#FFF9F6", panel="#FFF1EC", line="#F0D9D2", fg="#2B1B22", dim="#7C636D", off="#F8E6E0",
                  hot="#D6365A", soft="#B4476A", sea="#1B857C", sea2="#8CCFC7", sun="#E08A1E", ok="#26824A",
                  g0="#FFB3C0", g1="#E8506F", g2="#3AA79D", glow=".35"),
}

GLYPHS = {  # 5 x 7
    "J": ["..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "I": ["###", ".#.", ".#.", ".#.", ".#.", ".#.", "###"],
    "N": ["#...#", "##..#", "#.#.#", "#.#.#", "#..##", "#...#", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
}


def font_css(chars):
    css = ""
    for weight in (400, 700):
        font = TTFont(SRC / f"fonts/jetbrains-mono-{weight}.woff2", recalcTimestamp=False)
        sub = subset.Subsetter(subset.Options(layout_features=[]))
        sub.populate(text="".join(sorted(chars)))
        sub.subset(font)
        buf = io.BytesIO()
        font.flavor = "woff2"
        font.save(buf)
        data = base64.b64encode(buf.getvalue()).decode()
        css += (f"@font-face{{font-family:J;font-weight:{weight};"
                f"src:url(data:font/woff2;base64,{data}) format('woff2')}}")
    return css


def t(x, y, s, fill, size=14, bold=False, extra=""):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}"'
            f'{" font-weight=\"700\"" if bold else ""} {extra}>{escape(s)}</text>')


def svg(name, theme, h, label, body, css="", w=W):
    chars = set(re.sub(r"<[^>]+>", "", body)) | set("&<>")
    doc = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
           f'aria-label="{escape(label)}"><title>{escape(label)}</title><style>{font_css(chars)}'
           "text{font-family:J,'JetBrains Mono',ui-monospace,monospace;white-space:pre}"
           "@keyframes in{from{opacity:0}to{opacity:1}}@keyframes blink{50%{opacity:0}}"
           "@keyframes sweep{from{clip-path:inset(0 100% 0 0)}to{clip-path:inset(0 0 0 0)}}"
           f"{css}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>{body}</svg>")
    (OUT / f"{name}-{theme}.svg").write_text(doc, encoding="utf-8")


def prompt(c, x, y, path, cmd, delay=.4):
    n = len(cmd)
    return (t(x, y, "~/" + path, c["sea"], bold=True) + t(x + (len(path) + 3) * 14 * CW, y, "on main", c["dim"])
            + t(x, y + 21, ">", c["hot"], bold=True)
            + t(x + 17, y + 21, cmd, c["fg"],
                extra=f'style="animation:sweep {n * .06:.2f}s steps({n}) {delay}s both"'))


def scene(c, x0, y0):
    """Torii devant un soleil couchant, en pixels, avec une houle animée."""
    cols, rows, step, size = 30, 30, 9, 7.4
    cells, css = [], "@keyframes sea{0%,100%{opacity:.35}50%{opacity:1}}"
    for r in range(rows):
        for q in range(cols):
            fill, style = c["off"], ""
            if math.hypot(q - 14.5, r - 17) < 5.6:
                fill = c["sun"] if r < 15 else c["soft"] if r < 17 else c["hot"]
                if r == 18:
                    fill = c["off"]
            edge = 1 if q in (2, 3, 26, 27) else 0
            gate = (r == 6 - edge and 2 <= q <= 27) or (r == 7 - edge and 3 <= q <= 26) \
                or (r == 11 and 5 <= q <= 24) or (8 <= r <= 10 and q in (14, 15)) \
                or (7 <= r <= 23 and q in (7, 8, 21, 22))
            if gate:
                fill = c["fg"]
            crest = 20.5 + 1.3 * math.sin(q * .55) + .6 * math.sin(q * 1.3 + 1)
            if r > crest and not (gate and r < 23):
                wave = math.sin(q * .62 + r * 1.15)
                fill = c["sea"] if wave > .1 or r - crest < 1 else c["sea2"]
                style = f' style="animation:sea 4.5s ease-in-out {-(q * .16 + r * .31) % 4.5 - 4.5:.2f}s infinite"'
            cells.append(f'<rect x="{x0 + q * step:.1f}" y="{y0 + r * step:.1f}" width="{size}" height="{size}" '
                         f'rx="1.4" fill="{fill}"{style}/>')
    return "".join(cells), css


def portrait(c, x0, y0):
    """Le portrait de src/portrait.json, qui se construit carré par carré, avec un contour rose et turquoise."""
    data = json.loads((SRC / "portrait.json").read_text())
    n = len(data["rows"])
    step = 270 / n
    size, waves = step * .8, {}
    for r, row in enumerate(data["rows"]):
        for q, k in enumerate(row):
            if k < 0:
                left = any(q + d < n and row[q + d] >= 0 for d in (1,)) or (r + 1 < n and data["rows"][r + 1][q] >= 0 and q < n / 2)
                right = (q and row[q - 1] >= 0) or (r + 1 < n and data["rows"][r + 1][q] >= 0)
                fill = c["hot"] if left else c["sea"] if right else c["off"]
                wave = -1 if fill == c["off"] else 24
            else:
                fill, wave = data["palette"][k], 1 + (n - r) // 3 + (q * 7 + r * 11) % 5
            waves.setdefault((wave, fill), []).append(f"M{x0 + q * step:.1f} {y0 + r * step:.1f}h{size:.1f}v{size:.1f}h-{size:.1f}z")
    out = ""
    for wave in sorted({w for w, _ in waves}):
        style = "" if wave < 0 else f' style="animation:in .3s {.9 + wave * .08:.2f}s both"'
        paths = "".join(f'<path d="{"".join(d)}" fill="{f}" stroke="{f}"/>' for (w, f), d in waves.items() if w == wave)
        out += f'<g stroke-width=".5" stroke-linejoin="round"{style}>{paths}</g>'
    css = "@keyframes scan{0%,55%{transform:translateY(0);opacity:0}58%{opacity:.16}97%{opacity:.16}100%{transform:translateY(256px);opacity:0}}"
    out += (f'<rect x="{x0}" y="{y0}" width="269" height="14" opacity="0" fill="{c["soft"]}" '
            'style="animation:scan 9s linear 4s infinite both"/>')
    return out, css


def led(c, word, x0, y0, width):
    """Le pseudo, allumé case par case comme un graphe de contributions."""
    cols = []
    for ch in word:
        g = GLYPHS[ch]
        cols += [[row[i] == "#" for row in g] for i in range(len(g[0]))] + [[False] * 7]
    cols = [[False] * 7] + cols
    step = width / len(cols)
    size, out = step * .82, []
    for q, col in enumerate(cols):
        for r in range(-1, 8):
            on = 0 <= r < 7 and col[r]
            pos = f'x="{x0 + q * step:.2f}" y="{y0 + (r + 1) * step:.2f}" width="{size:.2f}" height="{size:.2f}" rx="1.6"'
            out.append(f'<rect {pos} fill="{c["off"]}"/>')
            if on:
                d = .9 + q * .03 + ((q * 7 + r * 13) % 10) * .03
                out.append(f'<rect {pos} fill="{c["hot"]}" style="animation:in .25s {d:.2f}s both"/>')
    return "".join(out), y0 + 9 * step


PETAL = "M0 0C5-7 13-7 15-1 12 1 13 4 10 6 5 7 1 5 0 0Z"


def header(theme, c, live):
    h = 440
    art, css = (portrait if P["art"] == "portrait" else scene)(c, 72, 106)
    name, bottom = led(c, P["display"], 372, 106, 436)
    petals = ""
    for i, (x, y, s, dx, dy, d) in enumerate([(70, 22, 1, 620, 300, 13), (250, 14, .7, 480, 360, 17),
                                              (30, 120, .8, 700, 240, 19), (470, 10, .6, 340, 390, 15)]):
        css += (f"@keyframes p{i}{{0%{{transform:translate({x}px,{y}px) rotate(0) scale({s});opacity:0}}"
                f"10%,80%{{opacity:.9}}100%{{transform:translate({x + dx}px,{y + dy}px) rotate(400deg) scale({s});"
                "opacity:0}}")
        petals += f'<path d="{PETAL}" opacity="0" fill="{c["soft"]}" style="animation:p{i} {d}s linear {-i * 4.3}s infinite"/>'
    lines = ""
    for i, (k, v) in enumerate(P["fetch"]):
        v = v.format(**live)
        y = bottom + 34 + i * 23
        lines += (f'<g style="animation:in .2s {2 + i * .12:.2f}s both">{t(372, y, k, c["hot"], bold=True)}'
                  f'{t(372 + 11 * 14 * CW, y, v, c["fg"])}</g>')
    css += "@keyframes breathe{50%{opacity:.45}}"
    body = (f'<defs><linearGradient id="f" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{c["g0"]}"/>'
            f'<stop offset=".5" stop-color="{c["g1"]}"/><stop offset="1" stop-color="{c["g2"]}"/></linearGradient>'
            '<filter id="b" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="9"/></filter>'
            f'</defs><g opacity="{c["glow"]}"><rect x="28" y="28" width="824" height="384" rx="12" fill="url(#f)" '
            'filter="url(#b)" style="animation:breathe 7s ease-in-out infinite"/></g>'
            f'<rect x="28" y="28" width="824" height="384" rx="12" fill="url(#f)"/>'
            f'<rect x="31" y="31" width="818" height="378" rx="9.5" fill="{c["bg"]}"/>'
            + prompt(c, 72, 64, P["login"], "fastfetch") + art + petals + name + lines)
    svg("header", theme, h, f'{P["name"]}, {P["role"]}', body, css)


def panel(c, h, title, cmd):
    return (f'<rect x="28.5" y=".5" width="823" height="{h - 1}" rx="12" fill="{c["bg"]}" stroke="{c["line"]}"/>'
            f'<rect x="56" y="25" width="9" height="9" rx="1.6" fill="{c["hot"]}"/>'
            + t(76, 34, title, c["fg"], bold=True) + t(76 + (len(title) + 2) * 8.4, 34, cmd, c["dim"], 12))


def stack(theme, c):
    items, per, gap = P["stack"], 8, 10
    cw = (768 - gap * (per - 1)) / per
    rows = math.ceil(len(items) / per)
    h = 54 + rows * 90 + 10
    body = panel(c, h, "stack", "ls ~/stack")
    for i, it in enumerate(items):
        x, y = 56 + (i % per) * (cw + gap), 54 + (i // per) * 90
        raw = (SRC / f'icons/{it["icon"]}.svg').read_text(encoding="utf-8")
        d = re.search(r'<path d="([^"]+)"', raw)[1]
        color = c["fg"] if it["color"] == "fg" else it["color"]
        body += (f'<g style="animation:in .25s {.2 + i * .06:.2f}s both"><rect x="{x:.1f}" y="{y}" width="{cw:.1f}" '
                 f'height="80" rx="8" fill="{c["panel"]}" stroke="{c["line"]}"/>'
                 f'<path transform="translate({x + cw / 2 - 14:.1f} {y + 14}) scale(1.167)" fill="{color}" d="{d}"/>'
                 + t(x + cw / 2, y + 65, it["name"], c["fg"], 11, True, 'text-anchor="middle"') + "</g>")
    svg("stack", theme, h, "Stack: " + ", ".join(i["name"] for i in items), body)


def button(theme, c, link):
    """Un bouton par lien, dans le style du terminal."""
    n = len(link["label"])
    w, h = round(n * 14 * CW + 74), 44
    body = (f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="10" fill="{c["bg"]}" stroke="{c["hot"]}" '
            'stroke-width="1.5"/>' + t(20, 27, ">", c["hot"], bold=True) + t(38, 27, link["label"], c["fg"], bold=True)
            + f'<rect x="{38 + n * 14 * CW + 5:.1f}" y="14.5" width="8" height="16" fill="{c["sea"]}" '
            'style="animation:blink 1.2s steps(1) infinite"/>')
    svg(f'link-{link["id"]}', theme, h, link["label"], body, w=w)


def live_numbers():
    """Contributions des 12 derniers mois ; garde la dernière valeur connue si l'API ne répond pas."""
    cache = SRC / "stats.json"
    data = json.loads(cache.read_text())
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        q = {"query": '{user(login:"%s"){contributionsCollection{contributionCalendar{totalContributions}}}}' % P["login"]}
        req = urllib.request.Request("https://api.github.com/graphql", json.dumps(q).encode(),
                                     {"Authorization": f"bearer {token}"})
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                res = json.load(r)
            data["contributions"] = res["data"]["user"]["contributionsCollection"]["contributionCalendar"]["totalContributions"]
            cache.write_text(json.dumps(data))
        except (OSError, KeyError, TypeError) as e:
            print("API GitHub indisponible, valeur en cache :", e)
    return {"contributions": f'{data["contributions"]:,}', "years": dt.date.today().year - P["since"]}


def picture(name, alt, size='width="100%"'):
    return (f'<picture>\n  <source media="(prefers-color-scheme: dark)" srcset="assets/{name}-dark.svg">\n'
            f'  <img src="assets/{name}-light.svg" {size} alt="{escape(alt)}">\n</picture>')


def one_line(html):
    """Sans retour à la ligne : sinon GitHub casse <picture> dans un lien et ignore le thème sombre."""
    return re.sub(r"\n *", "", html)


def main():
    OUT.mkdir(exist_ok=True)
    live = live_numbers()
    for theme, c in THEMES.items():
        header(theme, c, live)
        stack(theme, c)
        for link in P["links"]:
            button(theme, c, link)
    links = "&nbsp;&nbsp;".join(
        f'<a href="{l["url"]}">{one_line(picture("link-" + l["id"], l["label"], 'height="44"'))}</a>' for l in P["links"])
    facts = "; ".join(f"{k}: {v.format(**live)}" for k, v in P["fetch"])
    parts = [
        "<!-- Généré par src/build.py depuis profile.toml : modifier ces fichiers, pas celui-ci. -->",
        f'<p align="center"><a href="{P["links"][0]["url"]}">{one_line(picture("header", P["name"] + ". " + facts))}</a></p>',
        f'<p align="center">{one_line(picture("stack", "Stack: " + ", ".join(i["name"] for i in P["stack"])))}</p>',
        f'<p align="center">{links}</p>',
    ]
    (ROOT / "README.md").write_text("\n\n".join(parts) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
