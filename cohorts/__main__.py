"""CLI: python -m cohorts report orders.csv spend.csv [--margin 0.6] [--html output/report.html]"""
import argparse
import os
import sys

import pandas as pd

from .core import cohort_matrix, ltv_curve, unit_economics
from .report import render


def main(argv=None):
    p = argparse.ArgumentParser(prog="cohorts", description="Cohorts, LTV and CAC")
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("report")
    r.add_argument("orders"); r.add_argument("spend")
    r.add_argument("--margin", type=float, default=0.6, help="gross margin used for LTV")
    r.add_argument("--horizon", type=int, default=12)
    r.add_argument("--html", default="output/report.html")
    s = sub.add_parser("sample"); s.add_argument("dir")
    a = p.parse_args(argv)
    if a.cmd == "sample":
        from .synth import make
        o, sp = make()
        o.to_csv(f"{a.dir}/orders.csv", index=False); sp.to_csv(f"{a.dir}/spend.csv", index=False)
        print(f"wrote {len(o):,} orders and {len(sp)} spend rows to {a.dir}/")
        return 0
    orders, spend = pd.read_csv(a.orders), pd.read_csv(a.spend)
    econ = unit_economics(orders, spend, a.margin, a.horizon)
    print(econ.to_string(float_format=lambda v: f"{v:,.1f}"), "\n")
    ltv = ltv_curve(orders, a.margin, a.horizon)
    print("blended LTV (cumulative margin per customer): " + "  ".join(f"M{m}:{v:,.0f}" for m, v in ltv.items() if m in (0, 1, 3, 6, 12)))
    mat = cohort_matrix(orders, a.horizon)
    os.makedirs(os.path.dirname(a.html) or ".", exist_ok=True)
    with open(a.html, "w", encoding="utf-8") as f:
        f.write(render(mat, ltv, econ))
    print(f"wrote {a.html}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
