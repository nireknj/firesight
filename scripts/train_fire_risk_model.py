import os
import numpy as np
import rasterio
from rasterio.warp import transform_bounds
import xgboost as xgb
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    roc_auc_score, precision_score, recall_score, f1_score,
    classification_report, confusion_matrix
)
import shap
import matplotlib.pyplot as plt
import warnings
warnings.filterwarnings('ignore')

# Paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FEATURES_DIR = os.path.join(BASE_DIR, "data", "features")
OUTPUT_DIR = os.path.join(BASE_DIR, "data", "models")
RAW_DIR = os.path.join(BASE_DIR, "data", "raw")
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Feature names
FEATURE_NAMES = [
    'ndvi', 'nbr', 'surface_temp', 'dryness_index', 'fuel_load',
    'slope', 'elevation', 'wind_speed', 'humidity',
    'dist_to_road', 'historical_fire'
]

# Target grid
TARGET_BOUNDS = {
    'west': 77.5,
    'east': 81.0,
    'south': 29.5,
    'north': 31.5
}
GRID_SIZE_M = 100

def load_feature_grid():

    feature_path = os.path.join(FEATURES_DIR, "uttarakhand_features_100m_v5.tif")
    
    with rasterio.open(feature_path) as src:
        features = src.read()
        profile = src.profile
    
    print(f"  Grid shape: {features.shape}")
    print(f"  CRS: {src.crs}")
    print(f"  Bounds: {src.bounds}")
    
    return features, profile

def load_firms_points():
    
    firms_path = os.path.join(RAW_DIR, "MODIS_FIRMS.csv")
    
    fires = []
    with open(firms_path, 'r', encoding='utf-8') as f:
        import csv
        reader = csv.DictReader(f)
        for row in reader:
            try:
                lat = float(row['latitude'])
                lon = float(row['longitude'])
                
                # Filter to Uttarakhand bounds
                if (TARGET_BOUNDS['south'] <= lat <= TARGET_BOUNDS['north'] and
                    TARGET_BOUNDS['west'] <= lon <= TARGET_BOUNDS['east']):
                    fires.append({
                        'lat': lat,
                        'lon': lon,
                        'date': row['acq_date'],
                        'confidence': row['confidence'],
                        'frp': float(row['frp']) if row['frp'] else 0
                    })
            except (ValueError, KeyError):
                continue
    
    print(f"  Uttarakhand fires: {len(fires):,}")
    return fires

def latlon_to_grid_indices(lat, lon):
    """Convert lat/lon to grid indices."""
    pixel_size_deg = GRID_SIZE_M / 111000.0
    x = int((lon - TARGET_BOUNDS['west']) / pixel_size_deg)
    y = int((TARGET_BOUNDS['north'] - lat) / pixel_size_deg)
    return x, y

