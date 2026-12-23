# GA4 E-Commerce Funnel, Conversion & Retention Analytics

Product analytics on Google's public **GA4 e-commerce sample** (Google Merchandise Store, Nov 2020 - Jan 2021) using **BigQuery SQL** and Python.

**Data:** `bigquery-public-data.ga4_obfuscated_sample_ecommerce` ([dataset info](https://developers.google.com/analytics/bigquery/web-ecommerce-demo-dataset)), free to query in the BigQuery sandbox. Google obfuscates this dataset, so some values appear as `<Other>` or `(data deleted)`.

## Results

| Metric | Result |
| --- | --- |
| Visitors | 270,154 |
| Purchasers (visitor conversion) | 4,419 (1.64%) |
| Funnel: session > view item > cart > checkout > purchase | 267,116 > 60,354 > 12,432 > 5,620 > 2,903 |
| Biggest drop-off | View item > add to cart: 20.6% continue |
| Desktop vs mobile conversion | 1.60% vs 1.68%, difference 95% CI [-0.18, +0.02] pts, p = 0.13 |
| Week-1 / week-4 retention | 4.2% / 1.2% |
| Revenue | $362,165 |
| Data processed by the funnel query | 179 MB |

![Funnel](charts/funnel.png)
![Cohort retention](charts/cohort_heatmap.png)

## Findings and recommendations

1. **Most product viewers never add to cart** (79.4% drop). Test clearer price and delivery information on product pages; measure add-to-cart rate.
2. **Few visitors return** (4.2% in week 1). Test a return prompt such as cart reminders; measure week-1 retention and purchases.
3. **More than half of cart users never start checkout** (45.2% continue). Test a simpler cart page with costs shown upfront; measure checkout-start rate.

Traffic mediums differ only modestly: among the named ones, desktop conversion ranges from 1.49% (organic) to 1.88% (referral). No ad cost data is available.

Desktop and mobile show no clear conversion gap.

## How to read these numbers

- The funnel counts users who have each step and all earlier ones at any time in the period; event order is not enforced.
- 1,516 purchasers (34%) are missing at least one earlier event, so the funnel's end (2,903) is below total purchasers (4,419).
- 883 of 5,692 purchase events have transaction ID `(not set)`, so order counts and average order value are not reported.
- Retention uses calendar weeks, is weighted by cohort size, and skips the first cohort (one day only) in the averages; the heatmap still shows it.
- A "cohort" is a user's first visit *within this period*. Users who visited before 1 Nov 2020 also count as new, so early cohorts may show slightly higher retention.
- Segment and device figures cover segments with at least 500 users. The `(data deleted)` medium converts unusually high (about 7%), likely an effect of obfuscation, so no conclusion is drawn from it.
- Traffic medium is each user's first recorded value in the period, because some users have several.
- Revenue looks incomplete from 26 Jan 2021: purchasers stay at about 17-58 a day, but daily revenue falls to almost zero. Revenue totals are therefore a lower bound.
- Segment comparisons are observational, not A/B tests. The data covers three months, including the holiday season.

## Files

- `sql/` - funnel, segments, cohorts, daily KPIs, purchaser check
- `data/` - query outputs as CSV
- `analysis/analyze_exports.py` - charts, device test, `results.json`

## How to run

Run the queries in `sql/` in the BigQuery sandbox (`05_purchaser_check.sql` gives the visitor, purchaser and revenue totals), save the outputs of 01-03 to `data/` as `funnel.csv`, `segments.csv`, `cohorts.csv`, then:

```bash
pip install -r requirements.txt
python analysis/analyze_exports.py
```

---

**Author:** Vinitha Kamidi · [LinkedIn](https://www.linkedin.com/in/vinitha-kamidi) · [GitHub](https://github.com/VinithaKamidi)
