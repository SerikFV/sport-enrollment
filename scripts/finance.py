"""Scenario assumptions in KZT. No values are actual expenditure."""
import json

HOURLY_VALUE = 3000
WEEKS_PER_YEAR = 36
HOURS_SAVED_PER_WEEK = 5
IMPLEMENTATION = 180_000
MONTHLY_OPERATION = 5_000


def forecast(cost_multiplier=1.0, benefit_multiplier=1.0):
    cumulative_cost = 0
    cumulative_benefit = 0
    rows = []
    for year in range(1, 4):
        cost = round(cost_multiplier * (12 * MONTHLY_OPERATION + (IMPLEMENTATION if year == 1 else 0)))
        benefit = round(benefit_multiplier * HOURLY_VALUE * WEEKS_PER_YEAR * HOURS_SAVED_PER_WEEK)
        cumulative_cost += cost
        cumulative_benefit += benefit
        rows.append({"year": year, "annual_cost": cost, "annual_benefit": benefit,
                     "cumulative_tco": cumulative_cost, "cumulative_net": cumulative_benefit - cumulative_cost,
                     "cumulative_roi_pct": round(100 * (cumulative_benefit - cumulative_cost) / cumulative_cost, 2)})
    return rows


if __name__ == "__main__":
    print(json.dumps({"currency": "KZT", "basis": "assumption",
                      "base": forecast(), "cost_plus_30_pct": forecast(1.3),
                      "benefit_minus_50_pct": forecast(benefit_multiplier=0.5)}, indent=2))


def monthly_plan():
    return [{"month": n, "planned_kzt": MONTHLY_OPERATION + (IMPLEMENTATION if n == 1 else 0)}
            for n in range(1, 13)]
