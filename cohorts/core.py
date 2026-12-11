"""Unit economics for a D2C / subscription business.

orders.csv: customer_id, order_date, revenue, channel (the customer's acquisition channel)
spend.csv:  month (YYYY-MM), channel, spend

* retention: share of each monthly cohort that ordered again in month N
* LTV: cumulative gross margin per acquired customer by month N, averaged over
  cohorts old enough to have that month (young cohorts don't drag it down)
* CAC: spend in a channel ÷ new customers that channel brought in
* payback: first month where cumulative margin per customer ≥ CAC
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def _orders(orders: pd.DataFrame) -> pd.DataFrame:
    o = orders.copy()
    o["order_date"] = pd.to_datetime(o["order_date"])
    o["month"] = o["order_date"].dt.to_period("M")
    first = o.groupby("customer_id")["month"].transform("min")
    o["cohort"] = first
    o["age"] = (o["month"] - o["cohort"]).apply(lambda d: d.n)
    return o


def cohort_matrix(orders: pd.DataFrame, max_age: int = 12) -> pd.DataFrame:
    """Rows: cohort month. Columns: months since first order. Values: share of cohort active."""
    o = _orders(orders)
    active = o.groupby(["cohort", "age"])["customer_id"].nunique().unstack(fill_value=0)
    size = active[0]
    m = active.div(size, axis=0)
    last = o["month"].max()
    for c in m.index:  # blank out months that haven't happened yet for this cohort
        m.loc[c, [a for a in m.columns if c + a > last]] = np.nan
    m = m.loc[:, [a for a in m.columns if a <= max_age]]
    m.insert(0, "customers", size)
    return m


def ltv_curve(orders: pd.DataFrame, margin: float = 0.6, max_age: int = 12, channel: str | None = None) -> pd.Series:
    o = _orders(orders)
    if channel is not None:
        o = o[o["channel"] == channel]
    last = o["month"].max()
    rev = o.groupby(["cohort", "age"])["revenue"].sum().unstack(fill_value=0.0)
    size = o.groupby("cohort")["customer_id"].nunique()
    per_cust = rev.div(size, axis=0).cumsum(axis=1) * margin
    out = {}
    for a in range(max_age + 1):
        if a not in per_cust.columns:
            per_cust[a] = per_cust.iloc[:, -1]
        mature = [c for c in per_cust.index if c + a <= last]
        if mature:
            w = size.loc[mature]
            out[a] = float(np.average(per_cust.loc[mature, a], weights=w))
    return pd.Series(out, name="ltv").rename_axis("month")


def unit_economics(orders: pd.DataFrame, spend: pd.DataFrame, margin: float = 0.6, horizon: int = 12) -> pd.DataFrame:
    o = _orders(orders)
    new = o.drop_duplicates("customer_id").groupby("channel")["customer_id"].count()
    sp = spend.groupby("channel")["spend"].sum()
    rows = []
    for ch in sorted(set(new.index) | set(sp.index)):
        n, s = int(new.get(ch, 0)), float(sp.get(ch, 0.0))
        cac = s / n if n else np.nan
        curve = ltv_curve(orders, margin, horizon, ch) if n else pd.Series(dtype=float)
        ltv = float(curve.iloc[-1]) if len(curve) else np.nan
        pay = next((int(m) for m, v in curve.items() if cac and v >= cac), None) if s else 0
        rows.append({"channel": ch, "new_customers": n, "spend": s, "cac": cac,
                     f"ltv_{horizon}m": ltv, "ltv_to_cac": ltv / cac if cac else np.nan,
                     "payback_month": pay if pay is not None else f">{int(curve.index.max()) if len(curve) else horizon}"})
    return pd.DataFrame(rows).set_index("channel").sort_values("ltv_to_cac", ascending=False)
