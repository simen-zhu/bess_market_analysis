"""
Module 3 — Seasonal BESS Strategy Analysis
Project: bess_market_analysis
Building: Warehouse 3B (Los Angeles, CA)
Data source: NREL Commercial Reference Buildings

Key question:
  Does the optimal BESS charge/discharge strategy differ between summer and winter?
  Does PG&E's peak window (4pm-9pm) align equally well in both seasons?

Run:
  python3 module3_seasonal_analysis.py

Output:
  outputs/charts/03_seasonal_analysis.png
"""

import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
import os

# ── Config ────────────────────────────────────────────────────
DATA_PATH   = 'data/raw/Warehouse_3B.csv'
OUTPUT_PATH = 'outputs/charts/03_seasonal_analysis.png'

PGE_PEAK_START = 16   # 4pm
PGE_PEAK_END   = 21   # 9pm (exclusive)

NC_RATE  = 37.37   # $/kW/month  non-coincident demand charge
COI_RATE =  6.40   # $/kW/month  coincident (peak) demand charge

os.makedirs('outputs/charts', exist_ok=True)

# ── Load & parse ──────────────────────────────────────────────
df = pd.read_csv(DATA_PATH)
df.columns = [
    'datetime', 'total_kw', 'fans_kw', 'cooling_kw', 'heating_kw',
    'lights_kw', 'equip_kw', 'gas_kw', 'heating_gas_kw',
    'monthly_elec', 'monthly_gas'
]
df['datetime'] = df['datetime'].str.strip()
df['month']    = df['datetime'].apply(lambda x: int(x[:2]))
df['hour']     = df['datetime'].apply(
    lambda x: int(x[7:9])
).apply(lambda h: 0 if h == 24 else h)

def get_season(m):
    if m in [6, 7, 8, 9]:  return 'Summer'
    if m in [12, 1, 2]:    return 'Winter'
    if m in [3, 4, 5]:     return 'Spring'
    return 'Fall'

df['season'] = df['month'].apply(get_season)

# ── Hourly averages by season ─────────────────────────────────
hourly = df.groupby(['season', 'hour'])['total_kw'].mean().reset_index()

def season_stats(s):
    sub      = hourly[hourly['season'] == s].sort_values('hour')
    peak_kw  = sub[sub['hour'].between(PGE_PEAK_START, PGE_PEAK_END - 1)]['total_kw'].mean()
    offpk_kw = sub[~sub['hour'].between(PGE_PEAK_START, PGE_PEAK_END - 1)]['total_kw'].mean()
    max_kw   = sub['total_kw'].max()
    max_hr   = sub.loc[sub['total_kw'].idxmax(), 'hour']
    min_kw   = sub['total_kw'].min()
    min_hr   = sub.loc[sub['total_kw'].idxmin(), 'hour']
    charge_kw = sub[sub['hour'].between(0, 6)]['total_kw'].mean()
    return dict(peak_kw=peak_kw, offpk_kw=offpk_kw,
                max_kw=max_kw, max_hr=max_hr,
                min_kw=min_kw, min_hr=min_hr,
                charge_kw=charge_kw)

stats = {s: season_stats(s) for s in ['Summer', 'Winter']}

# ── Print summary ─────────────────────────────────────────────
print("=" * 60)
print("Seasonal BESS Analysis — Warehouse 3B (Los Angeles CA)")
print("=" * 60)
for s, st in stats.items():
    print(f"\n{s}:")
    print(f"  Actual daily peak:           {st['max_kw']:.1f} kW @ {st['max_hr']}:00")
    print(f"  Avg load during PG&E peak:   {st['peak_kw']:.1f} kW  (4pm-9pm)")
    print(f"  Avg load outside PG&E peak:  {st['offpk_kw']:.1f} kW")
    print(f"  Min load (charge window):    {st['min_kw']:.1f} kW @ {st['min_hr']}:00")
    print(f"  Overnight avg (0am-6am):     {st['charge_kw']:.1f} kW")
    coincident_saving = st['peak_kw'] * 0.3 * COI_RATE
    print(f"  Est. coincident demand saving (30% cut): ${coincident_saving:.0f}/mo")

print(f"\nKey insight:")
su, wi = stats['Summer'], stats['Winter']
print(f"  Summer PG&E-peak load ({su['peak_kw']:.0f} kW) is "
      f"{(1 - su['peak_kw']/wi['peak_kw'])*100:.0f}% LOWER than winter ({wi['peak_kw']:.0f} kW)")
print(f"  => PG&E peak window aligns poorly with warehouse load in summer")
print(f"  => Winter yields better coincident demand charge savings")

