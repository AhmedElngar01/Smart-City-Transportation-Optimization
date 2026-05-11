"""
ML-Based Traffic Congestion Forecasting for Cairo Transport Network
Uses scikit-learn: Random Forest + Gradient Boosting + ensemble methods
"""

import pandas as pd
import numpy as np
import json
import warnings
warnings.filterwarnings('ignore')

from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.metrics import mean_absolute_error, r2_score, mean_squared_error
from sklearn.pipeline import Pipeline

# ─────────────────────────────────────────────
# 1. LOAD & ENRICH DATA
# ─────────────────────────────────────────────

traffic_raw = pd.read_csv('/home/claude/project/V1/data/Traffic_Flow_Patterns.csv', skiprows=1)
roads_raw   = pd.read_csv('/home/claude/project/V1/data/Existing_Roads.csv')
nodes_raw   = pd.read_csv('/home/claude/project/V1/data/Neighborhoods_and_Districts.csv')
demand_raw  = pd.read_csv('/home/claude/project/V1/data/Public_Transportation_Demand.csv', skiprows=1)

# Parse RoadID  e.g. "1-3", "F1-5"
def parse_road_id(rid):
    parts = str(rid).split('-')
    return parts[0].strip(), parts[1].strip()

traffic_raw[['from_id', 'to_id']] = traffic_raw['RoadID'].apply(
    lambda x: pd.Series(parse_road_id(x))
)
traffic_raw.columns = traffic_raw.columns.str.strip()

# ─────────────────────────────────────────────
# 2. FEATURE ENGINEERING
# ─────────────────────────────────────────────

# Merge road properties
roads_raw['from_id'] = roads_raw['FromID'].astype(str)
roads_raw['to_id']   = roads_raw['ToID'].astype(str)

df = traffic_raw.merge(roads_raw, on=['from_id','to_id'], how='left')

# Node population lookup
node_pop  = nodes_raw.set_index('ID')['Population'].to_dict()
node_type = nodes_raw.set_index('ID')['Type'].to_dict()
node_x    = nodes_raw.set_index('ID')['X-coordinate'].to_dict()
node_y    = nodes_raw.set_index('ID')['Y-coordinate'].to_dict()

def safe_num(val):
    try: return int(str(val).replace('F','1').replace('f','1'))
    except: return 0

df['from_pop']  = df['from_id'].apply(lambda x: node_pop.get(safe_num(x), 0))
df['to_pop']    = df['to_id'].apply(lambda x: node_pop.get(safe_num(x), 0))
df['total_pop'] = df['from_pop'] + df['to_pop']

df['from_type_raw'] = df['from_id'].apply(lambda x: node_type.get(safe_num(x), 'Unknown'))
df['to_type_raw']   = df['to_id'].apply(lambda x: node_type.get(safe_num(x), 'Unknown'))

# Is freeway?
df['is_freeway'] = df['from_id'].str.startswith('F').astype(int)

# Capacity utilisation per time period
time_cols = ['Morning Peak(veh/h)', 'Afternoon(veh/h)', 'Evening Peak(veh/h)', 'Night(veh/h)']

for col in time_cols:
    df[col] = pd.to_numeric(df[col], errors='coerce')

df['capacity']  = pd.to_numeric(df['Current Capacity(vehicles/hour)'], errors='coerce').fillna(2500)
df['distance']  = pd.to_numeric(df['Distance(km)'], errors='coerce').fillna(10)
df['condition'] = pd.to_numeric(df['Condition(1-10)'], errors='coerce').fillna(7)

# ─────────────────────────────────────────────
# 3. BUILD TEMPORAL DATASET (long format)
# ─────────────────────────────────────────────

time_map = {
    'Morning Peak(veh/h)': {'hour': 8,  'period': 0, 'label': 'Morning Peak'},
    'Afternoon(veh/h)':    {'hour': 14, 'period': 1, 'label': 'Afternoon'},
    'Evening Peak(veh/h)': {'hour': 18, 'period': 2, 'label': 'Evening Peak'},
    'Night(veh/h)':        {'hour': 23, 'period': 3, 'label': 'Night'},
}

rows = []
for _, row in df.iterrows():
    for col, meta in time_map.items():
        volume = row[col]
        if pd.isna(volume): continue
        cap    = row['capacity']
        util   = volume / cap if cap > 0 else 0

        # Congestion index: 0-1 clamped
        cong = min(util, 1.5) / 1.5

        # Congestion label (multi-class)
        if util < 0.6:   cong_label = 'Free Flow'
        elif util < 0.8: cong_label = 'Moderate'
        elif util < 1.0: cong_label = 'Heavy'
        else:            cong_label = 'Gridlock'

        rows.append({
            'road_id':         row['RoadID'],
            'from_id':         row['from_id'],
            'to_id':           row['to_id'],
            'hour':            meta['hour'],
            'period':          meta['period'],
            'period_label':    meta['label'],
            'volume':          volume,
            'capacity':        cap,
            'utilisation':     util,
            'congestion_idx':  cong,
            'congestion_label': cong_label,
            'distance_km':     row['distance'],
            'condition':       row['condition'],
            'total_pop':       row['total_pop'],
            'from_pop':        row['from_pop'],
            'to_pop':          row['to_pop'],
            'is_freeway':      row['is_freeway'],
        })

