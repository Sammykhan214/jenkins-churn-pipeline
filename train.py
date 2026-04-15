"""
Trains a churn prediction model with version tracking.
Each training run is reproducible via seed and timestamp.
"""
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
import joblib
import os
import json
from datetime import datetime
import argparse

def train_model(data_path='data/churn_data.csv', model_save_path='models/churn_model.pkl'):
    """Train churn prediction model and save metrics"""
    
    print("=" * 50)
    print(f"Starting training at {datetime.now().isoformat()}")
    print("=" * 50)
    
    # 1. Load data
    print(f"\n📂 Loading data from {data_path}")
    df = pd.read_csv(data_path)
    print(f"   Shape: {df.shape}")
    print(f"   Churn rate: {df['churn'].mean()*100:.1f}%")
    
    # 2. Feature engineering
    print("\n🔧 Engineering features...")
    df = pd.get_dummies(df, columns=['contract_type'], prefix='contract')
    
    feature_cols = ['tenure_months', 'monthly_charges', 'total_charges', 
                    'num_support_tickets', 'avg_monthly_usage_gb', 'payment_delay_days',
                    'contract_Month-to-month', 'contract_One year', 'contract_Two year']
    
    X = df[feature_cols]
    y = df['churn']
    
    # 3. Split data
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    print(f"   Train size: {len(X_train)}, Test size: {len(X_test)}")
    
    # 4. Train model
    print("\n🤖 Training Random Forest...")
    model = RandomForestClassifier(
        n_estimators=100,
        max_depth=10,
        random_state=42,
        n_jobs=-1
    )
    model.fit(X_train, y_train)
    
    # 5. Evaluate
    print("\n📊 Evaluating...")
    y_pred = model.predict(X_test)
    
    metrics = {
        'accuracy': float(accuracy_score(y_test, y_pred)),
        'precision': float(precision_score(y_test, y_pred)),
        'recall': float(recall_score(y_test, y_pred)),
        'f1_score': float(f1_score(y_test, y_pred)),
        'feature_importance': dict(zip(feature_cols, model.feature_importances_.tolist()))
    }
    
    print(f"   Accuracy: {metrics['accuracy']:.3f}")
    print(f"   Precision: {metrics['precision']:.3f}")
    print(f"   Recall: {metrics['recall']:.3f}")
    print(f"   F1 Score: {metrics['f1_score']:.3f}")
    
    # 6. Save model and metrics
    os.makedirs('models', exist_ok=True)
    os.makedirs('metrics', exist_ok=True)
    
    # Save model
    joblib.dump(model, model_save_path)
    print(f"\n💾 Model saved to {model_save_path}")
    
    # Save metrics with timestamp
    metrics['timestamp'] = datetime.now().isoformat()
    metrics['model_path'] = model_save_path
    
    metrics_path = f'metrics/training_metrics_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json'
    with open(metrics_path, 'w') as f:
        json.dump(metrics, f, indent=2)
    print(f"📈 Metrics saved to {metrics_path}")
    
    return metrics

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--data-path', default='data/churn_data.csv')
    parser.add_argument('--model-path', default='models/churn_model.pkl')
    args = parser.parse_args()
    
    train_model(args.data_path, args.model_path)