"""
fetch_openei_rates.py
Fetches real commercial demand charges from OpenEI URDB API
for the 12 cities used in bess_market_analysis.

Run:
  python3 fetch_openei_rates.py

Output:
  data/raw/openei_demand_charges.csv
"""

import urllib.request, json, csv, os, time

API_KEY = os.environ.get('OPENEI_API_KEY', '9dNLqHMUbrMllSshJo3FSlR2Jr0La5gD2J2P1pPS')

os.makedirs('data/raw', exist_ok=True)

CITIES = [
    ('1A', 'Miami FL'),
    ('2A', 'Houston TX'),
    ('2B', 'Phoenix AZ'),
    ('3A', 'Atlanta GA'),
    ('3B', 'Los Angeles CA'),
    ('3C', 'San Francisco CA'),
    ('4A', 'Baltimore MD'),
    ('4B', 'Albuquerque NM'),
    ('4C', 'Seattle WA'),
    ('5A', 'Chicago IL'),
    ('6A', 'Minneapolis MN'),
    ('6B', 'Helena MT'),
]

FALLBACK = {
    '2A': 11.0,   # Houston TX — deregulated, EIA TX commercial avg
    '3C': 37.37,  # SF CA — same PG&E B19S as LA (actual bill)
}

def fetch_rates(city):
    addr = city.replace(' ', '+')
    url = (f'https://api.openei.org/utility_rates'
           f'?version=5&format=json&detail=full'
           f'&limit=20&address={addr}&sector=Commercial'
           f'&api_key={API_KEY}')
    with urllib.request.urlopen(url, timeout=15) as r:
        return json.loads(r.read()).get('items', [])

def extract_demand(items):
    large, general = [], []
    for item in items:
        name = item.get('name','').lower()
        if any(x in name for x in ['residential','lighting','street','railroad']):
            continue
        minkw = item.get('peakkwcapacitymin', 0) or 0
        charges = []
        for period in item.get('flatdemandstructure', []):
            for e in period:
                v = e.get('rate', 0) or 0
                if v > 1: charges.append(v)
        for period in item.get('demandratestructure', []):
            for e in period:
                v = e.get('rate', 0) or 0
                if v > 1: charges.append(v)
        if not charges: continue
        rep = sorted(charges)[len(charges)//2]
        entry = (rep, item.get('name',''), item.get('utility',''))
        if minkw >= 50: large.append(entry)
        elif minkw == 0: general.append(entry)
    pool = large if large else general
    if not pool: return None, None, None
    pool.sort()
    c = pool[len(pool)//2]
    return c[0], c[1], c[2]

results = []
print("Fetching OpenEI URDB rates...\n")

for zone, city in CITIES:
    if zone in FALLBACK:
        dc = FALLBACK[zone]
        src = 'PG&E B19S actual bill' if zone=='3C' else 'EIA TX avg (deregulated)'
        print(f"[{zone}] {city}: ${dc:.2f}/kW  [fallback: {src}]")
        results.append({'climate_zone':zone,'city':city,'utility':'fallback',
                        'demand_charge':dc,'rate_name':src,'source':'fallback'})
        continue

    print(f"[{zone}] {city} ... ", end='', flush=True)
    try:
        items = fetch_rates(city)
        dc, rname, util = extract_demand(items)
        if dc:
            print(f"${dc:.2f}/kW | {util[:35]} | {rname[:40]}")
            results.append({'climate_zone':zone,'city':city,'utility':util,
                            'demand_charge':round(dc,2),'rate_name':rname,
                            'source':'OpenEI URDB API'})
        else:
            print(f"not found — fallback $10/kW")
            results.append({'climate_zone':zone,'city':city,'utility':'unknown',
                            'demand_charge':10.0,'rate_name':'fallback',
                            'source':'fallback'})
    except Exception as e:
        print(f"ERROR: {e}")
        results.append({'climate_zone':zone,'city':city,'utility':'error',
                        'demand_charge':10.0,'rate_name':str(e),'source':'error'})
    time.sleep(0.4)

out = 'data/raw/openei_demand_charges.csv'
with open(out, 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=results[0].keys())
    w.writeheader(); w.writerows(results)

print(f"\nSaved → {out}")
print("\n=== Final demand charges ===")
for r in results:
    print(f"  {r['climate_zone']}  {r['city']:20s}  ${r['demand_charge']:6.2f}/kW")
