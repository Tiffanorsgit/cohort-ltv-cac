import numpy as np
import pandas as pd
import pytest

from cohorts import cohort_matrix, ltv_curve, unit_economics
from cohorts.report import render
from cohorts.synth import make


def tiny():
    o = pd.DataFrame([
        ("a", "2026-01-05", 100, "meta"), ("a", "2026-02-05", 100, "meta"),
        ("b", "2026-01-09", 200, "meta"),
        ("c", "2026-02-02", 50, "google"), ("c", "2026-03-01", 50, "google"),
    ], columns=["customer_id", "order_date", "revenue", "channel"])
    s = pd.DataFrame([("2026-01", "meta", 300.0), ("2026-02", "google", 60.0)], columns=["month", "channel", "spend"])
    return o, s


def test_cohort_matrix_hand_checked():
    m = cohort_matrix(tiny()[0])
    jan, feb = pd.Period("2026-01"), pd.Period("2026-02")
    assert m.loc[jan, "customers"] == 2 and m.loc[jan, 1] == 0.5
    assert m.loc[feb, 1] == 1.0 and 2 not in m.columns  # data ends in March


def test_ltv_only_uses_mature_cohorts():
    ltv = ltv_curve(tiny()[0], margin=1.0, max_age=2)
    assert ltv[0] == pytest.approx((300 + 50) / 3)
    assert ltv[2] == pytest.approx(400 / 2)  # only the January cohort is 2 months old


def test_unit_economics_hand_checked():
    o, s = tiny()
    e = unit_economics(o, s, margin=1.0, horizon=2)
    assert e.loc["meta", "cac"] == 150 and e.loc["google", "cac"] == 60
    assert e.loc["google", "payback_month"] == 1


@pytest.fixture(scope="module")
def sample():
    return make(months=12, new_per_month=250)


def test_referral_beats_meta_on_ltv_to_cac(sample):
    e = unit_economics(*sample)
    assert e.loc["referral", "ltv_to_cac"] > e.loc["meta", "ltv_to_cac"]
    assert e.loc["referral", "ltv_12m"] > e.loc["meta", "ltv_12m"]


def test_ltv_is_non_decreasing_and_report_renders(sample):
    o, s = sample
    ltv = ltv_curve(o)
    assert (ltv.diff().dropna() >= -1e-9).all()
    page = render(cohort_matrix(o), ltv, unit_economics(o, s))
    assert page.startswith("<!DOCTYPE html>") and "referral" in page
