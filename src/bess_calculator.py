"""
bess_calculator.py
------------------
Core BESS financial model — Python port of the HTML ROI calculator.

Usage:
    from src.bess_calculator import BESSCalculator

    calc = BESSCalculator(
        capacity_kwh=400,
        power_kw=150,
        cost_per_kwh=280,
        demand_reduction_kw=55,
        daily_arb_kwh=320,
    )
    print(calc.summary())
"""

import numpy as np
from dataclasses import dataclass, field
from typing import Optional


# ── Default rate constants (PG&E B19S + Ava Community Energy, Dec 2025) ──────
DEFAULT_RATES = {
    "nc_demand":    37.37,   # $/kW/month  — non-coincident max demand
    "pk_demand":     6.40,   # $/kW/month  — coincident peak demand (PGE+Ava)
    "peak_kwh":      0.3436, # $/kWh       — blended peak energy rate
    "offpeak_kwh":   0.2281, # $/kWh       — blended off-peak energy rate
    "spread":        0.1155, # $/kWh       — arbitrage spread (peak - offpeak)
    "dr_revenue_mw": 60_000, # $/MW-yr     — Capacity Bidding Program
    "sgip_per_kwh":  200,    # $/kWh       — SGIP large-scale storage rebate
    "itc_pct":       0.30,   # 30%         — federal ITC (IRA, through 2032)
    "om_pct":        0.015,  # 1.5%/yr     — O&M as % of gross installed cost
}


