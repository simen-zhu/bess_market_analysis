import sys
sys.path.insert(0, '.')
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import seaborn as sns

df = pd.read_csv('data/processed/market_screening_results.csv')

ZONE_LABELS = {
    '1A': 'Miami FL',
    '2A': 'Houston TX',
    '2B': 'Phoenix AZ',
    '3A': 'Atlanta GA',
    '3B': 'Los Angeles CA',
    '3C': 'San Francisco CA',
    '4A': 'Baltimore MD',
    '4B': 'Albuquerque NM',
    '4C': 'Seattle WA',
    '5A': 'Chicago IL',
    '6A': 'Minneapolis MN',
    '6B': 'Helena MT',
}

# ── PAR Heatmap ──────────────────────────────────────────────
pivot_par = df.pivot_table(index='building', columns='climate_zone', values='par', aggfunc='mean')
pivot_par = pivot_par.loc[pivot_par.mean(axis=1).sort_values(ascending=False).index]
pivot_par.columns = [ZONE_LABELS.get(c, c) for c in pivot_par.columns]

fig, ax = plt.subplots(figsize=(18, 11))
sns.heatmap(pivot_par, annot=True, fmt='.1f', cmap='YlOrRd', vmin=1.2, vmax=4.0, ax=ax,
            cbar_kws={'label': 'PAR', 'shrink': 0.8}, linewidths=0.8, linecolor='white',
            annot_kws={'size': 11, 'weight': 'bold'})

# Blue borders for PAR >= 3.0
pivot_par_orig = df.pivot_table(index='building', columns='climate_zone', values='par', aggfunc='mean')
pivot_par_orig = pivot_par_orig.loc[pivot_par.index]
for i, row in enumerate(pivot_par.index):
    for j, col in enumerate(pivot_par.columns):
        orig_col = [k for k, v in ZONE_LABELS.items() if v == col]
        if orig_col and pivot_par_orig.loc[row, orig_col[0]] >= 3.0:
            ax.add_patch(plt.Rectangle((j, i), 1, 1, fill=False, edgecolor='#2196F3', lw=2.5))

ax.set_title('Peak-to-Average Ratio (PAR) — Building Type × Climate Zone\nBlue border = PAR ≥ 3.0 (high opportunity)',
             fontsize=13, fontweight='bold')
ax.set_xlabel('Climate Zone → Representative City', fontsize=11)
ax.set_ylabel('Building Type', fontsize=11)
ax.tick_params(axis='x', rotation=35, labelsize=9.5)
ax.tick_params(axis='y', rotation=0)
plt.tight_layout()
plt.savefig('outputs/charts/02_par_heatmap.png', dpi=150, bbox_inches='tight', facecolor='white')
plt.close()
print("PAR done")

# ── IRR Heatmap ──────────────────────────────────────────────
pivot_irr = df.pivot_table(index='building', columns='climate_zone', values='irr_pct', aggfunc='mean').round(0).astype(int)
pivot_irr = pivot_irr.loc[pivot_irr.mean(axis=1).sort_values(ascending=False).index]
pivot_irr_orig = pivot_irr.copy()
pivot_irr.columns = [ZONE_LABELS.get(c, c) for c in pivot_irr.columns]

fig, ax = plt.subplots(figsize=(18, 11))
sns.heatmap(pivot_irr, annot=True, fmt='d', cmap='Greens', vmin=60, vmax=200, ax=ax,
            cbar_kws={'label': 'IRR (%)', 'shrink': 0.8}, linewidths=0.8, linecolor='white',
            annot_kws={'size': 11, 'weight': 'bold'})

# Gold borders for IRR > 160%
for i, row in enumerate(pivot_irr.index):
    for j, col in enumerate(pivot_irr.columns):
        orig_col = [k for k, v in ZONE_LABELS.items() if v == col]
        if orig_col and pivot_irr_orig.loc[row, orig_col[0]] > 160:
            ax.add_patch(plt.Rectangle((j, i), 1, 1, fill=False, edgecolor='gold', lw=2.5))

