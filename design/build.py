"""Build an animated, dark-themed GitHub profile README from profile.json.

Usage: python3 build.py profile.json <profile-repo-folder>

Writes into the folder: README.md, assets/*.svg, scripts/city.py, scripts/fish.py and
.github/workflows/profile.yml. Nothing else in the folder is touched, and nothing is pushed.
The 3D city and the fish tank (profile/*.svg) are drawn by preview.py locally and by the
workflow every day on GitHub.
"""
import base64
import html
import json
import math
import pathlib
import shutil
import sys
import textwrap
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
FONTS_DIR = HERE / "fonts"


def esc(s):
    return html.escape(str(s), quote=True)


def font(name):
    return base64.b64encode((FONTS_DIR / name).read_bytes()).decode()


FONTS = f"""<style>
@font-face{{font-family:SG;font-weight:700;src:url(data:font/woff2;base64,{font("space-grotesk-latin-700-normal.woff2")}) format('woff2')}}
@font-face{{font-family:SG;font-weight:500;src:url(data:font/woff2;base64,{font("space-grotesk-latin-500-normal.woff2")}) format('woff2')}}
@font-face{{font-family:IN;font-weight:500;src:url(data:font/woff2;base64,{font("inter-latin-500-normal.woff2")}) format('woff2')}}
.sg{{font-family:SG,'Segoe UI',sans-serif;font-weight:700}}
.sg5{{font-family:SG,'Segoe UI',sans-serif;font-weight:500}}
.in{{font-family:IN,'Segoe UI',sans-serif;font-weight:500}}
</style>"""
MONO = 'font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-weight="600"'
BG = ('<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ffffff"/>'
      '<stop offset=".55" stop-color="#fbfcfe"/><stop offset="1" stop-color="#f4f6fa"/></linearGradient>')
CYAN, VIOLET, ORANGE = "#0891b2", "#7c3aed", "#d97706"


def fit(text, size, max_w, em=.56):
    """Font size so text fits max_w (approximate glyph width = em * size)."""
    return round(min(size, max_w / max(1, len(text) * em)), 1)


def blob(cx, cy, r, color, dx, dy, dur):
    return (f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{color}" opacity=".14" filter="url(#blur)">'
            f'<animateTransform attributeName="transform" type="translate" values="0 0;{dx} {dy};0 0" dur="{dur}s" '
            f'repeatCount="indefinite" calcMode="spline" keySplines=".45 0 .55 1;.45 0 .55 1"/></circle>')


BLUR = '<filter id="blur" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="60"/></filter>'


def panel(W, H, title, body, label, A):
    head = f'<text x="34" y="44" {MONO} font-size="15" fill="{A}">{esc(title)}</text>' if title else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{esc(label)}">'
            f'{FONTS}<defs>{BG}{BLUR}<clipPath id="pc"><rect width="{W}" height="{H}" rx="18"/></clipPath>'
            f'<pattern id="pd" width="22" height="22" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1" fill="#0f172a" fill-opacity=".05"/></pattern></defs>'
            f'<g clip-path="url(#pc)"><rect width="{W}" height="{H}" fill="url(#bg)"/><rect width="{W}" height="{H}" fill="url(#pd)"/>{head}{body}</g>'
            f'<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="18" fill="none" stroke="#e2e8f0" stroke-width="1.5"/></svg>')


