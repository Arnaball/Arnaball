"""Gráficos para ambas versiones del README. Solo se usa la biblioteca estándar."""

from collections import Counter
import datetime as dt
from html import escape
from pathlib import Path
import xml.etree.ElementTree as ET

from collect import collect

ASSETS = Path(__file__).resolve().parents[1] / "assets"
OWNER = "Arnaball"
COLORS = {
    "Astro": "#ff9d72", "HTML": "#ff758e", "JavaScript": "#ffdc76",
    "CSS": "#bd9bff", "TypeScript": "#5ec7ff", "Python": "#58d6af",
    "Lua": "#829aff", "Java": "#ffaa52", "PHP": "#a5baff",
}
PALETTE = ("#7ce4d0", "#fea9ed", "#b4e47e", "#8eafff", "#ffa19f", "#b5dce2")
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
SANS = "-apple-system, BlinkMacSystemFont, Segoe UI, Arial, sans-serif"


def text(x, y, value, size=22, color="#f4f1ff", weight=500, anchor="start", font=SANS):
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="{font}" '
            f'font-size="{size}" fill="{color}" font-weight="{weight}">{escape(str(value))}</text>')


def box(x, y, w, h, color, radius=0):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" '
            f'fill="{color}"/>')


def render(projects, date, en=False, small=False):
    """Los contadores abarcan todo el conjunto. Cada barra representa un repositorio."""
    tr = lambda es, eng: eng if en else es
    percentages = Counter()
    for repo in projects:
        percentages.update(repo["languages"])
    if not projects or not percentages:
        raise ValueError("No hay suficientes datos para generar la gráfica")
    rows = sorted((p for p in projects if p["languages"]),
                  key=lambda p: (-p["commits"], p["name"].casefold()))[:6]
    order = [lang for lang in COLORS if lang in percentages]
    order.extend(sorted(set(percentages) - set(order), key=lambda k: (-percentages[k], k)))
    shown = order if len(order) <= 6 else order[:5]
    other = tr("Otros", "Other")
    keys = shown + ([other] if len(order) > len(shown) else [])
    colors = {key: COLORS.get(key, PALETTE[i]) for i, key in enumerate(keys)}
    w, pad = (660, 34) if small else (1200, 46)
    legend_rows = [[]]
    occupied = 0
    for key in keys:
        width = 60 + min(len(key), 15) * (16 if small else 13)
        if occupied + width > w - pad * 2:
            legend_rows.append([])
            occupied = 0
        legend_rows[-1].append((key, width))
        occupied += width
    y0 = (314 if small else 244) + (len(legend_rows)-1)*(46 if small else 38)
    dy = 91 if small else 47
    h = y0 + dy*len(rows) + (6 if small else 0)
    metrics = [
        (len(projects), tr("Proyectos", "Projects")),
        (sum(p["commits"] for p in projects), "Commits"),
        (sum(p["forks"] for p in projects), "Forks"),
        (len(percentages), tr("Lenguajes", "Languages")),
    ]
    title = " · ".join(f"{n} {label}" for n, label in metrics)
    details = []
    b = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        'role="img" aria-labelledby="tit desc">',
        f'<title id="tit">{escape(title)}</title>', '',
        '<defs><linearGradient id="sky" x2="1" y2=".6"><stop stop-color="#1b1738"/>'
        '<stop offset="1" stop-color="#0e1227"/></linearGradient></defs>',
        f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="21" fill="url(#sky)" stroke="#413961" stroke-width="2"/>',
    ]
    for i, (n, label) in enumerate(metrics):
        cx = round(10+(i+.5)*(w-20)/4)
        if i:
            b.append(box(round(10+i*(w-20)/4), 40, 2, 70, "#383455"))
        b += [text(cx, 78, n, 48, "#fff3db", 700, "middle", MONO),
              text(cx, 114, label, 23 if small else 22, "#d0c8e7", 500, "middle")]
    b.append(box(pad, 147, w-pad*2, 2, "#37334f"))
    label = tr("Código por proyecto", "Code by project")
    if len(rows) < sum(bool(p["languages"]) for p in projects):
        label = tr("6 con más commits", "Top 6 by commits")
    date_label = date.isoformat() if en else date.strftime("%d/%m/%Y")
    if small:
        b.extend([text(pad, 199, label, 29, "#fff4df", 650),
                  text(w-pad, 197, date_label, 22, "#aaaacb", 500, "end", MONO)])
    for i, group in enumerate(legend_rows):
        x = pad
        y = (252 + 46*i) if small else (199 + 38*i)
        for key, width in group:
            name = key if len(key) <= 15 else key[:14]+"…"
            b += [box(x, y-15, 16, 16, colors[key], 4),
                  text(x+26, y, name, 25 if small else 21, "#e1def3", 550)]
            x += width
    if not small:
        b.append(text(w-pad, 199, date_label, 19, "#b0afcd", 500, "end", MONO))
        if sum(width for _, width in legend_rows[0]) > w-2*pad-162:
            b.pop()
            b.append(text(w-22, h-13, date_label, 17, "#b0afcd", 500, "end", MONO))
    for i, p in enumerate(rows):
        y = y0 + i*dy
        languages = sorted(p["languages"].items(), key=lambda t: (-t[1], t[0]))
        name = p["name"]
        desc = ", ".join(f"{key} {n:.1f}%" for key, n in languages)
        details.append(name + " · " + desc)
        max_name = 21 if small else 24
        if len(name) > max_name:
            name = name[:max_name - 1] + "…"
        main, share = languages[0]
        percentage = f"{share:.1f}%" if share >= .1 else "<0.1%"
        if not en:
            percentage = percentage.replace(".", ",")
        tag = main if len(main) <= 10 else main[:9]+"…"
        value = tag+"  "+percentage
        b.extend([text(pad, y, name, 24 if small else 22, "#f5f2ff", 500, font=MONO),
                  text(w-pad, y, value, 23 if small else 21, colors.get(main, colors.get(other, "#ddd8fb")), 580, "end")])
        x, yy, width = (pad, y+20, w-2*pad) if small else (408, y-15, 522)
        height = 19 if small else 16
        b.append(f'<clipPath id="bar{i}">'+box(x, yy, width, height, "#fff", height//2)+'</clipPath>')
        b.append(f'<g clip-path="url(#bar{i})"><title>{escape(desc)}</title>')
        used = 0
        for key, n in languages:
            sw = width*n/100
            b.append(box(round(x+used, 2), yy, round(sw+.32, 2), height, colors.get(key, colors.get(other, "#a9adbe"))))
            used += sw
        b.append('</g>')
    b[2] = '<desc id="desc">'+escape(" / ".join(details))+'</desc>'
    b.append('</svg>')
    svg = "\n".join(b)+"\n"
    ET.fromstring(svg)
    return svg


def save(projects, date):
    images = {}
    for en in (False, True):
        for small in (False, True):
            file = "actividad" + ("-en" if en else "") + ("-m" if small else "") + ".svg"
            images[file] = render(projects, date, en, small)
    for file, svg in images.items():
        dest = ASSETS/file
        temp = dest.with_suffix(".tmp")
        temp.write_text(svg, encoding="utf-8")
        temp.replace(dest)


if __name__ == "__main__":
    save(collect(OWNER), dt.datetime.now(dt.timezone.utc).date())
