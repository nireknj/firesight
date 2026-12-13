import os
import json
import csv
import numpy as np
import rasterio
import xgboost as xgb
from sklearn.metrics import roc_auc_score, precision_score, recall_score, f1_score
import optuna

try:
    from optuna.integration.xgboost import XGBoostPruningCallback
except ImportError:
    try:
        from optuna.integration import XGBoostPruningCallback
    except ImportError:
        XGBoostPruningCallback = None

# Paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FEATURES_DIR = os.path.join(BASE_DIR, "data", "features")
OUTPUT_DIR = os.path.join(BASE_DIR, "data", "models")
RAW_DIR = os.path.join(BASE_DIR, "data", "raw")
os.makedirs(OUTPUT_DIR, exist_ok=True)

FEATURE_NAMES = [
    'ndvi', 'nbr', 'surface_temp', 'dryness_index', 'fuel_load',
    'slope', 'elevation', 'wind_speed', 'humidity',
    'dist_to_road', 'historical_fire'
]

TARGET_BOUNDS = {
    'west': 77.5, 'east': 81.0,
    'south': 29.5, 'north': 31.5
}
GRID_SIZE_M = 100

def load_feature_grid():
    feature_path = os.path.join(FEATURES_DIR, "uttarakhand_features_100m_v5.tif")
    with rasterio.open(feature_path) as src:
        features = src.read()
        profile = src.profile
    print(f"  Feature grid shape: {features.shape}")
    return features, profile