@dataclass
class BESSCalculator:
    """
    Financial model for a C&I BESS installation.

    Parameters
    ----------
    capacity_kwh : float
        Usable battery capacity in kWh.
    power_kw : float
        Rated discharge power in kW.
    cost_per_kwh : float
        Installed cost in $/kWh (all-in: equipment + labor).
    efficiency : float
        Round-trip efficiency (0–1). Default 0.92.
    demand_reduction_kw : float
        Expected monthly peak demand reduction in kW.
    daily_arb_kwh : float
        kWh cycled for arbitrage per day.
    esc_rate : float
        Annual electricity price escalation (0–1). Default 0.035.
    discount_rate : float
        NPV discount rate (0–1). Default 0.05.
    years : int
        Analysis horizon in years. Default 10.
    sgip : bool
        Apply SGIP rebate. Default True.
    itc : bool
        Apply federal ITC. Default True.
    dr : bool
        Participate in demand response (CBP). Default False.
    option_s : bool
        Switch to PG&E Option S rate. Default False.
    rates : dict
        Override any default rate constants.
    """

    capacity_kwh:        float
    power_kw:            float
    cost_per_kwh:        float
    demand_reduction_kw: float
    daily_arb_kwh:       float
    efficiency:          float = 0.92
    esc_rate:            float = 0.035
    discount_rate:       float = 0.05
    years:               int   = 10
    sgip:                bool  = True
    itc:                 bool  = True
    dr:                  bool  = False
    option_s:            bool  = False
    rates:               dict  = field(default_factory=dict)

    def __post_init__(self):
        self._r = {**DEFAULT_RATES, **self.rates}

    # ── Cost ──────────────────────────────────────────────────────────────────

    @property
    def gross_cost(self) -> float:
        """Total installed cost before incentives."""
        return self.capacity_kwh * self.cost_per_kwh

    @property
    def sgip_rebate(self) -> float:
        """SGIP rebate amount (capped at 90% of gross cost)."""
        if not self.sgip:
            return 0.0
        return min(self.capacity_kwh * self._r["sgip_per_kwh"], self.gross_cost * 0.9)

    @property
    def itc_amount(self) -> float:
        """Federal ITC. Base = gross_cost - SGIP when both active."""
        if not self.itc:
            return 0.0
        base = self.gross_cost - self.sgip_rebate if self.sgip else self.gross_cost
        return max(0, base * self._r["itc_pct"])

    @property
    def net_cost(self) -> float:
        """Net installed cost after all incentives."""
        return max(0, self.gross_cost - self.sgip_rebate - self.itc_amount)

    @property
    def annual_om(self) -> float:
        """Annual O&M cost."""
        return self.gross_cost * self._r["om_pct"]

    # ── Monthly Revenue ───────────────────────────────────────────────────────

    @property
    def monthly_demand_savings(self) -> float:
        """Demand charge savings: NC + coincident peak."""
        nc = self.demand_reduction_kw * self._r["nc_demand"]
        pk = self.demand_reduction_kw * self._r["pk_demand"]
        option_s_bonus = (nc + pk) * 0.10 if self.option_s else 0.0
        return nc + pk + option_s_bonus

    @property
    def monthly_arbitrage(self) -> float:
        """Peak-valley arbitrage revenue."""
        return self.daily_arb_kwh * self.efficiency * self._r["spread"] * 30

    @property
    def monthly_dr(self) -> float:
        """Demand response (CBP) monthly revenue."""
        if not self.dr:
            return 0.0
        return (self.power_kw / 1000) * self._r["dr_revenue_mw"] / 12

    @property
    def monthly_total(self) -> float:
        return self.monthly_demand_savings + self.monthly_arbitrage + self.monthly_dr

    @property
    def annual_revenue_y1(self) -> float:
        return self.monthly_total * 12

    # ── Cash Flow ─────────────────────────────────────────────────────────────

    def annual_net_cashflow(self, year: int) -> float:
        """
        Net cash flow for a given year (1-indexed).
        Year 0 = -net_cost (handled separately).
        """
        escalation = (1 + self.esc_rate) ** (year - 1)
        return self.annual_revenue_y1 * escalation - self.annual_om

    def cashflows(self) -> np.ndarray:
        """Full cash flow array: [year0, year1, ..., yearN]."""
        cf = [-self.net_cost]
        for y in range(1, self.years + 1):
            cf.append(self.annual_net_cashflow(y))
        return np.array(cf)

    # ── Financial Metrics ─────────────────────────────────────────────────────

    @property
    def payback_years(self) -> float:
        """Simple payback period in years."""
        if self.annual_revenue_y1 <= self.annual_om:
            return float("inf")
        return self.net_cost / (self.annual_revenue_y1 - self.annual_om)

    @property
    def npv(self) -> float:
        """Net present value over `years` at `discount_rate`."""
        cf = self.cashflows()
        return float(np.npv(self.discount_rate, cf)) if hasattr(np, "npv") else self._npv(cf)

    def _npv(self, cf: np.ndarray) -> float:
        return sum(v / (1 + self.discount_rate) ** t for t, v in enumerate(cf))

    @property
    def irr(self) -> float:
        """Internal rate of return (bisection method, robust for C&I profiles)."""
        cf = self.cashflows()
        lo, hi = 0.001, 10.0
        for _ in range(80):
            mid = (lo + hi) / 2
            npv_mid = sum(v / (1 + mid) ** t for t, v in enumerate(cf))
            if npv_mid > 0:
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2

    @property
    def cumulative_savings_10yr(self) -> float:
        return sum(self.annual_net_cashflow(y) for y in range(1, self.years + 1))

    # ── Revenue Breakdown ─────────────────────────────────────────────────────

    def revenue_breakdown(self) -> dict:
        total = self.monthly_total
        return {
            "demand_savings_monthly": round(self.monthly_demand_savings, 2),
            "arbitrage_monthly":      round(self.monthly_arbitrage, 2),
            "dr_monthly":             round(self.monthly_dr, 2),
            "total_monthly":          round(total, 2),
            "demand_pct":  round(self.monthly_demand_savings / total * 100, 1) if total else 0,
            "arbitrage_pct": round(self.monthly_arbitrage / total * 100, 1) if total else 0,
            "dr_pct":      round(self.monthly_dr / total * 100, 1) if total else 0,
        }

    # ── Summary ───────────────────────────────────────────────────────────────

    def summary(self) -> dict:
        return {
            # Costs
            "gross_cost":            round(self.gross_cost),
            "sgip_rebate":           round(self.sgip_rebate),
            "itc_amount":            round(self.itc_amount),
            "net_cost":              round(self.net_cost),
            "annual_om":             round(self.annual_om),
            # Revenue
            "monthly_total":         round(self.monthly_total),
            "annual_revenue_y1":     round(self.annual_revenue_y1),
            # Financial
            "payback_years":         round(self.payback_years, 2),
            "npv_10yr":              round(self._npv(self.cashflows())),
            "irr_pct":               round(self.irr * 100, 1),
            "cumulative_savings":    round(self.cumulative_savings_10yr),
            # Breakdown
            **self.revenue_breakdown(),
        }

    def __repr__(self):
        s = self.summary()
        return (
            f"BESSCalculator({self.capacity_kwh}kWh / {self.power_kw}kW)\n"
            f"  Net cost:    ${s['net_cost']:,}\n"
            f"  Monthly rev: ${s['monthly_total']:,}\n"
            f"  Payback:     {s['payback_years']} yr\n"
            f"  IRR:         {s['irr_pct']}%\n"
            f"  NPV (10yr):  ${s['npv_10yr']:,}"
        )


# ── Batch Analysis ────────────────────────────────────────────────────────────

def screen_portfolio(scenarios: list[dict]) -> "pd.DataFrame":
    """
    Run BESSCalculator across a list of scenario dicts.
    Returns a DataFrame with one row per scenario + all financial metrics.

    Example
    -------
    scenarios = [
        {"label": "Warehouse CZ3", "capacity_kwh": 400, "power_kw": 150,
         "cost_per_kwh": 280, "demand_reduction_kw": 55, "daily_arb_kwh": 320},
        ...
    ]
    df = screen_portfolio(scenarios)
    """
    import pandas as pd

    rows = []
    for s in scenarios:
        label = s.pop("label", f"Scenario {len(rows)+1}")
        calc = BESSCalculator(**s)
        row = {"label": label, **calc.summary()}
        rows.append(row)
        s["label"] = label  # restore for caller
    return pd.DataFrame(rows).set_index("label")


if __name__ == "__main__":
    # Quick self-test matching the HTML model defaults
    calc = BESSCalculator(
        capacity_kwh=400,
        power_kw=150,
        cost_per_kwh=280,
        demand_reduction_kw=55,
        daily_arb_kwh=320,
        sgip=True,
        itc=True,
        dr=False,
    )
    print(calc)
