"""data_loader.py - robust version that tries multiple URL formats"""
import time, requests
import pandas as pd
import numpy as np
from pathlib import Path

DATA_DIR = Path(__file__).parent.parent / "data"
RAW_DIR  = DATA_DIR / "raw"
PROC_DIR = DATA_DIR / "processed"
for d in [RAW_DIR, PROC_DIR]:
    d.mkdir(parents=True, exist_ok=True)

BUILDING_NAME_MAP = {
    "FullServiceRestaurant":  "FullServiceRestaurant",
    "Hospital":               "Hospital",
    "LargeHotel":             "LargeHotel",
    "LargeOffice":            "LargeOffice",
    "MediumOffice":           "MediumOffice",
    "MidriseApartment":       "MidriseApartment",
    "OutpatientHealthcare":   "OutPatient",
    "PrimarySchool":          "PrimarySchool",
    "QuickServiceRestaurant": "QuickServiceRestaurant",
    "RetailStandalone":       "Stand-aloneRetail",
    "RetailStripmall":        "StripMall",
    "SecondarySchool":        "SecondarySchool",
    "SmallHotel":             "SmallHotel",
    "SmallOffice":            "SmallOffice",
    "Warehouse":              "Warehouse",
    "SuperMarket":            "SuperMarket",
}
BUILDING_TYPES = list(BUILDING_NAME_MAP.keys())

# (state, folder, city_suffix_v1, city_suffix_v2)
# v1 = newer format: 7.1_5.0
# v2 = older format: v1.3_7.1
# city_suffix_v2 may differ (e.g. CHICAGO-OHARE)
CLIMATE_ZONE_MAP = {
    "1A": ("FL","USA_FL_Miami.Intl.AP.722020_TMY3",          "MIAMI",         "MIAMI"),
    "2A": ("TX","USA_TX_Houston-Bush.Intercontinental.AP.722430_TMY3","HOUSTON","HOUSTON"),
    "2B": ("AZ","USA_AZ_Phoenix-Sky.Harbor.Intl.AP.722780_TMY3","PHOENIX",    "PHOENIX"),
    "3A": ("GA","USA_GA_Atlanta-Hartsfield-Jackson.Intl.AP.722190_TMY3","ATLANTA","ATLANTA"),
    "3B": ("CA","USA_CA_Long.Beach-Daugherty.Field.722970_TMY3","LOS_ANGELES", "LOS_ANGELES"),
    "3C": ("CA","USA_CA_San.Francisco.Intl.AP.724940_TMY3",  "SAN_FRANCISCO", "SAN_FRANCISCO"),
    "4A": ("MD","USA_MD_Baltimore-Washington.Intl.AP.724060_TMY3","BALTIMORE", "BALTIMORE"),
    "4B": ("NM","USA_NM_Albuquerque.Intl.AP.723650_TMY3",    "ALBUQUERQUE",   "ALBUQUERQUE"),
    "4C": ("WA","USA_WA_Seattle-Tacoma.Intl.AP.727930_TMY3", "SEATTLE",       "SEATTLE"),
    "5A": ("IL","USA_IL_Chicago-OHare.Intl.AP.725300_TMY3",  "CHICAGO",       "CHICAGO-OHARE"),

    "6A": ("MN","USA_MN_Minneapolis-St.Paul.Intl.AP.726580_TMY3","MINNEAPOLIS","MINNEAPOLIS"),
    "6B": ("MT","USA_MT_Helena.Rgnl.AP.727720_TMY3",         "HELENA",        "HELENA"),


}
CLIMATE_ZONES = {
    "1A":("FL","Miami"), "2A":("TX","Houston"), "2B":("AZ","Phoenix"),
    "3A":("GA","Atlanta"), "3B":("CA","Los Angeles"), "3C":("CA","San Francisco"),
    "4A":("MD","Baltimore"), "4B":("NM","Albuquerque"), "4C":("WA","Seattle"),
    "5A":("IL","Chicago"), "6A":("MN","Minneapolis"), "6B":("MT","Helena"),
}
# Simpler display mapping
CLIMATE_ZONES = {
    "1A":("FL","Miami"), "2A":("TX","Houston"), "2B":("AZ","Phoenix"),
    "3A":("GA","Atlanta"), "3B":("CA","Los Angeles"), "3C":("CA","San Francisco"),
    "4A":("MD","Baltimore"), "4B":("NM","Albuquerque"), "4C":("WA","Seattle"),
    "5A":("IL","Chicago"), "6A":("MN","Minneapolis"), "6B":("MT","Helena"),
}

OPENEI_BASE = "https://openei.org/datasets/files/961/pub/COMMERCIAL_LOAD_DATA_E_PLUS_OUTPUT"

