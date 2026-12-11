# Cohort, LTV & CAC Report

D2C brands often judge channels on ROAS from the first order. That makes channels with cheap first orders look great, even if those customers never come back, while referral and organic customers who reorder for a year look average.

This tool joins **orders** with **ad spend** and works out the unit economics that should decide the budget: retention by cohort, lifetime value, CAC and payback month per acquisition channel. It writes everything into one self-contained HTML report.

![report](docs/report.png)

```
orders.csv (customer_id, order_date, revenue, channel)  +  spend.csv (month, channel, spend)
   ─► monthly cohorts ─► retention matrix (future months left blank, not counted as churn)
   ─► LTV curve: cumulative gross margin per customer, averaged only over cohorts old enough
   ─► CAC = spend ÷ new customers per channel ─► LTV:CAC and payback month
   ─► output/report.html (no JavaScript, opens anywhere, easy to email)
```

## Use

```bash
pip install -r requirements.txt
python -m cohorts sample samples                       # 18 months of synthetic orders + spend
python -m cohorts report samples/orders.csv samples/spend.csv --margin 0.6
python -m pytest -q
```

Sample output:

```
            new_customers       spend     cac  ltv_12m  ltv_to_cac payback_month
referral              763   448,000.0   587.2  2,929.0         5.0             0
google               2208 4,704,000.0 2,130.4  2,053.0         1.0           >12
influencer           1137 2,710,000.0 2,383.5  1,740.8         0.7           >12
meta                 3351 7,583,000.0 2,262.9  1,552.5         0.7           >12
```

Meta brings the most customers, but a year of their margin doesn't cover what it cost to acquire them. Referral pays back on the first order. The usual next steps: put money into a referral programme, and test Meta with a lower bid cap or a different audience before cutting it.

## Details that matter

- **Young cohorts don't drag LTV down.** Month-6 LTV is averaged only over cohorts that have lived 6 months.
- **Gross margin, not revenue.** Pass `--margin` (product cost, shipping, payment fees). LTV on revenue makes every channel look profitable.
- **Channel = acquisition channel** of the customer's first order, so repeat orders are credited to the channel that won the customer.

## Limits

CAC here is blended per channel and month. It doesn't separate prospecting from retargeting unless your spend file does. The sample data is synthetic.
