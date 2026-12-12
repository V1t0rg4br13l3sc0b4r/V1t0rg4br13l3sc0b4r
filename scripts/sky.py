#!/usr/bin/env python3
"""Atualiza o bloco "céu de Foz" do README. Tudo calculado offline, sem API:
fase da Lua (mês sinódico) e nascer/pôr do Sol (algoritmo da NOAA).

Uso: python3 scripts/sky.py README.md
"""
import math
import re
import sys
from datetime import date, datetime, timedelta, timezone

LAT, LON, TZ = -25.5163, -54.5854, -3  # Foz do Iguaçu
SYNODIC = 29.530588853
NEW_MOON_REF = datetime(2000, 1, 6, 18, 14, tzinfo=timezone.utc)

# destaques do céu noturno (~21h, hemisfério sul), por mês
CEU_DO_MES = {
    1: "Órion, Sirius e as Plêiades", 2: "Órion, Canopus e Gêmeos",
    3: "Leão, Canopus e Carina", 4: "Cruzeiro do Sul, Leão e Centauro",
    5: "Cruzeiro do Sul, Alfa Centauri e Virgem", 6: "Escorpião, Cruzeiro do Sul e Libra",
    7: "Escorpião e Sagitário, no centro da Via Láctea", 8: "Sagitário, Escorpião e a Via Láctea",
    9: "Sagitário, Capricórnio e Altair", 10: "Fomalhaut e Pégaso",
    11: "Plêiades, Fomalhaut e Andrômeda", 12: "Órion, Plêiades e Aldebarã",
}


def moon(now):
    age = ((now - NEW_MOON_REF).total_seconds() / 86400) % SYNODIC
    illum = (1 - math.cos(2 * math.pi * age / SYNODIC)) / 2
    names = [(1.85, "🌑", "Lua nova"), (5.54, "🌒", "Lua crescente"), (9.23, "🌓", "Quarto crescente"),
             (12.92, "🌔", "Crescente gibosa"), (16.61, "🌕", "Lua cheia"), (20.30, "🌖", "Minguante gibosa"),
             (23.99, "🌗", "Quarto minguante"), (27.68, "🌘", "Lua minguante"), (99, "🌑", "Lua nova")]
    emoji, name = next((e, n) for lim, e, n in names if age < lim)
    to_full = (SYNODIC / 2 - age) % SYNODIC
    next_full = (now + timedelta(days=to_full)).astimezone(timezone(timedelta(hours=TZ))).date()
    return emoji, name, illum, next_full


def sun(d):
    """Nascer e pôr do Sol (hora local) pelo algoritmo simplificado da NOAA."""
    n = d.timetuple().tm_yday
    g = 2 * math.pi / 365 * (n - 1)
    eqtime = 229.18 * (0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g)
                       - 0.014615 * math.cos(2 * g) - 0.040849 * math.sin(2 * g))
    decl = (0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g) - 0.006758 * math.cos(2 * g)
            + 0.000907 * math.sin(2 * g) - 0.002697 * math.cos(3 * g) + 0.00148 * math.sin(3 * g))
    lat = math.radians(LAT)
    ha = math.degrees(math.acos(math.cos(math.radians(90.833)) / (math.cos(lat) * math.cos(decl))
                                - math.tan(lat) * math.tan(decl)))
    def hhmm(minutes_utc):
        m = (minutes_utc + TZ * 60) % 1440
        return f"{int(m // 60):02d}:{int(m % 60):02d}"
    rise = 720 - 4 * (LON + ha) - eqtime
    sett = 720 - 4 * (LON - ha) - eqtime
    return hhmm(rise), hhmm(sett), (sett - rise) / 60


def block(now):
    local = now.astimezone(timezone(timedelta(hours=TZ)))
    d = local.date()
    emoji, name, illum, next_full = moon(now)
    rise, sett, hours = sun(d)
    return "\n".join([
        "```text",
        f"$ ./ceu_de_foz --hoje   # {d.strftime('%d/%m/%Y')}, calculado offline",
        f"  {emoji}  {name}, {illum * 100:.0f}% iluminada · próxima cheia em {next_full.strftime('%d/%m')}",
        f"  🌅  Sol nasce {rise} · se põe {sett} · {hours:.1f} h de luz",
        f"  🔭  No céu esta noite: {CEU_DO_MES[d.month]}",
        "```",
    ])


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "README.md"
    txt = open(path, encoding="utf-8").read()
    new = re.sub(r"(<!-- CEU:INICIO -->\n).*?(\n<!-- CEU:FIM -->)",
                 lambda m: m.group(1) + block(datetime.now(timezone.utc)) + m.group(2), txt, flags=re.S)
    if new != txt:
        open(path, "w", encoding="utf-8").write(new)
    print(block(datetime.now(timezone.utc)))


if __name__ == "__main__":
    main()
