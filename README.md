# Battery Storage Market Screener
### Screening 192 U.S. Building × Market Combinations for BESS Investment Attractiveness

---

## Why This Project Exists

Winter Storm Uri (2021) knocked out power for millions of Texans for days. Electricity prices hit $9/kWh. The grid failed — not because the technology didn't exist, but because the economics of energy storage weren't well understood.

I work in the clean energy sector. I see commercial electricity bills that exceed $50,000/month. I see demand charges that could be cut significantly with the right battery system. I also see investors and operators who don't know where to start.

This project is my answer: a systematic, data-driven screen of 192 U.S. building × market combinations to identify where battery storage makes financial sense — and where it doesn't.

My belief: **the clean energy transition will be driven by economics, not idealism.** Green investments need to make money. This project tries to show that they can.

*The findings are in the Key Findings section below. Spoiler: California wins — but Texas has a different story worth telling.*

---

## Plain English (Start Here)

**What is a BESS?**  
A large rechargeable battery at a commercial building. Charges at night when electricity is cheap, discharges during peak hours to reduce demand charges.

**What is a Demand Charge?**  
A fee charged by utilities based on your single highest 15-minute usage each month — not total kWh consumed.

```
Example (PG&E B19S, California):
  Peak demand: 300 kW
  Demand charge: 300 × $37.37 = $11,766/month
  Battery cuts 55 kW → saves $2,157/month
```

**What this project found:**

| Market | Primary Strategy | Why |
|--------|-----------------|-----|
| California (PG&E) | **Demand charge reduction** (arbitrage is secondary) | $37.37/kW/month — 2-4× national average. Stable, predictable returns |
| Albuquerque NM | Demand charge reduction | $17.14/kW/month — 3rd highest in study |
| Texas (ERCOT) | Energy arbitrage + ancillary services | Low demand charge ($11/kW). Real-time pricing spreads up to $9/kWh in extreme weather. Ancillary services (regulation, responsive reserve) can account for 50%+ of project revenue — **but this revenue stream is not modeled here** (see Limitations) |

**Key insight:**  
California = stable, predictable returns driven by demand charges. Arbitrage is a secondary benefit, not the primary driver.  
Texas = high-potential but requires active energy trading expertise and ancillary services participation. Texas market value is likely **underestimated** in this model because ancillary service revenue is excluded from scoring.

---

## Output Charts

| Chart | Module | What it shows |
|-------|--------|---------------|
| `01_atb_cost_trajectory.png` | 1 | NREL ATB 2024 cost curve — where $280/kWh assumption sits |
| `01_load_profile_warehouse_3C.png` | 1 | Annual load profile, load duration curve, weekly patterns |
| `01_hourly_avg_warehouse_3C.png` | 1 | Daily load shape + optimal BESS charge/discharge windows |
| `01_building_comparison_3C.png` | 1 | PAR vs demand reduction potential — Warehouse/Office/Hospital |
| `02_building_ranking.png` | 2 | IRR and PAR ranking across all 16 building types |
| `02_par_heatmap.png` | 2 | PAR heatmap — 16 buildings × 12 climate zones |
| `03_seasonal_analysis.png` | 3 | Summer vs winter BESS strategy for LA warehouse |
| `04_market_screening.png` | 4 | **Final output** — Market tier classification, 8 cities |

### Final Output — Market Screening Results

![Market Screening Results](outputs/charts/04_market_screening.png)

---

## Project Structure

```
bess_market_analysis/
├── data/
│   ├── raw/                              # Source data (gitignored — too large)
│   │   ├── avgprice_annual.xlsx          # EIA state commercial electricity rates
│   │   └── openei_*.csv                  # OpenEI hourly load profiles
│   └── processed/
│       ├── market_screening_results.csv  # Module 2 output
│       └── market_screening_v2.csv       # Module 4 final scores
├── src/
│   ├── bess_calculator.py               # Core financial model (IRR/NPV/Payback)
│   └── data_loader.py                   # OpenEI + EIA data utilities
├── notebooks/
│   ├── 01_data_exploration.ipynb        # Load profiles, ATB cost trajectory
│   ├── 02_market_screening.ipynb        # PAR analysis, building ranking
│   └── 03_bess_sizing.ipynb             # Seasonal strategy analysis
├── module4_real_rates.py                # Market attractiveness scoring
├── outputs/
│   └── charts/                          # All 8 output figures
├── color_palette.md                     # Design system — reusable color codes
├── requirements.txt
└── README.md
```

---

## Data Sources