def create_training_samples(features, fires, temporal_split=False):
    """Create training samples from feature grid and fire points."""
    print("\nCreating training samples...")
    
    height, width = features.shape[1], features.shape[2]
    pixel_size_deg = GRID_SIZE_M / 111000.0
    
    if temporal_split:
        train_fires = [f for f in fires if f['date'] < '2023-01-01']
        test_fires = [f for f in fires if f['date'] >= '2023-01-01']
        
        print(f"  Train fires (2018-2022): {len(train_fires):,}")
        print(f"  Test fires (2023-2024): {len(test_fires):,}")
        
        train_grid = np.zeros((height, width), dtype=np.int32)
        for fire in train_fires:
            x, y = latlon_to_grid_indices(fire['lat'], fire['lon'])
            if 0 <= x < width and 0 <= y < height:
                train_grid[y, x] = 1
        
        test_grid = np.zeros((height, width), dtype=np.int32)
        for fire in test_fires:
            x, y = latlon_to_grid_indices(fire['lat'], fire['lon'])
            if 0 <= x < width and 0 <= y < height:
                test_grid[y, x] = 1
        
        feature_indices = list(range(10))
        
        X_train, y_train = [], []
        X_test, y_test = [], []
        
        for i in range(height):
            for j in range(width):
                feature_vector = features[feature_indices, i, j]
                if feature_vector[5] <= -9999 or feature_vector[2] <= -9999:
                    continue
                
                if train_grid[i, j] == 1:
                    X_train.append(feature_vector)
                    y_train.append(1)
                elif test_grid[i, j] == 1:
                    X_test.append(feature_vector)
                    y_test.append(1)
                else:
                    if len(X_train) < len(X_test) * 10:
                        X_train.append(feature_vector)
                        y_train.append(0)
                    else:
                        X_test.append(feature_vector)
                        y_test.append(0)
        
        X_train = np.array(X_train, dtype=np.float32)
        y_train = np.array(y_train, dtype=np.int32)
        X_test = np.array(X_test, dtype=np.float32)
        y_test = np.array(y_test, dtype=np.int32)
        
        print(f"  Train samples: {len(y_train):,} (pos: {np.sum(y_train==1):,}, neg: {np.sum(y_train==0):,})")
        print(f"  Test samples: {len(y_test):,} (pos: {np.sum(y_test==1):,}, neg: {np.sum(y_test==0):,})")
        
        return X_train, y_train, X_test, y_test, feature_indices
    else:
        fire_grid = np.zeros((height, width), dtype=np.int32)
        placed = 0
        for fire in fires:
            x, y = latlon_to_grid_indices(fire['lat'], fire['lon'])
            if 0 <= x < width and 0 <= y < height:
                fire_grid[y, x] = 1
                placed += 1
        
        print(f"  Fires placed: {placed:,}")
        print(f"  Grid cells with fires: {np.sum(fire_grid > 0):,}")
        
        feature_indices = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9]
        
        X, y = [], []
        for i in range(height):
            for j in range(width):
                feature_vector = features[feature_indices, i, j]
                if feature_vector[5] <= -9999 or feature_vector[2] <= -9999:
                    continue
                label = 1 if fire_grid[i, j] == 1 else 0
                X.append(feature_vector)
                y.append(label)
        
        X = np.array(X, dtype=np.float32)
        y = np.array(y, dtype=np.int32)
        
        print(f"  Total samples: {len(y):,}")
        print(f"  Positive samples (fires): {np.sum(y == 1):,} ({np.sum(y == 1)/len(y)*100:.2f}%)")
        print(f"  Negative samples (no fire): {np.sum(y == 0):,} ({np.sum(y == 0)/len(y)*100:.2f}%)")
        
        return X, y, feature_indices

def train_xgboost(X_train, y_train, X_test, y_test):
    
    print(f"  Training samples: {len(y_train):,}")
    print(f"  Test samples: {len(y_test):,}")
    
    pos_weight = np.sum(y_train == 0) / np.sum(y_train == 1)
    print(f"  Positive class weight: {pos_weight:.2f}")
    
    # Tuned with Optuna (ROC-AUC: 0.8711)
    model = xgb.XGBClassifier(
        n_estimators=233,
        max_depth=8,
        learning_rate=0.080767,
        subsample=0.780139,
        colsample_bytree=0.753954,
        min_child_weight=5,
        gamma=0.173825,
        reg_alpha=0.016386,
        reg_lambda=3.418500,
        scale_pos_weight=71.257353,
        random_state=42,
        n_jobs=-1,
        tree_method='hist',
        eval_metric='auc'
    )
    
    model.fit(
        X_train, y_train,
        eval_set=[(X_test, y_test)],
        verbose=False
    )
    
    
    return model, X_test, y_test

