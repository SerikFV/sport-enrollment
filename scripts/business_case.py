"""Three-year decision scenarios; all monetary inputs are planning assumptions."""
import json

from finance import HOURLY_VALUE, HOURS_SAVED_PER_WEEK, IMPLEMENTATION, MONTHLY_OPERATION, WEEKS_PER_YEAR

DISCOUNT = 0.12
WEEKLY_VALUE = HOURLY_VALUE * HOURS_SAVED_PER_WEEK
BENEFIT = WEEKLY_VALUE * WEEKS_PER_YEAR
OPTIONS = {
    "status_quo": (0, 0, 0),
    "buy": (300_000, 180_000, 450_000),
    "build": (IMPLEMENTATION, MONTHLY_OPERATION * 12, BENEFIT),
    "shared_system": (140_000, 110_000, 360_000),
}


def scenario(initial, recurring, benefit):
    tco = initial + 3 * recurring
    net_annual = benefit - recurring
    return {
        "initial": initial, "annual_operation": recurring, "annual_benefit": benefit, "tco": tco,
        "roi_pct": round(100 * (3 * benefit - tco) / tco, 2) if tco else None,
        "npv": round(-initial + sum(net_annual / (1 + DISCOUNT) ** period for period in range(1, 4)), 2),
        "payback_months": round(12 * initial / net_annual, 2) if net_annual > 0 else None,
    }


def model():
    return {
        "basis": "planning_assumptions_not_actuals", "currency": "KZT", "discount_rate": DISCOUNT,
        "weekly_delay_loss": WEEKLY_VALUE, "monthly_opex": MONTHLY_OPERATION,
        "options": {key: scenario(*inputs) for key, inputs in OPTIONS.items()},
        "sensitivity": {
            "cost_plus_30_pct": scenario(round(IMPLEMENTATION * 1.3), round(MONTHLY_OPERATION * 12 * 1.3), BENEFIT),
            "benefit_minus_50_pct": scenario(IMPLEMENTATION, MONTHLY_OPERATION * 12, round(BENEFIT / 2)),
        },
    }


if __name__ == "__main__":
    print(json.dumps(model(), indent=2))
