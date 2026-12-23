"""Turn the BigQuery query exports into charts and a results.json for the README.

Inputs (export each query result from BigQuery as CSV into ./data/):
  data/funnel.csv     <- sql/01_funnel_by_user.sql
  data/segments.csv   <- sql/02_conversion_by_segment.sql
  data/cohorts.csv    <- sql/03_weekly_cohort_retention.sql

Outputs: charts/funnel.png, charts/cohort_heatmap.png, results.json
"""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from statsmodels.stats.proportion import proportions_ztest, confint_proportions_2indep


def funnel_chart(funnel: pd.DataFrame, out: Path) -> dict:
    funnel = funnel.sort_values("step")
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.barh(funnel["stage"][::-1], funnel["users"][::-1], color="#3b6ea5")
    for i, (u, c) in enumerate(zip(funnel["users"][::-1], funnel["conversion_from_previous"][::-1])):
        label = f"{int(u):,}" + ("" if pd.isna(c) else f"  ({c:.1%} of previous)")
        ax.text(u, i, " " + label, va="center", fontsize=9)
    ax.set_xlim(0, funnel["users"].max() * 1.35)
    ax.set_xlabel("Users")
    ax.set_title("Purchase funnel (users reaching each step)")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)
    worst = funnel.dropna(subset=["conversion_from_previous"]).nsmallest(1, "conversion_from_previous").iloc[0]
    return {
        "stages": funnel[["stage", "users", "conversion_from_previous"]].astype(object).where(funnel.notna(), None).to_dict("records"),
        "overall_conversion": float(funnel["users"].iloc[-1] / funnel["users"].iloc[0]),
        "biggest_drop_stage": worst["stage"],
        "biggest_drop_conversion": float(worst["conversion_from_previous"]),
    }


def device_comparison(segments: pd.DataFrame) -> dict:
    """Desktop vs mobile conversion. Observational comparison, NOT an A/B test:
    the groups differ in more than device, so this shows a gap, not its cause."""
    by_device = segments.groupby("device_category")[["users", "purchasers", "revenue_usd"]].sum()
    if not {"desktop", "mobile"}.issubset(by_device.index):
        return {"note": "desktop and mobile not both present"}
    d, m = by_device.loc["desktop"], by_device.loc["mobile"]
    z, p = proportions_ztest([d.purchasers, m.purchasers], [d.users, m.users])
    lo, hi = confint_proportions_2indep(d.purchasers, d.users, m.purchasers, m.users, compare="diff")
    return {
        "desktop_conversion": float(d.purchasers / d.users),
        "mobile_conversion": float(m.purchasers / m.users),
        "diff_desktop_minus_mobile": float(d.purchasers / d.users - m.purchasers / m.users),
        "ci_95": [float(lo), float(hi)],
        "z": float(z),
        "p_value": float(p),
        "caveat": "observational segment comparison, not a randomized test",
    }


def cohort_heatmap(cohorts: pd.DataFrame, out: Path, max_weeks: int = 8) -> dict:
    grid = (cohorts[cohorts["week_number"] <= max_weeks]
            .pivot(index="cohort_week", columns="week_number", values="retention_rate"))
    fig, ax = plt.subplots(figsize=(9, 5))
    im = ax.imshow(grid.values, aspect="auto", cmap="Blues", vmin=0, vmax=np.nanmax(grid.values[:, 1:]) if grid.shape[1] > 1 else 1)
    ax.set_xticks(range(grid.shape[1]), [str(c) for c in grid.columns])
    ax.set_yticks(range(grid.shape[0]), [str(i)[:10] for i in grid.index])
    ax.set_xlabel("Weeks since first visit")
    ax.set_title("Weekly retention by first-visit cohort")
    for (r, c), v in np.ndenumerate(grid.values):
        if not np.isnan(v):
            ax.text(c, r, f"{v:.0%}", ha="center", va="center", fontsize=7)
    fig.colorbar(im, ax=ax, label="Share of cohort active")
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)
    # Averages are weighted by cohort size and skip the first cohort, which covers only one day (Sun 1 Nov 2020)
    size = cohorts[cohorts["week_number"] == 0].set_index("cohort_week")["active_users"]
    def weighted(week):
        w = cohorts[(cohorts["week_number"] == week) & (cohorts["cohort_week"] != cohorts["cohort_week"].min())]
        return float(w["active_users"].sum() / size.loc[w["cohort_week"]].sum()) if len(w) else None
    return {
        "avg_week1_retention": weighted(1),
        "avg_week4_retention": weighted(4),
        "cohorts": int(grid.shape[0]),
    }


def main(data_dir: str, out_json: str) -> None:
    data, charts = Path(data_dir), Path("charts")
    charts.mkdir(exist_ok=True)
    results = {
        "funnel": funnel_chart(pd.read_csv(data / "funnel.csv"), charts / "funnel.png"),
        "device_comparison": device_comparison(pd.read_csv(data / "segments.csv")),
        "retention": cohort_heatmap(pd.read_csv(data / "cohorts.csv"), charts / "cohort_heatmap.png"),
    }
    seg = pd.read_csv(data / "segments.csv")
    results["top_segments_by_users"] = seg.nlargest(5, "users")[
        ["device_category", "first_medium", "users", "conversion_rate", "revenue_per_purchaser_usd"]].to_dict("records")
    Path(out_json).write_text(json.dumps(results, indent=2, default=str))
    print(json.dumps(results, indent=2, default=str))
    print(f"\nSaved charts to ./charts and numbers to {out_json} - copy them into the README.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", default="data")
    ap.add_argument("--output", default="results.json")
    a = ap.parse_args()
    main(a.data_dir, a.output)