class OpenEILoader:
    def __init__(self, cache=True):
        self.cache = cache

    def _cache_path(self, building, cz):
        return RAW_DIR / f"{building}_{cz}.csv"

    def _build_urls(self, building_type, climate_zone):
        """Return list of URLs to try (newer format first, then older)."""
        state, folder, city_v1, city_v2 = CLIMATE_ZONE_MAP[climate_zone]
        bldg = BUILDING_NAME_MAP[building_type]
        base = f"{OPENEI_BASE}/{folder}"
        urls = [
            f"{base}/RefBldg{bldg}New2004_7.1_5.0_{climate_zone}_USA_{state}_{city_v1}.csv",
            f"{base}/RefBldg{bldg}New2004_v1.3_7.1_{climate_zone}_USA_{state}_{city_v2}.csv",
        ]
        return urls

    def load(self, building_type, climate_zone, force_download=False):
        cache_file = self._cache_path(building_type, climate_zone)
        if cache_file.exists() and not force_download:
            print(f"  [cache] Loading {building_type} / CZ{climate_zone}")
            return self._parse(pd.read_csv(cache_file))

        print(f"  [download] {building_type} / CZ{climate_zone}...")
        urls = self._build_urls(building_type, climate_zone)
        last_error = None
        for url in urls:
            try:
                r = requests.get(url, timeout=30)
                r.raise_for_status()
                cache_file.write_bytes(r.content)
                time.sleep(0.3)
                return self._parse(pd.read_csv(cache_file))
            except requests.HTTPError as e:
                last_error = e
                continue
        raise requests.HTTPError(f"All URLs failed for {building_type}/{climate_zone}") from last_error

    def _parse(self, raw):
        total_col = [c for c in raw.columns if "Electricity:Facility" in c]
        hvac_col  = [c for c in raw.columns if "Cooling" in c or "Heating" in c]
        light_col = [c for c in raw.columns if "Lights" in c]
        equip_col = [c for c in raw.columns if "Equipment" in c and "Exterior" not in c]
        df = pd.DataFrame()
        df.index = pd.date_range("2009-01-01", periods=8760, freq="h")
        df.index.name = "datetime"
        df["total_kw"]    = raw[total_col[0]].values if total_col else np.nan
        df["hvac_kw"]     = raw[hvac_col[0]].values  if hvac_col  else np.nan
        df["lighting_kw"] = raw[light_col[0]].values if light_col else np.nan
        df["equipment_kw"]= raw[equip_col[0]].values if equip_col else np.nan
        if df["total_kw"].max() > 10000:
            df[["total_kw","hvac_kw","lighting_kw","equipment_kw"]] /= 1000
        return df.round(3)

    def compute_bess_metrics(self, df):
        peak_window = df.between_time("16:00","21:00")
        peak_kw = df["total_kw"].max()
        avg_kw  = df["total_kw"].mean()
        par     = peak_kw/avg_kw if avg_kw>0 else 0
        baseline_kw = df["total_kw"].quantile(0.10)
        reduction   = (peak_kw - baseline_kw)*0.80
        offpeak = df.between_time("21:00","16:00")
        daily_offpeak = offpeak["total_kw"].resample("D").sum().mean()
        daily_peak    = peak_window["total_kw"].resample("D").sum().mean()
        daily_arb     = min(daily_offpeak*0.30, daily_peak)
        return {
            "peak_kw": round(peak_kw,1), "avg_kw": round(avg_kw,1),
            "par": round(par,2), "baseline_kw": round(baseline_kw,1),
            "demand_reduction_kw": round(reduction,1),
            "daily_arb_kwh": round(daily_arb,1),
            "pk_window_avg_kw": round(peak_window["total_kw"].mean(),1),
            "pk_window_max_kw": round(peak_window["total_kw"].max(),1),
            "annual_peak_energy_kwh": round(peak_window["total_kw"].sum(),0),
        }

class ATBLoader:
    ATB_DATA = {
        "year": list(range(2024,2051)),
        "Conservative": [350,340,330,322,315,309,303,298,294,290,287,284,282,280,278,276,275,274,273,272,271,270,269,268,267,267,266],
        "Moderate":     [300,285,272,260,249,239,230,222,215,209,203,198,193,189,185,182,179,176,174,171,169,167,165,163,162,160,159],
        "Advanced":     [260,240,222,207,193,181,170,160,151,143,136,130,124,119,115,111,107,104,101,98,95,93,91,89,87,85,84],
    }
    def __init__(self):
        self._df = pd.DataFrame(self.ATB_DATA).set_index("year")
    def cost_in_year(self, year, scenario="Moderate"):
        return float(self._df.loc[year, scenario])
    def all_scenarios(self):
        return self._df.copy()
    def cost_reduction_pct(self, from_year=2024, to_year=2030, scenario="Moderate"):
        return round((self.cost_in_year(from_year,scenario)-self.cost_in_year(to_year,scenario))/self.cost_in_year(from_year,scenario)*100,1)

EIA_COMMERCIAL_RATES_2024 = {
    "CA":28.5,"NY":20.3,"MA":25.1,"CT":22.8,"NJ":14.2,"TX":8.9,"FL":11.5,
    "IL":10.2,"WA":7.1,"OR":9.3,"CO":10.4,"AZ":11.8,"NV":11.0,"GA":9.4,
    "VA":9.1,"NC":8.8,"OH":9.7,"PA":10.8,"MI":10.6,"MN":9.5,"WI":10.1,
    "MO":8.5,"TN":8.2,"SC":8.6,"MD":11.2,"HI":42.1,"AK":20.8,"NM":10.4,
    "UT":8.7,"ID":6.9,"MT":9.1,
}
def get_state_rate(state):
    return EIA_COMMERCIAL_RATES_2024.get(state.upper(), 12) / 100
