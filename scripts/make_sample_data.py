"""Create made-up GSC exports in sample_data/ (deliberately messy, to show cleaning)."""

import random
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

SITE = "https://www.example.com"
OUT = Path(__file__).resolve().parent.parent / "sample_data"
DAYS = 28
PERIODS = {"previous": date(2026, 10, 26), "current": date(2026, 11, 23)}

PRODUCTS = [
    "water pump",
    "led bulb",
    "cctv camera",
    "steel pipe",
    "packing machine",
    "solar panel",
    "office chair",
    "cotton fabric",
    "air compressor",
    "safety shoes",
]
PATTERNS = [
    "{}",
    "{} price",
    "{} manufacturer",
    "{} supplier in delhi",
    "{} near me",
    "{} wholesale",
    "types of {}",
    "how to choose {}",
]

# (CTR multiplier, position shift) applied to the current period.
PAGE_CHANGES = {
    "cctv camera": (0.55, 0.2),
    "steel pipe": (0.60, 2.8),
    "office chair": (0.80, 0.1),
    "solar panel": (1.25, -0.8),
}


def row(impressions, ctr, position):
    clicks = round(impressions * ctr)
    return [clicks, impressions, f"{clicks / impressions * 100:.2f}%", round(position, 2)]


def build(period, base):
    now = period == "current"
    pages, queries = [], []
    for product, (volume, ctr, position) in base.items():
        factor, shift = PAGE_CHANGES.get(product, (1, 0)) if now else (1, 0)
        slug = product.replace(" ", "-")
        growth = random.uniform(1.0, 1.12) if now else 1
        for prefix, share in (("products", 1), ("guides", 0.3)):
            pages.append(
                [
                    f"{SITE}/{prefix}/{slug}",
                    *row(int(volume * share * growth), ctr * factor, position + shift),
                ]
            )
        for i, pattern in enumerate(PATTERNS):
            queries.append(
                [
                    pattern.format(product),
                    *row(
                        int(volume * growth / (i + 5)),
                        ctr * factor * (1.1 - i * 0.07),
                        position + shift + i * 0.4,
                    ),
                ]
            )

    # Daily totals add up to the page totals, with quieter weekends.
    clicks, shown = sum(p[1] for p in pages), sum(p[2] for p in pages)
    position = sum(p[2] * p[4] for p in pages) / shown
    days = [PERIODS[period] + timedelta(d) for d in range(DAYS)]
    weights = [(0.65 if d.weekday() >= 5 else 1) * random.uniform(0.93, 1.07) for d in days]
    dates = []
    for day, weight in zip(days, weights, strict=True):
        part = weight / sum(weights)
        dates.append(
            [
                day.isoformat(),
                *row(
                    round(shown * part),
                    clicks / shown * random.uniform(0.96, 1.04),
                    position + random.uniform(-0.2, 0.2),
                ),
            ]
        )

    # The mess: tracking URLs, trailing slashes, case, spaces, duplicates, bad rows.
    pages.append([f"{SITE}/products/water-pump/?utm_source=mail", 14, 310, "4.52%", 6.1])
    pages.append([f"{SITE}/products/led-bulb#reviews", 9, 205, "4.39%", 7.4])
    pages += [pages[0], [None, 3, 40, "7.5%", 9.0]]
    queries += [
        ["  Water   Pump ", 11, 240, "4.58%", 5.9],
        queries[3],
        ["led bulb offer", "-", "n/a", "", ""],
    ]
    dates.append(dates[4])

    folder = OUT / period
    folder.mkdir(parents=True, exist_ok=True)
    for name, first, rows in (
        ("Chart", "Date", dates),
        ("Pages", "Top pages", pages),
        ("Queries", "Top queries", queries),
    ):
        rows = [[f"{v:,}" if type(v) is int else v for v in r] for r in rows]
        pd.DataFrame(rows, columns=[first, "Clicks", "Impressions", "CTR", "Position"]).to_csv(
            folder / f"{name}.csv", index=False, encoding="utf-8"
        )


if __name__ == "__main__":
    random.seed(7)
    base = {
        p: (random.randint(6000, 42000), random.uniform(0.03, 0.075), random.uniform(3, 11))
        for p in PRODUCTS
    }
    for period in PERIODS:
        build(period, base)
    print(f"Sample data written to {OUT}")