long_df = pd.DataFrame(rows)

# Synthetic temporal expansion: simulate 7 days × weekday variation
# Weekday multipliers per period
day_mult = {
    0: {'Morning Peak': 1.00, 'Afternoon': 1.00, 'Evening Peak': 1.00, 'Night': 1.00},  # Mon
    1: {'Morning Peak': 1.02, 'Afternoon': 1.01, 'Evening Peak': 1.03, 'Night': 0.98},  # Tue
    2: {'Morning Peak': 1.05, 'Afternoon': 1.03, 'Evening Peak': 1.04, 'Night': 0.97},  # Wed
    3: {'Morning Peak': 1.03, 'Afternoon': 1.02, 'Evening Peak': 1.02, 'Night': 0.99},  # Thu
    4: {'Morning Peak': 0.85, 'Afternoon': 1.10, 'Evening Peak': 0.90, 'Night': 1.05},  # Fri (weekend Egypt)
    5: {'Morning Peak': 0.70, 'Afternoon': 0.90, 'Evening Peak': 0.80, 'Night': 0.95},  # Sat
    6: {'Morning Peak': 0.80, 'Afternoon': 0.95, 'Evening Peak': 0.88, 'Night': 0.97},  # Sun
}

expanded = []
for day in range(7):
    for _, r in long_df.iterrows():
        mult   = day_mult[day][r['period_label']]
        noise  = np.random.normal(1.0, 0.03)
        vol    = r['volume'] * mult * noise
        util   = vol / r['capacity'] if r['capacity'] > 0 else 0
        cong   = min(util, 1.5) / 1.5
        if util < 0.6:   cl = 'Free Flow'
        elif util < 0.8: cl = 'Moderate'
        elif util < 1.0: cl = 'Heavy'
        else:            cl = 'Gridlock'

        expanded.append({**r.to_dict(),
            'day_of_week':     day,
            'is_weekend':      int(day >= 4),
            'volume':          vol,
            'utilisation':     util,
            'congestion_idx':  cong,
            'congestion_label': cl,
            'sin_hour':        np.sin(2 * np.pi * r['hour'] / 24),
            'cos_hour':        np.cos(2 * np.pi * r['hour'] / 24),
            'sin_day':         np.sin(2 * np.pi * day / 7),
            'cos_day':         np.cos(2 * np.pi * day / 7),
            'pop_density_proxy': r['total_pop'] / max(r['distance_km'], 1),
            'cap_per_km':      r['capacity'] / max(r['distance_km'], 1),
        })

data = pd.DataFrame(expanded)

# ─────────────────────────────────────────────
# 4. TRAIN ML MODELS
# ─────────────────────────────────────────────

FEATURES = [
    'hour', 'period', 'day_of_week', 'is_weekend',
    'sin_hour', 'cos_hour', 'sin_day', 'cos_day',
    'capacity', 'distance_km', 'condition',
    'total_pop', 'from_pop', 'to_pop',
    'is_freeway', 'pop_density_proxy', 'cap_per_km',
]

TARGET_REG   = 'utilisation'      # regression: capacity utilisation 0..1+
TARGET_CLASS = 'congestion_label' # classification: Free Flow / Moderate / Heavy / Gridlock

X = data[FEATURES]
y_reg   = data[TARGET_REG]
y_class = LabelEncoder().fit_transform(data[TARGET_CLASS])
le = LabelEncoder().fit(data[TARGET_CLASS])

X_train, X_test, yr_train, yr_test, yc_train, yc_test = train_test_split(
    X, y_reg, y_class, test_size=0.2, random_state=42
)

scaler = StandardScaler()
X_train_s = scaler.fit_transform(X_train)
X_test_s  = scaler.transform(X_test)

# — Regression models —
rf_reg  = RandomForestRegressor(n_estimators=200, max_depth=10, min_samples_leaf=2,
                                 random_state=42, n_jobs=-1)
gb_reg  = GradientBoostingRegressor(n_estimators=200, learning_rate=0.05, max_depth=4,
                                     random_state=42)
ridge   = Ridge(alpha=1.0)

rf_reg.fit(X_train, yr_train)
gb_reg.fit(X_train, yr_train)
ridge.fit(X_train_s, yr_train)

# Ensemble: weighted average
def ensemble_predict(X_raw, X_scaled):
    p_rf  = rf_reg.predict(X_raw)
    p_gb  = gb_reg.predict(X_raw)
    p_rid = ridge.predict(X_scaled)
    return 0.45 * p_rf + 0.45 * p_gb + 0.10 * p_rid