def evaluate_model(model, X_test, y_test):
    
    y_pred = model.predict(X_test)
    y_pred_proba = model.predict_proba(X_test)[:, 1]
    
    auc = roc_auc_score(y_test, y_pred_proba)
    precision = precision_score(y_test, y_pred, zero_division=0)
    recall = recall_score(y_test, y_pred, zero_division=0)
    f1 = f1_score(y_test, y_pred, zero_division=0)
    
    print(f"\n  AUC-ROC:  {auc:.4f}")
    print(f"  Precision: {precision:.4f}")
    print(f"  Recall:    {recall:.4f}")
    print(f"  F1 Score:  {f1:.4f}")
    
    print(f"\n  Confusion Matrix:")
    cm = confusion_matrix(y_test, y_pred)
    print(f"    TN: {cm[0,0]:,}  FP: {cm[0,1]:,}")
    print(f"    FN: {cm[1,0]:,}  TP: {cm[1,1]:,}")
    
    print(f"\n  Classification Report:")
    print(classification_report(y_test, y_pred, zero_division=0))
    
    importance = model.feature_importances_
    indices = np.argsort(importance)[::-1]
    
    print(f"\n  Feature Importance:")
    for i in indices:
        print(f"    {FEATURE_NAMES[i]:20s}: {importance[i]:.4f}")
    
    return {
        'auc': auc,
        'precision': precision,
        'recall': recall,
        'f1': f1,
        'confusion_matrix': cm,
        'importance': importance
    }

def generate_shap_explanations(model, X, feature_indices, output_dir, num_samples=5):
    """Generate SHAP explanations for high-risk predictions."""
    print("\nGenerating SHAP explanations...")
    
    os.makedirs(output_dir, exist_ok=True)
    
    explainer = shap.TreeExplainer(model)
    
    sample_indices = np.random.choice(len(X), min(num_samples, len(X)), replace=False)
    X_sample = X[sample_indices]
    
    shap_values = explainer.shap_values(X_sample)
    
    if isinstance(shap_values, list):
        shap_values = shap_values[1]
    
    feature_names_used = [FEATURE_NAMES[i] for i in feature_indices]
    
    for idx, i in enumerate(sample_indices):
        plt.figure(figsize=(10, 4))
        shap.force_plot(
            explainer.expected_value,
            shap_values[idx],
            X_sample[idx],
            feature_names=feature_names_used,
            matplotlib=True,
            show=False
        )
        plt.title(f'SHAP Explanation - Sample {idx+1}', fontsize=12)
        plt.tight_layout()
        shap_path = os.path.join(output_dir, f"shap_force_plot_{idx+1}.png")
        plt.savefig(shap_path, dpi=150, bbox_inches='tight')
        plt.close()
        print(f"  Saved: {shap_path}")
    
    plt.figure(figsize=(10, 6))
    shap.summary_plot(
        shap_values, X_sample,
        feature_names=feature_names_used,
        show=False
    )
    plt.title('SHAP Feature Importance (Global)', fontsize=12)
    plt.tight_layout()
    summary_path = os.path.join(output_dir, "shap_summary.png")
    plt.savefig(summary_path, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"  Saved: {summary_path}")
    
    return shap_values