ax.set_title('BESS Investment IRR (%) — Building Type × Climate Zone\nGold border = Top tier (>160%)',
             fontsize=13, fontweight='bold')
ax.set_xlabel('Climate Zone → Representative City', fontsize=11)
ax.set_ylabel('Building Type', fontsize=11)
ax.tick_params(axis='x', rotation=35, labelsize=9.5)
ax.tick_params(axis='y', rotation=0)
plt.tight_layout()
plt.savefig('outputs/charts/02_irr_heatmap.png', dpi=150, bbox_inches='tight', facecolor='white')
plt.close()
print("IRR done")

# ── Building Ranking ─────────────────────────────────────────
by_bldg = df.groupby('building').agg(avg_irr=('irr_pct','mean'), avg_par=('par','mean')).round(1).sort_values('avg_irr', ascending=True)

def irr_color(v):
    if v >= 130: return '#1a7a3a'
    if v >= 90: return '#52a35d'
    return '#95c99b'

def par_color(v):
    if v >= 2.5: return '#d73027'
    if v >= 2.0: return '#fc8d59'
    if v >= 1.5: return '#fee090'
    return '#ffffbf'

fig, axes = plt.subplots(1, 2, figsize=(18, 9))
fig.suptitle('BESS Market Opportunity -- Building Type Ranking', fontsize=15, fontweight='bold')

ax = axes[0]
colors = [irr_color(v) for v in by_bldg['avg_irr']]
bars = ax.barh(by_bldg.index, by_bldg['avg_irr'], color=colors, edgecolor='white', height=0.65)
for bar, val in zip(bars, by_bldg['avg_irr']):
    ax.text(bar.get_width()+1.5, bar.get_y()+bar.get_height()/2, f'{val:.0f}%', va='center', fontsize=10, fontweight='bold')
ax.axvline(80, color='#aaa', lw=1.2, ls='--')
ax.axvline(130, color='gold', lw=2, ls='--')
legend_patches = [mpatches.Patch(color='#1a7a3a', label='Top tier IRR >= 130%'), mpatches.Patch(color='#52a35d', label='Strong IRR 90-130%'), mpatches.Patch(color='#95c99b', label='Moderate IRR < 90%')]
ax.legend(handles=legend_patches, fontsize=9)
ax.set_title('Average IRR by Building Type', fontweight='bold', fontsize=12)
ax.set_xlabel('Average IRR (%)', fontsize=11)
ax.set_xlim(0, 220)
ax.grid(axis='x', alpha=0.3)
ax.spines['top'].set_visible(False)
ax.spines['right'].set_visible(False)

ax = axes[1]
colors2 = [par_color(v) for v in by_bldg['avg_par']]
bars2 = ax.barh(by_bldg.index, by_bldg['avg_par'], color=colors2, edgecolor='white', height=0.65)
for bar, val in zip(bars2, by_bldg['avg_par']):
    ax.text(bar.get_width()+0.03, bar.get_y()+bar.get_height()/2, f'{val:.1f}x', va='center', fontsize=10, fontweight='bold')
ax.axvline(2.0, color='red', lw=1.5, ls='--')
ax.axvline(1.5, color='gray', lw=1.2, ls='--')
legend_patches2 = [mpatches.Patch(color='#d73027', label='PAR >= 2.5'), mpatches.Patch(color='#fc8d59', label='PAR 2.0-2.5'), mpatches.Patch(color='#fee090', label='PAR 1.5-2.0'), mpatches.Patch(color='#ffffbf', label='PAR < 1.5')]
ax.legend(handles=legend_patches2, fontsize=9)
ax.set_title('Average PAR by Building Type', fontweight='bold', fontsize=12)
ax.set_xlabel('Peak-to-Average Ratio', fontsize=11)
ax.set_xlim(0, 4.8)
ax.grid(axis='x', alpha=0.3)
ax.spines['top'].set_visible(False)
ax.spines['right'].set_visible(False)

plt.tight_layout()
plt.savefig('outputs/charts/02_building_ranking.png', dpi=150, bbox_inches='tight', facecolor='white')
plt.close()
print("Building ranking done")
print("All done!")