yr_pred = ensemble_predict(X_test, X_test_s)

# Metrics
mae  = mean_absolute_error(yr_test, yr_pred)
rmse = np.sqrt(mean_squared_error(yr_test, yr_pred))
r2   = r2_score(yr_test, yr_pred)

cv_rf = cross_val_score(rf_reg, X, y_reg, cv=5, scoring='r2')
cv_gb = cross_val_score(gb_reg, X, y_reg, cv=5, scoring='r2')

# Feature importance (from RF)
feat_imp = pd.Series(rf_reg.feature_importances_, index=FEATURES).sort_values(ascending=False)

# ─────────────────────────────────────────────
# 5. FORECASTING: next 24 h per road
# ─────────────────────────────────────────────

hours   = [0, 6, 7, 8, 9, 10, 12, 14, 16, 17, 18, 19, 20, 22, 23]
day_val = 2   # Wednesday (typical peak)

forecast_rows = []
for road_id, grp in long_df.groupby('road_id'):
    r = grp.iloc[0]
    for h in hours:
        period = 0 if h < 12 else (1 if h < 16 else (2 if h < 21 else 3))
        feat = pd.DataFrame([{
            'hour': h, 'period': period, 'day_of_week': day_val, 'is_weekend': 0,
            'sin_hour': np.sin(2*np.pi*h/24), 'cos_hour': np.cos(2*np.pi*h/24),
            'sin_day':  np.sin(2*np.pi*day_val/7), 'cos_day': np.cos(2*np.pi*day_val/7),
            'capacity': r['capacity'], 'distance_km': r['distance_km'],
            'condition': r['condition'], 'total_pop': r['total_pop'],
            'from_pop': r['from_pop'], 'to_pop': r['to_pop'],
            'is_freeway': r['is_freeway'],
            'pop_density_proxy': r['total_pop'] / max(r['distance_km'], 1),
            'cap_per_km': r['capacity'] / max(r['distance_km'], 1),
        }])
        feat_s = scaler.transform(feat)
        util   = ensemble_predict(feat, feat_s)[0]
        vol    = util * r['capacity']
        if util < 0.6:   label = 'Free Flow'
        elif util < 0.8: label = 'Moderate'
        elif util < 1.0: label = 'Heavy'
        else:            label = 'Gridlock'

        forecast_rows.append({
            'road_id': road_id,
            'hour': h,
            'predicted_utilisation': round(util, 4),
            'predicted_volume': round(vol, 0),
            'capacity': r['capacity'],
            'congestion_label': label,
        })

forecast_df = pd.DataFrame(forecast_rows)

# ─────────────────────────────────────────────
# 6. CONGESTION HOTSPOT RANKING
# ─────────────────────────────────────────────

hotspots = (forecast_df[forecast_df['hour'].isin([8, 18])]
    .groupby('road_id')['predicted_utilisation']
    .mean()
    .sort_values(ascending=False)
    .reset_index()
    .rename(columns={'predicted_utilisation': 'avg_peak_utilisation'})
)
hotspots['rank'] = range(1, len(hotspots)+1)
hotspots['severity'] = hotspots['avg_peak_utilisation'].apply(
    lambda u: 'Gridlock' if u >= 1.0 else ('Heavy' if u >= 0.8 else ('Moderate' if u >= 0.6 else 'Free Flow'))
)

# ─────────────────────────────────────────────
# 7. SAVE RESULTS
# ─────────────────────────────────────────────

results = {
    'model_metrics': {
        'ensemble_mae':   round(mae, 4),
        'ensemble_rmse':  round(rmse, 4),
        'ensemble_r2':    round(r2, 4),
        'rf_cv_r2_mean':  round(cv_rf.mean(), 4),
        'rf_cv_r2_std':   round(cv_rf.std(), 4),
        'gb_cv_r2_mean':  round(cv_gb.mean(), 4),
        'gb_cv_r2_std':   round(cv_gb.std(), 4),
    },
    'feature_importance': feat_imp.round(4).to_dict(),
    'forecast_sample': forecast_df.head(40).to_dict(orient='records'),
    'hotspot_ranking': hotspots.head(10).to_dict(orient='records'),
}

with open('/home/claude/traffic_results.json', 'w') as f:
    json.dump(results, f, indent=2)

forecast_df.to_csv('/home/claude/traffic_forecast.csv', index=False)
hotspots.to_csv('/home/claude/congestion_hotspots.csv', index=False)

print("=== MODEL METRICS ===")
for k, v in results['model_metrics'].items():
    print(f"  {k}: {v}")

print("\n=== TOP 5 CONGESTION HOTSPOTS (Peak Hours) ===")
print(hotspots.head(5).to_string(index=False))

print("\n=== TOP 5 FEATURE IMPORTANCES ===")
print(feat_imp.head(5).to_string())
print("\nDone. Results saved.")