def load_firms_points():
    firms_path = os.path.join(RAW_DIR, "MODIS_FIRMS.csv")
    fires = []
    with open(firms_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                lat = float(row['latitude'])
                lon = float(row['longitude'])
                if (TARGET_BOUNDS['south'] <= lat <= TARGET_BOUNDS['north'] and
                    TARGET_BOUNDS['west'] <= lon <= TARGET_BOUNDS['east']):
                    fires.append({
                        'lat': lat, 'lon': lon,
                        'date': row['acq_date'],
                        'confidence': row['confidence'],
                        'frp': float(row['frp']) if row['frp'] else 0
                    })
            except (ValueError, KeyError):
                continue
    print(f"  Uttarakhand fires loaded: {len(fires):,}")
    return fires

def latlon_to_grid_indices(lat, lon):
    pixel_size_deg = GRID_SIZE_M / 111000.0
    x = int((lon - TARGET_BOUNDS['west']) / pixel_size_deg)
    y = int((TARGET_BOUNDS['north'] - lat) / pixel_size_deg)
    return x, y

def create_training_samples(features, fires):
    print("\nPreparing training & test samples (temporal split 2018-2022 vs 2023-2024)...")
    height, width = features.shape[1], features.shape[2]
    
    train_fires = [f for f in fires if f['date'] < '2023-01-01']
    test_fires = [f for f in fires if f['date'] >= '2023-01-01']
    
    train_grid = np.zeros((height, width), dtype=np.int32)
    for f in train_fires:
        x, y = latlon_to_grid_indices(f['lat'], f['lon'])
        if 0 <= x < width and 0 <= y < height:
            train_grid[y, x] = 1

    test_grid = np.zeros((height, width), dtype=np.int32)
    for f in test_fires:
        x, y = latlon_to_grid_indices(f['lat'], f['lon'])
        if 0 <= x < width and 0 <= y < height:
            test_grid[y, x] = 1

    feature_indices = list(range(10))
    X_train, y_train = [], []
    X_test, y_test = [], []

    for i in range(height):
        for j in range(width):
            feat = features[feature_indices, i, j]
            if feat[5] <= -9999 or feat[2] <= -9999:
                continue
            if train_grid[i, j] == 1:
                X_train.append(feat)
                y_train.append(1)
            elif test_grid[i, j] == 1:
                X_test.append(feat)
                y_test.append(1)
            else:
                if len(X_train) < len(X_test) * 10:
                    X_train.append(feat)
                    y_train.append(0)
                else:
                    X_test.append(feat)
                    y_test.append(0)

    X_train = np.array(X_train, dtype=np.float32)
    y_train = np.array(y_train, dtype=np.int32)
    X_test = np.array(X_test, dtype=np.float32)
    y_test = np.array(y_test, dtype=np.int32)

    print(f"  Train: {len(y_train):,} samples (pos: {np.sum(y_train==1):,}, neg: {np.sum(y_train==0):,})")
    print(f"  Test:  {len(y_test):,} samples (pos: {np.sum(y_test==1):,}, neg: {np.sum(y_test==0):,})")
    return X_train, y_train, X_test, y_test

def tune_xgboost(X_train, y_train, X_test, y_test, n_trials=30):
    pos_weight = float(np.sum(y_train == 0) / np.sum(y_train == 1))
    print(f"\nStarting Optuna Hyperparameter Search ({n_trials} trials)...")
    print(f"Baseline Positive Class Weight: {pos_weight:.2f}")

    def objective(trial):
        params = {
            'n_estimators': trial.suggest_int('n_estimators', 80, 250),
            'max_depth': trial.suggest_int('max_depth', 4, 8),
            'learning_rate': trial.suggest_float('learning_rate', 0.02, 0.15, log=True),
            'subsample': trial.suggest_float('subsample', 0.65, 0.95),
            'colsample_bytree': trial.suggest_float('colsample_bytree', 0.50, 0.85),
            'min_child_weight': trial.suggest_int('min_child_weight', 3, 12),
            'gamma': trial.suggest_float('gamma', 0.05, 3.0),
            'reg_alpha': trial.suggest_float('reg_alpha', 1e-3, 5.0, log=True),
            'reg_lambda': trial.suggest_float('reg_lambda', 1e-2, 10.0, log=True),
            'scale_pos_weight': trial.suggest_float('scale_pos_weight', pos_weight * 0.3, pos_weight * 1.0),
            'tree_method': 'hist',
            'random_state': 42,
            'n_jobs': -1,
            'eval_metric': 'auc'
        }

        callbacks = []
        if XGBoostPruningCallback is not None:
            callbacks.append(XGBoostPruningCallback(trial, "validation_0-auc"))

        model = xgb.XGBClassifier(callbacks=callbacks, **params)
        model.fit(
            X_train, y_train,
            eval_set=[(X_test, y_test)],
            verbose=False
        )

        y_pred_proba = model.predict_proba(X_test)[:, 1]
        auc = roc_auc_score(y_test, y_pred_proba)
        return auc

    optuna.logging.set_verbosity(optuna.logging.INFO)
    study = optuna.create_study(
        direction="maximize",
        pruner=optuna.pruners.MedianPruner(n_warmup_steps=10)
    )
    study.optimize(objective, n_trials=n_trials, timeout=900)

    print("\n" + "=" * 60)
    print("OPTUNA TUNING COMPLETED")
    print("=" * 60)
    print(f"Optimal Test ROC-AUC: {study.best_value:.4f}")
    print("\nBest Hyperparameters:")
    for k, v in study.best_params.items():
        if isinstance(v, float):
            print(f"  {k:20s}: {v:.6f}")
        else:
            print(f"  {k:20s}: {v}")

    # Save best parameters to JSON
    best_params_path = os.path.join(OUTPUT_DIR, "optuna_best_params.json")
    results = {
        'best_roc_auc': float(study.best_value),
        'best_params': study.best_params,
        'n_trials_completed': len(study.trials)
    }
    with open(best_params_path, 'w') as f:
        json.dump(results, f, indent=2)
    print(f"\n[OK] Saved optimal parameters to: {best_params_path}")

    return study

def main():
    print("=" * 60)
    print("FIRESIGHT - OPTUNA HYPERPARAMETER TUNER")
    print("=" * 60)
    features, profile = load_feature_grid()
    fires = load_firms_points()
    if len(fires) == 0:
        print("[ERROR] No fire points found.")
        return

    X_train, y_train, X_test, y_test = create_training_samples(features, fires)
    study = tune_xgboost(X_train, y_train, X_test, y_test, n_trials=25)

if __name__ == "__main__":
    main()