| Dataset | Source | What it provides | Free? |
|---------|--------|-----------------|-------|
| Commercial Reference Buildings | [OpenEI](https://openei.org/wiki/Commercial_Reference_Buildings) | 8,760-hr load profiles, 16 building types × 16 climate zones | Yes |
| Utility Rate Database | [OpenEI URDB](https://openei.org/wiki/Utility_Rate_Database) | Real demand charge rates by utility | Yes |
| State Electricity Prices | [EIA](https://www.eia.gov/electricity/data/state/) | Commercial energy rates by state (cents/kWh) | Yes |
| BESS Cost Benchmark | [NREL ATB 2024](https://atb.nrel.gov/electricity/2024/commercial_battery_storage) | Installed cost reference for C&I BESS | Yes |
| Battery Pack Prices | [BloombergNEF 2025 Survey](https://about.bnef.com) | US average turnkey system cost ($236/kWh in 2024) | Summary only |

---

## Key Formulas & Concepts

### Peak-to-Average Ratio (PAR)
```
PAR = Peak Demand (kW) / Average Demand (kW)

PAR < 1.5   → flat load, limited BESS opportunity
PAR 1.5-2.5 → moderate peaks, worth analyzing
PAR > 2.5   → spiky load, strong BESS case
```

### Demand Charge Savings
```
Monthly Savings = Demand Reduction (kW) × Demand Rate ($/kW/month)
Annual Savings  = Monthly Savings × 12 × (1 + escalation)^year
```

### Simple Payback
```
Payback (years) = Net Installed Cost ($) / Annual Savings ($/yr)
Industry benchmark: 2-5 years is considered good for C&I BESS
```

### IRR (Internal Rate of Return)
```
0 = -Net Cost + sum[ Cash Flow_t / (1 + IRR)^t ]  for t = 1 to 10
IRR > cost of capital → project makes financial sense
```

### Market Attractiveness Score (Module 4)
```
Score (0-10) = 0.60 × Demand Charge Score
             + 0.30 × PAR Score
             + 0.10 × Arbitrage Spread Score

Each sub-score is min-max normalized across all 192 combinations.
```

**Tier classification:**
- Tier 1 — Priority Market: Score >= 7
- Tier 2 — Emerging Market: Score 3-7
- Tier 3 — Arbitrage Market: Score < 3

---

## Assumptions vs Real Data

| Parameter | Type | Source / Note |
|-----------|------|---------------|
| Demand charge rates ($/kW/month) | Real data | Utility tariff sheets (PG&E, FPL, CenterPoint, APS, etc.) |
| Energy rates (cents/kWh) | Real data | EIA 2020 State Electricity Profiles |
| Building load profiles (PAR) | Real data | OpenEI Commercial Reference Buildings |
| BESS installed cost ($280/kWh) | Estimate | NREL ATB 2024 + BNEF 2025 US average ($236/kWh) |
| Demand reduction % | Simplified proxy | Formula: 5% + (PAR-1) × 8%, capped at 30%. **Not an optimized dispatch result** — actual reduction depends on battery size, dispatch strategy, and load shape, not PAR alone |
| Arbitrage spread | Estimate | 30% of avg energy rate. Real spreads vary significantly by market and season |
| Federal ITC (30%) | Real | IRA Act, applicable through 2032 |
| SGIP rebate ($200/kWh) | Real (CA only) | Excluded from cross-market scoring to avoid distortion |
| Texas ancillary services | **Not modeled** | Regulation, responsive reserve, and non-spin revenue excluded. This causes Texas attractiveness score to be **understated** |
| O&M cost (1.5%/yr) | Estimate | Industry standard range: 1-2% |
| Electricity escalation (3.5%/yr) | Estimate | Based on EIA historical average |

---

## Key Findings

1. **California dominates on demand charges** — PG&E's $37.37/kW is 2-4× the national average. Arbitrage is a secondary benefit in California, not the primary driver.

2. **PAR determines building-level opportunity** — Within any market, high-PAR buildings (SecondarySchool PAR=3.4, Warehouse PAR=2.9) benefit more than flat-load buildings (Hospital PAR=1.4).

3. **Texas requires a different strategy** — ERCOT real-time pricing creates arbitrage opportunities and ancillary services revenue that are not captured in this model. Texas market value is likely underestimated. Not a "install and forget" market — requires active trading expertise.

4. **Baltimore and Seattle are poor BESS markets** — Demand charges of $3.69/kW and $1.69/kW make demand charge reduction economics very weak.

5. **BESS costs are falling fast** — US turnkey costs fell from ~$380/kWh (2022) to $236/kWh (2024) per BNEF. Projects modeled at $280/kWh are conservative.

---

## Limitations

- Demand reduction is a **simplified proxy** (PAR-based formula), not an optimized dispatch simulation
- Texas ERCOT ancillary services revenue is **not included** — Texas attractiveness is understated
- IRR figures in Module 2 use reference building archetypes, not real facility data — for relative comparison only
- Module 4 scores are qualitative screening tools, not financial projections
- Does not model interconnection costs, fire permits, or electrical upgrade costs
- SGIP excluded from cross-market comparison (CA-only subsidy would distort results)

---

## Quick Start

```bash
git clone https://github.com/HappyPigSummer/bess_market_analysis.git
cd bess_market_analysis
pip install -r requirements.txt

# Run notebooks in order
jupyter notebook notebooks/

# Or run Module 4 directly
python3 module4_real_rates.py
```

---

## Disclaimer

> This project is for educational and research purposes only.  
> All data sourced from public datasets (OpenEI, EIA, NREL, BloombergNEF public summaries).  
> No proprietary or client-specific data was used.  
> Market attractiveness scores are relative indicators only and do not constitute  
> investment advice or financial projections.  
> Actual project returns depend on real building consumption data, site conditions,  
> local contractor quotes, and project-specific financing.

---

*Built as a Python data analysis learning project.*  
*Stack: pandas, matplotlib, seaborn, numpy, scipy, SQLite.*  
*Built as a self-directed research project, applying skills from Trine University graduate coursework in Data Mining and Data Science (IS 5113, IS 5213).*  
*All analysis and findings are the author's own independent work.*  
*Built with assistance from AI tools.*