def hero(p, A):
    W, H = 1200, 400
    name = p["name"]
    ns = fit(name, 92, 800, .58)
    roles = " / ".join(p["roles"])
    rs = fit(roles, 29, 860, .5)
    role_svg = f' <tspan fill="{A}">/</tspan> '.join(esc(r) for r in p["roles"])
    rings = ""
    for i, (r, dur, c) in enumerate([(70, 14, A), (112, 22, CYAN), (154, 30, VIOLET), (196, 40, ORANGE)]):
        dash = ' stroke-dasharray="3 9"' if i % 2 else ""
        rings += (f'<g><circle r="{r}" fill="none" stroke="#0f172a" stroke-opacity=".12" stroke-width="1.4"{dash}/>'
                  f'<circle cx="{r}" cy="0" r="{7 - i}" fill="{c}"><animate attributeName="opacity" values="1;.45;1" dur="2.4s" repeatCount="indefinite" begin="{i * .4}s"/></circle>'
                  f'<animateTransform attributeName="transform" type="rotate" from="{i * 70} 0 0" to="{i * 70 + (360 if i % 2 == 0 else -360)} 0 0" dur="{dur}s" repeatCount="indefinite"/></g>')
    chips, x = "", 64
    for k, chip in enumerate(p.get("chips", [])[:2]):
        w = round(len(chip) * 10.6 + (44 if k == 0 else 66))
        if k == 0:
            chips += (f'<rect x="{x}" y="300" width="{w}" height="44" rx="22" fill="{A}"/>'
                      f'<text x="{x + w / 2}" y="328" text-anchor="middle" fill="#ffffff" font-weight="700">{esc(chip)}</text>')
        else:
            chips += (f'<rect x="{x}" y="300" width="{w}" height="44" rx="22" fill="none" stroke="#64748b" stroke-opacity=".5"/>'
                      f'<circle cx="{x + 24}" cy="322" r="6" fill="#3ddc84"><animate attributeName="r" values="6;9;6" dur="1.6s" repeatCount="indefinite"/></circle>'
                      f'<text x="{x + 40}" y="328" fill="#0f172a">{esc(chip)}</text>')
        x += w + 14
    cmd = "whoami"
    cw = len(cmd) * 15.4
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{esc(name)}. {esc(roles)}.">
{FONTS}<defs>{BG}{BLUR}<clipPath id="card"><rect width="{W}" height="{H}" rx="22"/></clipPath>
<pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1.1" fill="#0f172a" fill-opacity=".06"/></pattern>
<linearGradient id="name" x1="0" x2="1" y1="0" y2="0"><stop offset="0" stop-color="#0f172a"/><stop offset=".45" stop-color="#0f172a"/>
<stop offset=".55" stop-color="{A}"><animate attributeName="offset" values="-.2;1.2" dur="4.5s" repeatCount="indefinite"/></stop>
<stop offset=".65" stop-color="#0f172a"><animate attributeName="offset" values="-.1;1.3" dur="4.5s" repeatCount="indefinite"/></stop><stop offset="1" stop-color="#0f172a"/></linearGradient>
<clipPath id="typed"><rect x="122" y="70" height="40" width="0"><animate attributeName="width" values="0;0;{cw};{cw};0" keyTimes="0;.08;.3;.9;1" dur="7s" repeatCount="indefinite"/></rect></clipPath></defs>
<g clip-path="url(#card)"><rect width="{W}" height="{H}" fill="url(#bg)"/>
{blob(180, 60, 170, VIOLET, 60, 40, 11)}{blob(980, 330, 190, "#1aa6c4", -70, -30, 13)}{blob(620, 420, 150, A, 50, -50, 9)}
<rect width="{W}" height="{H}" fill="url(#dots)"/>
<g {MONO} font-size="25"><text x="64" y="98" fill="{A}">~ $</text><text x="124" y="98" fill="#0f172a" clip-path="url(#typed)">{cmd}</text>
<rect x="124" y="76" width="13" height="28" fill="{A}"><animate attributeName="x" values="124;124;{126 + cw};{126 + cw};124" keyTimes="0;.08;.3;.9;1" dur="7s" repeatCount="indefinite"/>
<animate attributeName="opacity" values="1;0;1" dur="1s" repeatCount="indefinite"/></rect></g>
<text x="60" y="208" class="sg" font-size="{ns}" letter-spacing="-2" fill="url(#name)">{esc(name)}</text>
<text x="64" y="262" class="sg5" font-size="{rs}" fill="#475569">{role_svg}</text>
<g class="in" font-size="19">{chips}</g>
<g transform="translate(985 205)">{rings}<circle r="26" fill="{A}"/><text y="8" text-anchor="middle" {MONO} font-size="20" fill="#ffffff">&lt;/&gt;</text></g></g>
<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="22" fill="none" stroke="#e2e8f0" stroke-width="1.5"/></svg>"""


def about(p, A):
    W = 1200
    lines = textwrap.wrap(p["about"], 84)[:5]
    H = 172 + len(lines) * 30 + (60 if p.get("now") else 20)
    heads = p.get("headlines") or [p["roles"][0]]
    step, T = 3.2, 3.2 * len(heads)
    rot = ""
    for i, line in enumerate(heads):
        a, b = i * step / T, (i + 1) * step / T
        kt = f"0;{a:.4f};{a + .03:.4f};{max(b - .03, a + .04):.4f};{b:.4f};1"
        rot += (f'<text x="34" y="100" class="sg" font-size="{fit(line, 34, 1120, .55)}" fill="#0f172a" opacity="{1 if len(heads) == 1 else 0}">{esc(line)}'
                + ("" if len(heads) == 1 else
                   f'<animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="{kt}" dur="{T}s" repeatCount="indefinite"/>'
                   f'<animateTransform attributeName="transform" type="translate" values="0 18;0 18;0 0;0 0;0 -14;0 -14" keyTimes="{kt}" dur="{T}s" repeatCount="indefinite"/>')
                + "</text>")
    bar = f'<rect x="34" y="122" width="64" height="4" rx="2" fill="{A}"><animate attributeName="width" values="64;180;64" dur="{step}s" repeatCount="indefinite"/></rect>'
    text = "".join(f'<text x="34" y="{172 + i * 30}" class="in" font-size="20" fill="#475569">{esc(t)}</text>' for i, t in enumerate(lines))
    now = ""
    if p.get("now"):
        now = (f'<rect x="34" y="{H - 52}" width="12" height="12" rx="6" fill="#3ddc84"><animate attributeName="opacity" values="1;.35;1" dur="1.6s" repeatCount="indefinite"/></rect>'
               f'<text x="56" y="{H - 41}" class="in" font-size="19" fill="#0f172a"><tspan font-weight="700">Right now:</tspan> {esc(p["now"])}</text>')
    body = blob(1060, 40, 160, VIOLET, -40, 30, 12) + blob(1150, H, 140, "#1aa6c4", -30, -20, 10) + rot + bar + text + now
    label = " ".join(heads) + " " + p["about"] + (f" Right now: {p['now']}" if p.get("now") else "")
    return panel(W, H, "~/about", body, label, A), label


def icon(kind, c):
    if kind == "instagram":
        return f'<rect x="-13" y="-13" width="26" height="26" rx="8" fill="none" stroke="{c}" stroke-width="2.6"/><circle r="6" fill="none" stroke="{c}" stroke-width="2.6"/><circle cx="7.5" cy="-7.5" r="1.8" fill="{c}"/>'
    if kind == "youtube":
        return f'<rect x="-15" y="-11" width="30" height="22" rx="7" fill="{c}"/><polygon points="-4,-6 7,0 -4,6" fill="#ffffff"/>'
    if kind == "linkedin":
        return f'<rect x="-13" y="-13" width="26" height="26" rx="5" fill="{c}"/><text y="7" text-anchor="middle" class="sg" font-size="17" fill="#ffffff">in</text>'
    if kind == "x":
        return f'<path d="M-10 -11 L10 11 M10 -11 L-10 11" stroke="{c}" stroke-width="3" stroke-linecap="round"/>'
    if kind == "website":
        return f'<circle r="13" fill="none" stroke="{c}" stroke-width="2.4"/><ellipse rx="6" ry="13" fill="none" stroke="{c}" stroke-width="2"/><path d="M-13 0 H13" stroke="{c}" stroke-width="2"/>'
    if kind == "guides":
        return f'<path d="M-13 -11 h10 q3 0 3 3 v20 q0 -3 -3 -3 h-10 Z M13 -11 h-10 q-3 0 -3 3 v20 q0 -3 3 -3 h10 Z" fill="none" stroke="{c}" stroke-width="2.4" stroke-linejoin="round"/>'
    return f'<text y="8" text-anchor="middle" {MONO} font-size="20" fill="{c}">&lt;/&gt;</text>'


LINK_COLORS = {"instagram": "#db2777", "youtube": "#dc2626", "linkedin": "#0a66c2", "x": "#0f172a", "website": CYAN, "github": "#0f172a"}


def link_button(link, A):
    W, H = 390, 84
    c = LINK_COLORS.get(link["kind"], A)
    handle = link["handle"]
    body = (f'<circle cx="52" cy="{H / 2}" r="26" fill="{c}" fill-opacity=".14"><animate attributeName="r" values="24;28;24" dur="2.4s" repeatCount="indefinite"/></circle>'
            f'<g transform="translate(52 {H / 2})">{icon(link["kind"], c)}</g>'
            f'<text x="94" y="36" class="in" font-size="15" fill="#64748b">{esc(link["label"])}</text>'
            f'<text x="94" y="62" class="sg" font-size="{fit(handle, 22, 240, .56)}" fill="#0f172a">{esc(handle)}</text>'
            f'<text x="{W - 26}" y="{H / 2 + 7}" {MONO} font-size="20" fill="{c}" text-anchor="end">-&gt;</text>')
    return panel(W, H, "", body, f'{link["label"]} {handle}', A)


def header(title, sub, A):
    W, H = 1200, 64
    body = (f'<text x="34" y="40" {MONO} font-size="17" fill="{A}">{esc(title)}</text>'
            f'<text x="{W - 34}" y="40" class="in" font-size="15" fill="#64748b" text-anchor="end">{esc(sub)}</text>'
            f'<rect y="{H - 3}" width="260" height="3" fill="{A}" opacity=".7"><animate attributeName="x" values="-260;{W}" dur="5s" repeatCount="indefinite"/></rect>')
    return panel(W, H, "", body, f"{title}: {sub}", A)


def card(pr, acc):
    W, H = 580, 190
    name = pr["repo"]
    lines = textwrap.wrap(pr.get("description", ""), 46)
    if len(lines) > 2:
        lines = [lines[0], textwrap.shorten(" ".join(lines[1:]), 46, placeholder="...")]
    lang, lc = pr.get("language", ""), pr.get("language_color", "#8a8a99")
    desc = "".join(f'<text x="30" y="{98 + i * 26}" class="in" font-size="17.5" fill="#475569">{esc(t)}</text>' for i, t in enumerate(lines))
    lang_svg = f'<circle cx="38" cy="160" r="7" fill="{lc}"/><text x="54" y="166" class="in" font-size="16" fill="#475569">{esc(lang)}</text>' if lang else ""
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{esc(name)}: {esc(pr.get("description", ""))}">'
           f'{FONTS}<defs>{BG}<clipPath id="c"><rect width="{W}" height="{H}" rx="18"/></clipPath>'
           f'<linearGradient id="g" x1="0" x2="1"><stop offset="0" stop-color="{acc}" stop-opacity="0"/><stop offset=".5" stop-color="{acc}" stop-opacity=".9"/><stop offset="1" stop-color="{acc}" stop-opacity="0"/></linearGradient></defs>'
           f'<g clip-path="url(#c)"><rect width="{W}" height="{H}" fill="url(#bg)"/><circle cx="{W - 40}" cy="-10" r="120" fill="{acc}" opacity=".13"/>'
           f'<rect y="0" width="220" height="3" fill="url(#g)"><animate attributeName="x" values="-220;{W}" dur="3.2s" repeatCount="indefinite"/></rect>'
           f'<text x="30" y="58" class="sg" font-size="{fit(name, 30, 520, .56)}" letter-spacing="-.5" fill="#0f172a">{esc(name)}</text>{desc}{lang_svg}'
           f'<text x="{W - 30}" y="166" text-anchor="end" {MONO} font-size="16" fill="{acc}">{"portfolio" if pr.get("url", "").endswith("/projects") else "case study"} -&gt;</text></g>'
           f'<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="18" fill="none" stroke="#e2e8f0" stroke-width="1.5"/></svg>')
    return svg


TOOLS = [("power-bi", "Power BI"), ("microsoft-fabric", "Microsoft Fabric"), ("snowflake", "Snowflake"),
         ("databricks", "Databricks"), ("azure-data-factory", "Data Factory"), ("azure", "Azure"),
         ("aws", "AWS"), ("dbt", "dbt"), ("python", "Python"),
         ("apachespark", "PySpark"), ("git", "Git"), ("jira", "Jira")]


def tools(ids, A):
    W, H = 1200, 450
    body = f'<text x="{W - 34}" y="44" class="in" font-size="15" fill="#64748b" text-anchor="end">what I build with</text>'
    for i, (slug, label) in enumerate(TOOLS):
        x, y = 34 + (i % 6) * 191, 70 + (i // 6) * 150
        logo = base64.b64encode((HERE / "logos" / f"{slug}.svg").read_bytes()).decode()
        body += (f'<rect x="{x}" y="{y}" width="177" height="136" rx="16" fill="#ffffff" stroke="#e2e8f0" stroke-width="1.5"/>'
                 f'<image x="{x + 60}" y="{y + 22}" width="57" height="57" href="data:image/svg+xml;base64,{logo}"/>'
                 f'<text x="{x + 88.5}" y="{y + 114}" text-anchor="middle" class="in" font-size="18" fill="#0f172a">{esc(label)}</text>')
    x = 34
    for name in ("SQL", "DAX", "SQLMesh", "Delta Lake", "Azure Synapse", "Azure DevOps"):
        w = len(name) * 10 + 36
        body += (f'<rect x="{x}" y="382" width="{w}" height="38" rx="19" fill="#dbeafe"/>'
                 f'<text x="{x + w / 2}" y="407" text-anchor="middle" class="in" font-size="17" fill="#1e40af">{name}</text>')
        x += w + 12
    label = ", ".join([n for _, n in TOOLS] + ["SQL", "DAX", "SQLMesh", "Delta Lake", "Azure Synapse", "Azure DevOps"])
    return panel(W, H, "~/tools", body, "Tools I use: " + label, A)


def repo_url(user, repo):
    return f"https://github.com/{user}/{repo}"


def main():
    cfg_path, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    p = json.loads(cfg_path.read_text())
    A = p.get("accent", "#1d4ed8")
    user = p["username"]
    (out / "assets").mkdir(parents=True, exist_ok=True)
    (out / "scripts").mkdir(exist_ok=True)
    (out / ".github/workflows").mkdir(parents=True, exist_ok=True)
    (out / "profile").mkdir(exist_ok=True)

    (out / "assets/hero.svg").write_text(hero(p, A))
    about_svg, about_label = about(p, A)
    (out / "assets/about.svg").write_text(about_svg)
    links = p.get("links", [])[:4]
    for i, l in enumerate(links):
        (out / f"assets/link-{i + 1}.svg").write_text(link_button(l, A))
    projects = p.get("projects", [])[:4]
    accents = [A, CYAN, VIOLET, ORANGE]
    for i, pr in enumerate(projects):
        (out / f"assets/project-{i + 1}.svg").write_text(card(pr, accents[i % 4]))
    if projects:
        (out / "assets/header-work.svg").write_text(header("~/featured-work", p.get("work_subtitle", "things I built"), A))
    if p.get("tools"):
        (out / "assets/tools.svg").write_text(tools(p["tools"], A))

    gi = out / ".gitignore"
    if "preview/" not in (gi.read_text() if gi.exists() else ""):
        with gi.open("a") as fh:
            fh.write("preview/\nscripts/__pycache__/\n")

    md = [f'<p align="center">\n  <img src="assets/hero.svg" width="100%" alt="{esc(p["name"])}. {esc(" / ".join(p["roles"]))}.">\n</p>',
          f'<p align="center">\n  <img src="assets/about.svg" width="100%" alt="{esc(about_label)}">\n</p>']
    if links:
        w = 96 // len(links)
        md.append('<p align="center">\n' + "\n".join(
            f'  <a href="{esc(l["url"])}"><img src="assets/link-{i + 1}.svg" width="{w}%" alt="{esc(l["label"])} {esc(l["handle"])}"></a>'
            for i, l in enumerate(links)) + "\n</p>")
    if projects:
        md.append('<p align="center">\n  <img src="assets/header-work.svg" width="100%" alt="Featured work">\n</p>')
        md.append('<p align="center">\n' + "\n".join(
            f'  <a href="{esc(pr.get("url") or repo_url(user, pr["repo"]))}"><img src="assets/project-{i + 1}.svg" width="49%" alt="{esc(pr["repo"])}: {esc(pr.get("description", ""))}"></a>'
            for i, pr in enumerate(projects)) + "\n</p>")
    if p.get("tools"):
        md.append(f'<p align="center">\n  <img src="assets/tools.svg" width="100%" alt="Tools I use: {esc(", ".join([n for _, n in TOOLS] + ["SQL", "DAX", "SQLMesh", "Delta Lake", "Azure Synapse", "Azure DevOps"]))}">\n</p>')
    md.append(f'<p align="center">\n  <img src="profile/city-3d.svg" width="100%" alt="{esc(user)}\'s last 12 months of contributions as an animated 3D city, one building per day, with commits, pull requests, active days, issues, repos, best streak and core languages: SQL, DAX, Python, PySpark and T-SQL. Updated daily.">\n</p>')
    md.append(f'<p align="center">\n  <img src="profile/fish.svg" width="100%" alt="Fish tank: a fish swims through the empty days of {esc(user)}\'s contribution graph and eats the food in them, while every day with contributions stays. Updated daily.">\n</p>')
    readme_path = out / "README.md"
    # The hybrid profile README is maintained as native Markdown. Preserve it
    # when regenerating the original SVG panel set.
    if not readme_path.exists() or "assets/profile-banner.svg" not in readme_path.read_text():
        readme_path.write_text("\n\n".join(md) + "\n")
    print(f"built {len(list((out / 'assets').glob('*.svg')))} panels; README: {readme_path}")


if __name__ == "__main__":
    main()
