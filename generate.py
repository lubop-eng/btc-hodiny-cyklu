"""
Hodiny Bitcoin cyklu pre Braiins Deck (obrázok 1280 x 480 pre widget Image).

1. Doplní denné uzatváracie ceny BTC/USD do data/btc_daily.csv (Coinbase, Kraken, CoinGecko – prvý funkčný).
2. Vykreslí špirálu v kalendárnej konvencii (1. 1. 2009 na 12 h, 1 otáčka = 4 roky) s ciferníkom
   48 mesiacov a ručičkou na aktuálnom mesiaci, plus panel s cenou a štyrmi dlaždicami.

Použitie:
    python generate.py                 # aktualizuje dáta a vykreslí site/hodiny.png
    python generate.py --no-update     # len vykreslí z existujúcich dát
"""
import argparse
import json
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Circle, FancyBboxPatch, Wedge

ROOT = Path(__file__).resolve().parent
CSV = ROOT / "data" / "btc_daily.csv"
OUT_DIR = ROOT / "site"

# ============================================================== dáta
UA = {"User-Agent": "btc-hodiny-cyklu/1.0 (+github actions)"}


def _get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())


def _today_utc():
    return pd.Timestamp(datetime.now(timezone.utc).date())


def parse_coinbase(js):
    # [[time, low, high, open, close, volume], ...]  (najnovšie prvé)
    rows = [(pd.to_datetime(c[0], unit="s").normalize(), float(c[4])) for c in js]
    return pd.DataFrame(rows, columns=["date", "close"])


def parse_kraken(js):
    if js.get("error"):
        raise RuntimeError(js["error"])
    key = [k for k in js["result"] if k != "last"][0]
    rows = [(pd.to_datetime(int(c[0]), unit="s").normalize(), float(c[4])) for c in js["result"][key]]
    return pd.DataFrame(rows, columns=["date", "close"])


def parse_coingecko(js):
    # body o 00:00 UTC = cena na konci predchádzajúceho dňa
    rows = []
    for ms, p in js["prices"]:
        t = pd.to_datetime(ms, unit="ms")
        if t.hour == 0 and t.minute < 5:
            rows.append((t.normalize() - pd.Timedelta(days=1), float(p)))
    return pd.DataFrame(rows, columns=["date", "close"])


SOURCES = [
    ("Coinbase", "https://api.exchange.coinbase.com/products/BTC-USD/candles?granularity=86400", parse_coinbase),
    ("Kraken", "https://api.kraken.com/0/public/OHLC?pair=XBTUSD&interval=1440", parse_kraken),
    ("CoinGecko", "https://api.coingecko.com/api/v3/coins/bitcoin/market_chart?vs_currency=usd&days=90&interval=daily",
     parse_coingecko),
]


def fetch_recent():
    today = _today_utc()
    for name, url, parser in SOURCES:
        try:
            new = parser(_get(url))
            new = new[new.date < today]  # len uzavreté dni
            if len(new) >= 5:
                print(f"[dáta] {name}: {len(new)} dní, posledný {new.date.max().date()}")
                return new
            print(f"[dáta] {name}: málo dát ({len(new)})", file=sys.stderr)
        except Exception as e:  # noqa: BLE001
            print(f"[dáta] {name} zlyhal: {e}", file=sys.stderr)
    return None


def load_and_update(update=True):
    df = pd.read_csv(CSV, parse_dates=["date"])
    if update:
        new = fetch_recent()
        if new is not None:
            df = pd.concat([df[~df.date.isin(new.date)], new]).sort_values("date")
            df = df.set_index("date").asfreq("D")
            df["close"] = df.close.interpolate(limit=7)
            df = df.dropna().reset_index()
            out = df.copy()
            out["date"] = out.date.dt.strftime("%Y-%m-%d")
            out["close"] = out.close.round(2)
            out.to_csv(CSV, index=False)
        else:
            print("[dáta] žiadny zdroj nefungoval, kreslím z uložených dát", file=sys.stderr)
    return df.rename(columns={"close": "price"})


# ============================================================== vzhľad
BG, FG, MUTED, GRID, PANEL = "#0b0f14", "#e8edf2", "#7d8794", "#2a323c", "#131a22"
ORANGE, GREEN, RED, BLUE, AMBER = "#f4a259", "#3fae6a", "#d64532", "#4ea8ff", "#c9a227"
HALVINGS = pd.to_datetime(["2012-11-28", "2016-07-09", "2020-05-11", "2024-04-19"])  # po 5. halvingu doplniť
PHASES = {1: ("býčí rok", GREEN), 2: ("medvedí rok", RED), 3: ("zotavenie, 1. rok", AMBER), 4: ("zotavenie, 2. rok", AMBER)}


def fmt(n, dec=0):
    return f"{n:,.{dec}f}".replace(",", " ").replace(".", ",")


