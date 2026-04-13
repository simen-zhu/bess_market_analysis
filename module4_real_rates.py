"""
Module 4 — BESS Market Attractiveness Screening
Project: bess_market_analysis

Scoring: 60% demand charge + 30% PAR + 10% arbitrage spread
Colors:  Priority #2f5ea0 | Emerging #4b9c78 | Arbitrage #addfcc
Tiers:   Score >= 7 -> Priority | >= 3 -> Emerging | < 3 -> Arbitrage

Run:  python3 module4_real_rates.py
Out:  outputs/charts/04_market_screening.png
"""

import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import seaborn as sns
import numpy as np
import os

os.makedirs('outputs/charts', exist_ok=True)
os.makedirs('data/processed', exist_ok=True)

EIA_PATH     = 'data/raw/avgprice_annual.xlsx'
INPUT_CSV    = 'data/processed/market_screening_results.csv'
OUTPUT_CSV   = 'data/processed/market_screening_v2.csv'
OUTPUT_CHART = 'outputs/charts/04_market_screening.png'

DEMAND_CHARGES = {
    '1A': 9.11,  '2A': 11.0,  '2B': 10.01, '3A': 9.57,
    '3B': 37.37, '3C': 37.37, '4A': 3.69,  '4B': 17.14,
    '4C': 1.69,  '5A': 6.67,  '6A': 11.75, '6B': 6.24,
}
ZONE_STATE = {
    '1A':'FL','2A':'TX','2B':'AZ','3A':'GA',
    '3B':'CA','3C':'CA','4A':'MD','4B':'NM',
    '4C':'WA','5A':'IL','6A':'MN','6B':'MT'
}
ZONE_CITY = {
    '1A':'Miami FL',      '2A':'Houston TX',     '2B':'Phoenix AZ',
    '3A':'Atlanta GA',    '3B':'Los Angeles CA',  '3C':'San Francisco CA',
    '4A':'Baltimore MD',  '4B':'Albuquerque NM',  '4C':'Seattle WA',
    '5A':'Chicago IL',    '6A':'Minneapolis MN',  '6B':'Helena MT'
}

TIER_COLORS = {
    'Priority':  '#2f5ea0',
    'Emerging':  '#4b9c78',
    'Arbitrage': '#addfcc',
}
TIER_TEXT = {
    'Priority':  'white',
    'Emerging':  'white',
    'Arbitrage': '#2c3e50',
}

def get_tier(s):
    if s >= 7:   return 'Priority'
    elif s >= 3: return 'Emerging'
    else:        return 'Arbitrage'

BUILDING_GROUPS = {
    'Office':      ['LargeOffice','MediumOffice','SmallOffice'],
    'Education':   ['SecondarySchool','PrimarySchool'],
    'Healthcare':  ['Hospital','OutpatientHealthcare'],
    'Retail':      ['RetailStandalone','RetailStripmall','SuperMarket'],
    'Hospitality': ['LargeHotel','SmallHotel','FullServiceRestaurant','QuickServiceRestaurant'],
    'Industrial':  ['Warehouse'],
    'Residential': ['MidriseApartment'],
}
BUILDING_ORDER = []
for grp, bldgs in BUILDING_GROUPS.items():
    BUILDING_ORDER.extend(bldgs)

# Load data
df_eia = pd.read_excel(EIA_PATH, sheet_name=0, header=1)
df_eia.columns = ['year','state','sector','residential','commercial',
                  'industrial','transportation','other','total']
df_eia = (df_eia[df_eia['year']==2020][['state','commercial']]
          .drop_duplicates('state')
          .set_index('state')['commercial']
          .to_dict())

df = pd.read_csv(INPUT_CSV)

def normalize(series, low=0, high=10):
    mn, mx = series.min(), series.max()
    if mx == mn:
        return pd.Series([5.0]*len(series), index=series.index)
    return (series - mn)/(mx - mn)*(high - low) + low

rows = []
for _, row in df.iterrows():
    zone  = row['climate_zone']
    state = ZONE_STATE[zone]
    rows.append({
        'building':    row['building'],
        'climate_zone': zone,
        'city':        ZONE_CITY[zone],
        'state':       state,
        'par':         float(row['par']),
        'demand_rate': DEMAND_CHARGES[zone],
        'energy_rate': df_eia.get(state, 10.0),
        'arb_spread':  df_eia.get(state, 10.0) * 0.30,
        'irr_v1':      row['irr_pct'],
    })

df2 = pd.DataFrame(rows)
df2['score_demand'] = normalize(df2['demand_rate'])
df2['score_par']    = normalize(df2['par'])
df2['score_arb']    = normalize(df2['arb_spread'])
df2['score'] = (
    df2['score_demand']*0.60 +
    df2['score_par']   *0.30 +
    df2['score_arb']   *0.10
).round(1)

df2.to_csv(OUTPUT_CSV, index=False)
print(f"Saved {len(df2)} rows -> {OUTPUT_CSV}")

by_city = df2.groupby('climate_zone').agg(
    city=('city','first'),
    demand_rate=('demand_rate','first'),
    avg_score=('score','mean'),
).round(1).sort_values('avg_score', ascending=False)
print("\n=== Score by city ===")
print(by_city.to_string())

# Pivot for heatmap
pivot = df2.pivot_table(
    index='building', columns='climate_zone',
    values='score', aggfunc='mean'
).round(1)
ordered = [b for b in BUILDING_ORDER if b in pivot.index]
pivot   = pivot.loc[ordered]
pivot.columns = [ZONE_CITY[c] for c in pivot.columns]

# Chart data
top8_zones = by_city.head(8).sort_values('avg_score', ascending=True).index.tolist()
city_data  = df2[df2['climate_zone'].isin(top8_zones)].groupby('climate_zone').agg(
    total_score=('score','mean'),
).loc[top8_zones]
city_labels = [ZONE_CITY[z] for z in top8_zones]
y = np.arange(len(top8_zones))
h = 0.55