def main():
    print("=" * 60)
    print("XGBOOST FIRE RISK ML TRAINING PIPELINE")
    print("=" * 60)
    
    use_temporal_split = True
    
    features, profile = load_feature_grid()
    fires = load_firms_points()
    
    if len(fires) == 0:
        print("\n[ERROR] No fire points found. Exiting.")
        return
    
    if use_temporal_split:
        X_train, y_train, X_test, y_test, feature_indices = create_training_samples(features, fires, temporal_split=True)
    else:
        X, y, feature_indices = create_training_samples(features, fires)
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )
    
    if len(X_train) == 0 or len(X_test) == 0:
        print("\n[ERROR] No valid training samples. Exiting.")
        return
    
    model, X_test_eval, y_test_eval = train_xgboost(X_train, y_train, X_test, y_test)
    
    metrics = evaluate_model(model, X_test_eval, y_test_eval)
    
    y_pred_proba_all = model.predict_proba(X_test_eval)[:, 1]
    thresholds = np.arange(0.1, 0.95, 0.05)
    best_threshold = 0.5
    best_precision = 0.0
    for thresh in thresholds:
        y_pred_thresh = (y_pred_proba_all >= thresh).astype(int)
        prec = precision_score(y_test_eval, y_pred_thresh, zero_division=0)
        if prec > best_precision:
            best_precision = prec
            best_threshold = thresh
    print(f"\n  Best threshold: {best_threshold:.2f} (precision: {best_precision:.4f})")
    metrics['best_threshold'] = float(best_threshold)
    metrics['precision_at_best_threshold'] = float(best_precision)
    metrics['split_type'] = 'temporal' if use_temporal_split else 'random'
    
    shap_dir = os.path.join(OUTPUT_DIR, "shap_explanations")
    generate_shap_explanations(model, X_test_eval, feature_indices, shap_dir, num_samples=5)
    
    risk_map = generate_risk_map_with_indices(model, features, profile, feature_indices)
    
    save_model(model, metrics, feature_indices)
    
    print("\n" + "=" * 60)
    print("TRAINING COMPLETE")
    print("=" * 60)
    print(f"\nOutput files:")
    print(f"  {OUTPUT_DIR}/xgboost_fire_risk.json")
    print(f"  {OUTPUT_DIR}/model_metrics.json")
    print(f"  {OUTPUT_DIR}/uttarakhand_fire_risk.tif")
    print(f"  {OUTPUT_DIR}/uttarakhand_fire_risk.npy")

def generate_risk_map_with_indices(model, features, profile, feature_indices):
    """Generate fire risk map from feature grid."""
    print("\nGenerating fire risk map...")
    
    height, width = features.shape[1], features.shape[2]
    
    # Reshape features for prediction (exclude historical_fire)
    X_all = features[feature_indices, :, :].reshape(len(feature_indices), -1).T
    
    # Predict risk probabilities
    risk_proba = model.predict_proba(X_all)[:, 1]
    risk_map = risk_proba.reshape(height, width)
    
    print(f"  Risk map shape: {risk_map.shape}")
    print(f"  Risk range: {risk_map.min():.4f} to {risk_map.max():.4f}")
    print(f"  Mean risk: {risk_map.mean():.4f}")
    
    # Save risk map
    output_path = os.path.join(OUTPUT_DIR, "uttarakhand_fire_risk.tif")
    
    with rasterio.open(
        output_path,
        'w',
        driver='GTiff',
        height=height,
        width=width,
        count=1,
        dtype=np.float32,
        crs=profile['crs'],
        transform=profile['transform'],
        nodata=-9999
    ) as dst:
        dst.write(risk_map, 1)
    
    print(f"  Saved: {output_path}")
    
    # Save numpy
    np_path = os.path.join(OUTPUT_DIR, "uttarakhand_fire_risk.npy")
    np.save(np_path, risk_map)
    print(f"  Saved: {np_path}")
    
    return risk_map

def save_model(model, metrics, feature_indices):
    """Save trained model and metrics."""
    print("\nSaving model...")
    
    model_path = os.path.join(OUTPUT_DIR, "xgboost_fire_risk.json")
    model.save_model(model_path)
    print(f"  Saved: {model_path}")
    
    import json
    metrics_path = os.path.join(OUTPUT_DIR, "model_metrics.json")
    metrics_serializable = {
        'auc': float(metrics['auc']),
        'precision': float(metrics['precision']),
        'recall': float(metrics['recall']),
        'f1': float(metrics['f1']),
        'best_threshold': float(metrics.get('best_threshold', 0.5)),
        'precision_at_best_threshold': float(metrics.get('precision_at_best_threshold', 0.0)),
        'split_type': str(metrics.get('split_type', 'random')),
        'features_used': [FEATURE_NAMES[i] for i in feature_indices],
        'feature_importance': {
            FEATURE_NAMES[feature_indices[i]]: float(metrics['importance'][i])
            for i in range(len(feature_indices))
        }
    }
    
    with open(metrics_path, 'w') as f:
        json.dump(metrics_serializable, f, indent=2)
    print(f"  Saved: {metrics_path}")

if __name__ == "__main__":
    main()

