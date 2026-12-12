#!/usr/bin/env python3
"""Gera assets/sweep.svg: um robô varre o grafo de contribuições em zigue-zague
(cobertura boustrophedon), "acendendo" cada dia por onde passa.

Uso:
  GITHUB_TOKEN=... python3 scripts/sweep.py --login V1t0rg4br13l3sc0b4r --out assets/sweep.svg
  python3 scripts/sweep.py --demo --out assets/sweep.svg   # dados aleatórios, sem rede
"""
import argparse
import json
import os
import random
import sys
import urllib.request
from datetime import date, timedelta

CELL, GAP, PAD_X, PAD_TOP, PAD_BOTTOM = 12, 3, 20, 46, 34
PALETTE = ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"]
LEVELS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2,
          "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
SECONDS_PER_CELL = 0.06
HOLD = 3.0  # segundos parado no fim antes de recomeçar

QUERY = """query($login:String!){user(login:$login){contributionsCollection{
contributionCalendar{totalContributions weeks{contributionDays{
contributionCount date weekday contributionLevel}}}}}}"""


def fetch(login, token):
    body = json.dumps({"query": QUERY, "variables": {"login": login}}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql", data=body,
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json",
                 "User-Agent": "profile-sweep"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if "errors" in data:
        sys.exit(f"GraphQL: {data['errors']}")
    cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = [[(d["weekday"], LEVELS.get(d["contributionLevel"], 0), d["contributionCount"])
              for d in w["contributionDays"]] for w in cal["weeks"]]
    return weeks, cal["totalContributions"]


def demo():
    rnd = random.Random(42)
    start = date.today() - timedelta(days=364)
    start -= timedelta(days=(start.weekday() + 1) % 7)  # domingo
    weeks, total, d = [], 0, start
    while d <= date.today():
        week = []
        for _ in range(7):
            if d > date.today():
                break
            lvl = rnd.choices(range(5), weights=[45, 25, 15, 10, 5])[0]
            n = 0 if lvl == 0 else lvl * rnd.randint(1, 3)
            total += n
            week.append(((d.weekday() + 1) % 7, lvl, n))
            d += timedelta(days=1)
        weeks.append(week)
    return weeks, total


def xy(col, row):
    return PAD_X + col * (CELL + GAP), PAD_TOP + row * (CELL + GAP)


def robot(cx, cy):
    # robô original: cabeça quadrada, antena, dois olhos
    return (f'<g id="bot"><line x1="0" y1="-11" x2="0" y2="-16" stroke="#58a6ff" stroke-width="1.5"/>'
            f'<circle cx="0" cy="-17" r="2" fill="#ff7b72"><animate attributeName="opacity" '
            f'values="1;0.2;1" dur="0.8s" repeatCount="indefinite"/></circle>'
            f'<rect x="-9" y="-11" width="18" height="16" rx="4" fill="#0d1117" stroke="#58a6ff" stroke-width="1.5"/>'
            f'<circle cx="-4" cy="-4" r="2.2" fill="#79c0ff"/><circle cx="4" cy="-4" r="2.2" fill="#79c0ff"/>'
            f'<rect x="-4" y="1" width="8" height="1.6" rx="0.8" fill="#79c0ff"/></g>')


def build(weeks, total):
    # caminho boustrophedon: semana 0 de cima p/ baixo, semana 1 de baixo p/ cima...
    path_cells = []
    for c, week in enumerate(weeks):
        rows = sorted(week, key=lambda t: t[0])
        if c % 2:
            rows = rows[::-1]
        path_cells += [(c, wd, lvl) for wd, lvl, _ in rows]
    n = len(path_cells)
    sweep_t = n * SECONDS_PER_CELL
    T = sweep_t + HOLD
    width = PAD_X * 2 + len(weeks) * (CELL + GAP) - GAP
    height = PAD_TOP + 7 * (CELL + GAP) - GAP + PAD_BOTTOM

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
           f'width="{width}" height="{height}" font-family="ui-monospace,SFMono-Regular,Menlo,monospace">',
           f'<rect width="100%" height="100%" rx="10" fill="#0d1117"/>',
           f'<text x="{PAD_X}" y="22" fill="#7ee787" font-size="12">vitor@foz:~$ ./varredura --alvo contribuicoes '
           f'--modo zigue-zague</text>',
           f'<text x="{PAD_X}" y="37" fill="#8b949e" font-size="10">{total} contribuições no último ano · '
           f'{n} células mapeadas</text>']
    for i, (c, r, lvl) in enumerate(path_cells):
        x, y = xy(c, r)
        k = (i * SECONDS_PER_CELL) / T
        k2 = min(k + 0.002, 0.999)
        out.append(f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="2" fill="{PALETTE[lvl]}" '
                   f'opacity="0.18"><animate attributeName="opacity" values="0.18;0.18;1;1;0.18" '
                   f'keyTimes="0;{k:.4f};{k2:.4f};0.995;1" dur="{T:.2f}s" repeatCount="indefinite"/></rect>')
    pts = []
    for c, r, _ in path_cells:
        x, y = xy(c, r)
        pts.append(f"{x + CELL / 2:.1f},{y + CELL / 2:.1f}")
    motion = "M" + " L".join(pts)
    end_frac = sweep_t / T
    out.append(f'<g>{robot(0, 0)}<animateMotion path="{motion}" dur="{T:.2f}s" repeatCount="indefinite" '
               f'keyPoints="0;1;1" keyTimes="0;{end_frac:.4f};1" calcMode="linear"/></g>')
    out.append(f'<text x="{PAD_X}" y="{height - 12}" fill="#8b949e" font-size="10">'
               f'cobertura completa · gerado por GitHub Actions</text>')
    out.append("</svg>")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--login", default=os.environ.get("GITHUB_REPOSITORY_OWNER", ""))
    ap.add_argument("--out", default="assets/sweep.svg")
    ap.add_argument("--demo", action="store_true")
    a = ap.parse_args()
    if a.demo:
        weeks, total = demo()
    else:
        token = os.environ.get("GITHUB_TOKEN")
        if not token or not a.login:
            sys.exit("Defina GITHUB_TOKEN e --login (ou use --demo).")
        weeks, total = fetch(a.login, token)
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(build(weeks, total))
    print(f"ok: {a.out}")


if __name__ == "__main__":
    main()