# ── Plot ──────────────────────────────────────────────────────
fig, axes = plt.subplots(2, 2, figsize=(20, 14))
fig.patch.set_facecolor('#f8f9fa')

season_cfg = {
    'Summer': {'color': '#e53935', 'ax': axes[0, 0]},
    'Winter': {'color': '#1565c0', 'ax': axes[0, 1]},
}

# Chart 1 & 2: Individual season load curves
for s, cfg in season_cfg.items():
    ax = cfg['ax']
    c  = cfg['color']
    st = stats[s]
    sub = hourly[hourly['season'] == s].sort_values('hour')
    hrs = sub['hour'].values
    kws = sub['total_kw'].values

    ax.fill_between(hrs, kws, alpha=0.15, color=c)
    ax.plot(hrs, kws, color=c, lw=2.5, label=f'{s} avg load', zorder=4)

    # PG&E peak shading
    ax.axvspan(PGE_PEAK_START, PGE_PEAK_END, color='#f59e0b',
               alpha=0.18, label='PG&E Peak (4pm-9pm)')

    # Business hours shading
    ax.axvspan(7, PGE_PEAK_START, color='#90caf9',
               alpha=0.10, label='Business hours (7am-4pm)')

    # Actual peak marker
    ax.scatter([st['max_hr']], [st['max_kw']], s=120, color=c, zorder=5)
    offset_x = 1.2 if st['max_hr'] < 18 else -6
    ax.annotate(
        f"Actual peak\n{st['max_kw']:.0f} kW @ {st['max_hr']}:00",
        xy=(st['max_hr'], st['max_kw']),
        xytext=(st['max_hr'] + offset_x, st['max_kw'] - 7),
        fontsize=9.5, fontweight='bold', color=c,
        arrowprops=dict(arrowstyle='->', color=c, lw=1.4),
        bbox=dict(boxstyle='round,pad=0.3', facecolor='white', edgecolor=c, alpha=0.9)
    )

    # Min during PG&E peak
    peak_sub = sub[sub['hour'].between(PGE_PEAK_START, PGE_PEAK_END - 1)]
    min_pk_kw = peak_sub['total_kw'].min()
    min_pk_hr = peak_sub.loc[peak_sub['total_kw'].idxmin(), 'hour']
    ax.scatter([min_pk_hr], [min_pk_kw], s=100, color='#f59e0b', zorder=5, marker='v')
    ax.annotate(
        f"During PG&E peak\n{min_pk_kw:.0f} kW @ {min_pk_hr}:00",
        xy=(min_pk_hr, min_pk_kw),
        xytext=(min_pk_hr - 5, min_pk_kw + 8),
        fontsize=9, fontweight='bold', color='#b45309',
        arrowprops=dict(arrowstyle='->', color='#b45309', lw=1.2),
        bbox=dict(boxstyle='round,pad=0.3', facecolor='#fffbeb', edgecolor='#f59e0b', alpha=0.9)
    )

    # Strategy text box
    if s == 'Summer':
        strategy = (
            "BESS Strategy — SUMMER\n"
            "Charge:    0am-7am  (~15 kW low load)\n"
            "Discharge: 9am-4pm  (cut daytime peak)\n"
            "\n"
            "Warning: PG&E peak window (4-9pm)\n"
            "load already LOW in summer.\n"
            "Coincident demand savings limited."
        )
    else:
        strategy = (
            "BESS Strategy — WINTER\n"
            "Charge:    0am-7am  (~16 kW low load)\n"
            "Discharge: 9am-5pm  (cut daytime peak)\n"
            "\n"
            "PG&E peak window (4-9pm) overlaps\n"
            "afternoon high load in winter.\n"
            "Better coincident demand savings."
        )

    ax.text(0.02, 0.97, strategy, transform=ax.transAxes, fontsize=8.5,
            va='top', ha='left', family='monospace',
            bbox=dict(boxstyle='round,pad=0.5', facecolor='white',
                      edgecolor=c, alpha=0.92, lw=1.5))

    ax.set_xlim(0, 23)
    ax.set_ylim(0, 65)
    ax.set_xticks(range(0, 24, 2))
    ax.set_xticklabels([f'{h}:00' for h in range(0, 24, 2)], rotation=35, fontsize=9)
    ax.set_xlabel('Hour of Day', fontsize=11)
    ax.set_ylabel('Avg Electricity Load (kW)', fontsize=11)
    ax.set_title(f'{s} — Average Daily Load Profile\n(Warehouse 3B, Los Angeles CA)',
                 fontsize=12, fontweight='bold', pad=12)
    ax.legend(fontsize=9, loc='upper right')
    ax.set_facecolor('#f0f2f5')
    ax.grid(axis='y', alpha=0.3)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)