def cycle_extremes(df):
    """Vrcholy cyklov (roky 2011, 2013, 2017, 2021, 2025, ...) a najnižšia cena do 2 rokov po každom vrchole."""
    tops, bots = [], []
    for ty in [2011] + list(range(2013, df.date.max().year + 1, 4)):
        seg = df[(df.date >= f"{ty}-01-01") & (df.date < f"{ty + 1}-06-01")]
        if not len(seg):
            continue
        t = seg.loc[seg.price.idxmax()]
        tops.append(t)
        after = df[(df.date > t.date) & (df.date < t.date + pd.Timedelta(days=730))]
        if len(after):
            bots.append(after.loc[after.price.idxmin()])
    return tops, bots


def render(df, now, out_png):
    df = df[df.date >= "2010-08-01"].reset_index(drop=True).copy()
    yrs = (df.date - pd.Timestamp("2009-01-01")).dt.days / 365.25
    df["theta"] = np.pi / 2 - 2 * np.pi * yrs / 4
    df["R"] = np.log10(df.price) + 1
    df["x"], df["y"] = df.R * np.cos(df.theta), df.R * np.sin(df.theta)
    df["sma"] = df.price.rolling(155, min_periods=30).mean()
    df["ath"] = df.price >= df.price.cummax()

    tops, bots = cycle_extremes(df)
    last = df.iloc[-1]
    ath_row = df.loc[df.price.idxmax()]
    dd = last.price / ath_row.price - 1
    vs_sma = last.price / last.sma - 1
    month = ((now.year - 2009) * 12 + now.month - 1) % 48  # 0..47
    year_in = month // 12 + 1
    phase_name, phase_col = PHASES[year_in]

    plt.rcParams.update({"font.family": "DejaVu Sans", "text.color": FG})
    fig = plt.figure(figsize=(12.8, 4.8), dpi=100, facecolor=BG)
    ax = fig.add_axes([0.012, 0.0, 0.36, 1.0])
    ax.set_facecolor(BG)
    ax.set_aspect("equal")
    ax.axis("off")

    # ciferník: fázy a 48 dielikov
    R0, R1 = 6.7, 7.2
    for t1, t2, col in [(0, 90, GREEN), (-90, 0, RED), (-270, -90, AMBER)]:
        ax.add_patch(Wedge((0, 0), R1, t1, t2, width=R1 - R0, color=col, alpha=0.30, lw=0))
    for m in range(48):
        a = np.pi / 2 - 2 * np.pi * m / 48
        r_in = R0 - (0.18 if m % 12 == 0 else 0.0)
        ax.plot([r_in * np.cos(a), R1 * np.cos(a)], [r_in * np.sin(a), R1 * np.sin(a)],
                color=BG if m % 12 else FG, lw=2.2 if m % 12 == 0 else 1.0, zorder=3)
    for k in range(1, 7):
        ax.add_patch(Circle((0, 0), k, fill=False, color=GRID, lw=0.8))
    for ang in range(0, 360, 45):
        a = np.deg2rad(ang)
        ax.plot([0, 6.55 * np.cos(a)], [0, 6.55 * np.sin(a)], color=GRID, lw=0.7 if ang % 90 else 1.0, zorder=0)
    for k, lab in [(3, "$100"), (6, "$100k")]:
        ax.text(k - 0.1, -0.16, lab, fontsize=10.5, color=MUTED, ha="right", va="top")
    yl = 7.5
    kw = dict(fontsize=10.5, color=MUTED, ha="center")
    ax.text(0, yl, "'09 '13 '17 '21 '25", va="bottom", **kw)
    ax.text(0, -yl, "'11 '15 '19 '23 '27", va="top", **kw)
    ax.text(yl, 0, "'10 '14 '18 '22 '26", va="center", rotation=-90, **kw)
    ax.text(-yl, 0, "'12 '16 '20 '24 '28", va="center", rotation=90, **kw)

    # cena
    ax.plot(df.x, df.y, color=ORANGE, lw=2.4, solid_capstyle="round", zorder=2)
    a_ = df[df.ath]
    ax.scatter(a_.x, a_.y, s=7, color=GREEN, zorder=3, lw=0)
    for t in tops:
        ax.scatter([t.x], [t.y], s=55, color=GREEN, zorder=4, edgecolor=BG, lw=0.8)
    for i, b in enumerate(bots):
        if i == len(bots) - 1 and b.date >= last.date - pd.Timedelta(days=365):
            ax.scatter([b.x], [b.y], s=70, facecolor="none", edgecolor=RED, zorder=4, lw=1.8)  # zatiaľ
        else:
            ax.scatter([b.x], [b.y], s=55, color=RED, zorder=4, edgecolor=BG, lw=0.8)
    for h in HALVINGS:
        r = df[df.date == h]
        if len(r):
            ax.scatter([r.x.iloc[0]], [r.y.iloc[0]], s=55, color="#ffffff", zorder=4, edgecolor=BG, lw=0.8)
    ax.scatter([last.x], [last.y], s=180, color=BLUE, alpha=0.25, zorder=5, lw=0)
    ax.scatter([last.x], [last.y], s=40, color=BLUE, zorder=6, edgecolor="white", lw=0.8)

    # ručička a zvýraznený mesiac
    ha = np.pi / 2 - 2 * np.pi * (month + 0.5) / 48
    m0 = 90 - 360 * (month + 1) / 48
    ax.add_patch(Wedge((0, 0), 7.32, m0, m0 + 7.5, width=0.75, color=BLUE, alpha=0.95, lw=0, zorder=6))
    ax.plot([0, 6.62 * np.cos(ha)], [0, 6.62 * np.sin(ha)], color=BLUE, lw=2.2, alpha=0.75, zorder=7,
            solid_capstyle="round")
    ax.add_patch(Circle((0, 0), 0.28, fc=BG, ec=BLUE, lw=2, zorder=8))
    ax.set_xlim(-8.05, 8.05)
    ax.set_ylim(-8.05, 8.05)

    # legenda pri grafe
    h = [Line2D([], [], color=ORANGE, lw=4, label="Bitcoin"),
         Line2D([], [], ls="", marker="o", ms=10, color=GREEN, label="historické maximum"),
         Line2D([], [], ls="", marker="o", ms=10, color=RED, label="dno cyklu"),
         Line2D([], [], ls="", marker="o", ms=10, color="#ffffff", label="halving"),
         Line2D([], [], ls="", marker="o", ms=10, color=BLUE, label="dnes")]
    fig.legend(handles=h, loc="upper left", bbox_to_anchor=(0.398, 0.955), frameon=False, fontsize=13,
               labelcolor=MUTED, handlelength=1.4, labelspacing=0.55, borderaxespad=0)

    # cena vpravo
    fig.text(0.988, 0.865, "BITCOIN ŠPIRÁLA", fontsize=17, color=MUTED, fontweight="bold", ha="right")
    fig.text(0.988, 0.565, f"{fmt(last.price)} USD", fontsize=52, color=FG, fontweight="bold", ha="right")
    fig.text(0.988, 0.465, f"stav k {last.date:%-d. %-m. %Y}", fontsize=15, color=MUTED, ha="right")

    # dlaždice
    cur_bot = bots[-1] if bots else last
    tiles = [
        ("OD MAXIMA", f"{fmt(dd * 100, 0)} %", f"ATH {fmt(ath_row.price)}", RED if dd < 0 else GREEN),
        ("FÁZA CYKLU", f"{month + 1}/48", phase_name, phase_col),
        ("VS. PRIEMER", f"{fmt(vs_sma * 100, 0)} %", "155 dní · proxy STH", RED if vs_sma < 0 else GREEN),
        ("DNO CYKLU", f"{fmt(cur_bot.price / 1000, 1)}k", f"USD · {cur_bot.date:%-d. %-m. %Y}", RED),
    ]
    X0, TW, TH, TY = 0.405, 0.1395, 0.355, 0.05
    for i, (lab, val, sub, col) in enumerate(tiles):
        tx = X0 + i * (TW + 0.0095)
        fig.patches.append(FancyBboxPatch((tx, TY), TW, TH, boxstyle="round,pad=0,rounding_size=0.012",
                                          transform=fig.transFigure, fc=PANEL, ec=GRID, lw=1.2, figure=fig))
        fig.text(tx + 0.012, TY + TH - 0.075, lab, fontsize=13, color=MUTED, fontweight="bold")
        fig.text(tx + 0.012, TY + 0.12, val, fontsize=31, color=col, fontweight="bold")
        fig.text(tx + 0.012, TY + 0.04, sub, fontsize=11.5, color=MUTED)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=100, facecolor=BG)
    plt.close(fig)
    return {"date": str(last.date.date()), "price": round(float(last.price), 2), "month": month + 1,
            "phase": phase_name, "drawdown_pct": round(dd * 100, 1), "vs_sma_pct": round(vs_sma * 100, 1),
            "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-update", action="store_true", help="nesťahovať nové ceny")
    ap.add_argument("--now", help="dátum pre ručičku YYYY-MM-DD (predvolene dnes UTC)")
    args = ap.parse_args()
    df = load_and_update(update=not args.no_update)
    now = pd.Timestamp(args.now) if args.now else _today_utc()
    info = render(df, now, OUT_DIR / "hodiny.png")
    (OUT_DIR / "status.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT_DIR / "index.html").write_text(
        "<!DOCTYPE html><html lang='sk'><head><meta charset='utf-8'><title>Hodiny Bitcoin cyklu</title>"
        "<style>body{background:#0b0f14;color:#e8edf2;font-family:sans-serif;text-align:center;padding:20px}"
        "img{max-width:100%}</style></head><body><img src='hodiny.png' alt='Hodiny Bitcoin cyklu'>"
        f"<p>Vygenerované {info['generated_utc']} UTC · cena k {info['date']}</p></body></html>",
        encoding="utf-8")
    print(json.dumps(info, ensure_ascii=False))


if __name__ == "__main__":
    main()
