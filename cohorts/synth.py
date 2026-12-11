"""Synthetic D2C orders and spend. Planted truth: referral and organic customers repeat
more; Meta brings volume at a high CAC; Google sits in between."""
import numpy as np
import pandas as pd

CH = {  # share of new customers, monthly repeat probability, monthly spend
    "meta": (0.45, 0.10, 420_000),
    "google": (0.30, 0.16, 260_000),
    "influencer": (0.15, 0.12, 150_000),
    "referral": (0.10, 0.26, 25_000),
}


def make(months=18, new_per_month=420, seed=9):
    rng = np.random.default_rng(seed)
    start = pd.Period("2025-06", "M")
    orders, spend, cid = [], [], 0
    for m in range(months):
        per = start + m
        for ch, (share, rep, sp) in CH.items():
            spend.append((str(per), ch, float(round(sp * rng.uniform(0.85, 1.15), -3))))
            for _ in range(rng.poisson(new_per_month * share)):
                cid += 1
                p = rep * rng.uniform(0.6, 1.4)
                for age in range(months - m):
                    if age == 0 or rng.random() < p * (0.97 ** age):
                        day = int(rng.integers(1, 28))
                        orders.append((f"C{cid:06d}", f"{per + age}-{day:02d}", float(round(rng.gamma(6, 220))), ch))
    o = pd.DataFrame(orders, columns=["customer_id", "order_date", "revenue", "channel"])
    s = pd.DataFrame(spend, columns=["month", "channel", "spend"])
    return o, s