# Figure
fig = plt.figure(figsize=(22, 11))
fig.patch.set_facecolor('#f8f9fa')
ax1 = fig.add_axes([0.08, 0.12, 0.50, 0.75])
ax2 = fig.add_axes([0.63, 0.10, 0.32, 0.75])

# Heatmap
sns.heatmap(pivot, annot=True, fmt='.1f', cmap='Greens',
            vmin=0, vmax=10, ax=ax1,
            cbar_kws={'label':'Score (0-10)', 'shrink':0.7},
            linewidths=0.8, linecolor='white',
            annot_kws={'size':9, 'weight':'bold'})

for i, bldg in enumerate(pivot.index):
    for j, col in enumerate(pivot.columns):
        if pivot.loc[bldg, col] >= 7.0:
            ax1.add_patch(plt.Rectangle(
                (j, i), 1, 1, fill=False, edgecolor='#1b5e20', lw=2.5))

cum = 0
for grp, bldgs in BUILDING_GROUPS.items():
    cnt = sum(1 for b in bldgs if b in pivot.index)
    if cnt == 0: continue
    cum += cnt
    if cum < len(pivot):
        ax1.axhline(cum, color='#888', lw=1.5, ls='--', alpha=0.6)

ax1.set_title('BESS Market Attractiveness — Tier Classification\n'
              'Green border = Score >= 7 (Priority)  |  Buildings grouped by type',
              fontsize=12, fontweight='bold', pad=12)
ax1.set_xlabel('City', fontsize=10)
ax1.set_ylabel('')
ax1.tick_params(axis='x', rotation=35, labelsize=8.5)
ax1.tick_params(axis='y', rotation=0, labelsize=8.5)

# Bar chart
bar_colors = [TIER_COLORS[get_tier(city_data.loc[z,'total_score'])] for z in top8_zones]
ax2.barh(y, city_data['total_score'], h,
         color=bar_colors, edgecolor='#ccc', linewidth=0.5)

# Demand rate label inside bar
for i, zone in enumerate(top8_zones):
    tier = get_tier(city_data.loc[zone,'total_score'])
    ax2.text(0.15, i,
             f"${DEMAND_CHARGES[zone]}/kW·mo",
             va='center', ha='left', fontsize=8.5,
             color=TIER_TEXT[tier], fontweight='bold')

# Tier label to the right of bar
for i, zone in enumerate(top8_zones):
    tier  = get_tier(city_data.loc[zone,'total_score'])
    score = city_data.loc[zone,'total_score']
    label_color = '#2c3e50' if tier == 'Arbitrage' else TIER_COLORS[tier]
    ax2.text(score + 0.2, i,
             f"{tier} Market",
             va='center', ha='left', fontsize=10, fontweight='bold',
             color=label_color)

# TX ERCOT annotation
if '2A' in top8_zones:
    tx_idx = top8_zones.index('2A')
    ax2.annotate(
        '+ ERCOT real-time pricing:\n  up to $9/kWh in extreme weather\n  + ancillary services revenue',
        xy=(city_data.loc['2A','total_score']+0.1, tx_idx),
        xytext=(4.5, tx_idx+1.4),
        fontsize=8.5, color='#b45309', fontweight='bold',
        arrowprops=dict(arrowstyle='->', color='#b45309', lw=1.5),
        bbox=dict(boxstyle='round,pad=0.3', facecolor='#fef9c3',
                  edgecolor='#b45309', alpha=0.95))

# Legend
legend_patches = [
    mpatches.Patch(color='#2f5ea0', label='Tier 1 — Priority Market (demand charge driven)'),
    mpatches.Patch(color='#4b9c78', label='Tier 2 — Emerging Market'),
    mpatches.Patch(color='#addfcc', label='Tier 3 — Arbitrage Market (real-time pricing)'),
]
ax2.legend(handles=legend_patches, fontsize=9, loc='lower right',
           framealpha=0.9, edgecolor='#ccc')

ax2.set_yticks(y)
ax2.set_yticklabels(city_labels, fontsize=10.5)
ax2.set_xlabel('Attractiveness Score', fontsize=11)
ax2.set_title('Top 8 Cities — Market Tier', fontsize=12, fontweight='bold', pad=12)
ax2.set_xlim(0, 12)
ax2.set_facecolor('#f8f9fa')
ax2.grid(axis='x', alpha=0.25, color='#ccc')
ax2.spines['top'].set_visible(False)
ax2.spines['right'].set_visible(False)
ax2.spines['left'].set_visible(False)

# Titles + footnote
fig.text(0.5, 0.97,
         'Module 4: BESS Market Attractiveness Screening',
         ha='center', fontsize=15, fontweight='bold')
fig.text(0.5, 0.935,
         'Relative scores for market prioritization — not a financial model  |  '
         'Actual returns depend on building size, contractor quotes, and site conditions.',
         ha='center', fontsize=9.5, color='#c62828', style='italic')
fig.text(0.5, -0.018,
         'What is $37.37/kW per month?  Demand Charge (PG&E B19S): billed on your '
         'single highest 15-min usage each month.  '
         'Example: 300 kW peak x $37.37 = $11,766/mo — cutting 55 kW saves $2,157/mo.  '
         'Source: PG&E Schedule B19S tariff. US avg ~$10-15/kW/mo. CA is 2-4x higher.',
         ha='center', fontsize=8.5, color='#666', style='italic')

plt.savefig(OUTPUT_CHART, dpi=150, bbox_inches='tight', facecolor='#f8f9fa')
plt.close()
print(f"\nChart saved -> {OUTPUT_CHART}")