# Chart 3: Overlay comparison
ax3 = axes[1, 0]
for s, c in [('Summer', '#e53935'), ('Winter', '#1565c0')]:
    sub = hourly[hourly['season'] == s].sort_values('hour')
    ax3.plot(sub['hour'], sub['total_kw'], color=c, lw=2.5, label=s)
    ax3.fill_between(sub['hour'], sub['total_kw'], alpha=0.08, color=c)

ax3.axvspan(PGE_PEAK_START, PGE_PEAK_END, color='#f59e0b',
            alpha=0.2, label='PG&E Peak (4pm-9pm)')
ax3.set_xlim(0, 23)
ax3.set_ylim(0, 65)
ax3.set_xticks(range(0, 24, 2))
ax3.set_xticklabels([f'{h}:00' for h in range(0, 24, 2)], rotation=35, fontsize=9)
ax3.set_xlabel('Hour of Day', fontsize=11)
ax3.set_ylabel('Avg Electricity Load (kW)', fontsize=11)
ax3.set_title('Summer vs Winter Overlay\nWhere does the PG&E peak window actually hit?',
              fontsize=12, fontweight='bold', pad=12)
ax3.legend(fontsize=10)
ax3.set_facecolor('#f0f2f5')
ax3.grid(axis='y', alpha=0.3)
ax3.spines['top'].set_visible(False)
ax3.spines['right'].set_visible(False)

ax3.annotate('Summer load DROPS\nduring PG&E peak\n=> low coincident\ndemand savings',
             xy=(18, 10), xytext=(19, 35), fontsize=9, color='#e53935', fontweight='bold',
             arrowprops=dict(arrowstyle='->', color='#e53935', lw=1.4),
             bbox=dict(boxstyle='round,pad=0.3', facecolor='white', edgecolor='#e53935', alpha=0.9))
ax3.annotate('Winter load stays HIGH\nduring PG&E peak\n=> better coincident\ndemand savings',
             xy=(17, 44), xytext=(8, 55), fontsize=9, color='#1565c0', fontweight='bold',
             arrowprops=dict(arrowstyle='->', color='#1565c0', lw=1.4),
             bbox=dict(boxstyle='round,pad=0.3', facecolor='white', edgecolor='#1565c0', alpha=0.9))

# Chart 4: Key metrics bar chart
ax4 = axes[1, 1]
metric_labels = [
    'Actual Peak\n(kW)',
    'Avg load during\nPG&E peak (kW)',
    'Min load\n(kW)',
    'Overnight avg\n0am-6am (kW)',
]
s_vals = [stats['Summer']['max_kw'], stats['Summer']['peak_kw'],
          stats['Summer']['min_kw'],  stats['Summer']['charge_kw']]
w_vals = [stats['Winter']['max_kw'], stats['Winter']['peak_kw'],
          stats['Winter']['min_kw'],  stats['Winter']['charge_kw']]

x  = np.arange(len(metric_labels))
bw = 0.32
b1 = ax4.bar(x - bw/2, s_vals, bw, color='#e53935', alpha=0.85,
             edgecolor='white', label='Summer')
b2 = ax4.bar(x + bw/2, w_vals, bw, color='#1565c0', alpha=0.85,
             edgecolor='white', label='Winter')

for bar, v in list(zip(b1, s_vals)) + list(zip(b2, w_vals)):
    ax4.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.5,
             f'{v:.0f}', ha='center', va='bottom', fontsize=10.5, fontweight='bold')

ax4.set_xticks(x)
ax4.set_xticklabels(metric_labels, fontsize=10)
ax4.set_ylabel('kW', fontsize=11)
ax4.set_ylim(0, 65)
ax4.set_title('Key Load Metrics: Summer vs Winter\n(Warehouse 3B, Los Angeles CA)',
              fontsize=12, fontweight='bold', pad=12)
ax4.legend(fontsize=10)
ax4.set_facecolor('#f0f2f5')
ax4.grid(axis='y', alpha=0.3)
ax4.spines['top'].set_visible(False)
ax4.spines['right'].set_visible(False)

# highlight the PG&E peak column label
ax4.get_xticklabels()[1].set_color('#b45309')
ax4.get_xticklabels()[1].set_fontweight('bold')

fig.suptitle(
    'Project 3: Seasonal BESS Strategy Analysis\n'
    'Warehouse 3B — Los Angeles CA  |  PG&E Peak: 4pm-9pm daily',
    fontsize=15, fontweight='bold', y=1.01
)

plt.savefig(OUTPUT_PATH, dpi=150, bbox_inches='tight', facecolor='#f8f9fa')
plt.close()
print(f"\nChart saved to {OUTPUT_PATH}")
