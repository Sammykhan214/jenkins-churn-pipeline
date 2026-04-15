"""
Validates model against minimum performance thresholds.
Returns exit code 1 (failure) if thresholds not met.
"""
import joblib
import pandas as pd
import json
import sys
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score

def validate_model(
    model_path='models/churn_model.pkl',
    test_data_path='data/churn_data.csv',
    min_accuracy=0.75,
    min_precision=0.70,
    min_recall=0.65
):
    """Validate model performance against thresholds"""
    
    print("🔍 VALIDATION PHASE")
    print("=" * 50)
    
    # Load model
    print(f"\n📦 Loading model from {model_path}")
    model = joblib.load(model_path)
    
    # Load data
    df = pd.read_csv(test_data_path)
    
    # Same feature engineering as train.py
    df = pd.get_dummies(df, columns=['contract_type'], prefix='contract')
    feature_cols = ['tenure_months', 'monthly_charges', 'total_charges', 
                    'num_support_tickets', 'avg_monthly_usage_gb', 'payment_delay_days',
                    'contract_Month-to-month', 'contract_One year', 'contract_Two year']
    
    X = df[feature_cols]
    y = df['churn']
    
    # Predict
    y_pred = model.predict(X)
    
    # Calculate metrics
    metrics = {
        'accuracy': accuracy_score(y, y_pred),
        'precision': precision_score(y, y_pred),
        'recall': recall_score(y, y_pred),
        'f1_score': f1_score(y, y_pred)
    }
    
    print(f"\n📊 Validation Metrics:")
    print(f"   Accuracy:  {metrics['accuracy']:.3f} (threshold: {min_accuracy})")
    print(f"   Precision: {metrics['precision']:.3f} (threshold: {min_precision})")
    print(f"   Recall:    {metrics['recall']:.3f} (threshold: {min_recall})")
    
    # Check thresholds
    passed = True
    failures = []
    
    if metrics['accuracy'] < min_accuracy:
        passed = False
        failures.append(f"accuracy ({metrics['accuracy']:.3f} < {min_accuracy})")
    if metrics['precision'] < min_precision:
        passed = False
        failures.append(f"precision ({metrics['precision']:.3f} < {min_precision})")
    if metrics['recall'] < min_recall:
        passed = False
        failures.append(f"recall ({metrics['recall']:.3f} < {min_recall})")
    
    if passed:
        print("\n✅ VALIDATION PASSED - Model meets all thresholds")
        return 0
    else:
        print(f"\n❌ VALIDATION FAILED - {'; '.join(failures)}")
        return 1

if __name__ == "__main__":
    exit_code = validate_model()
    sys.exit(exit_code)  # This will fail the Jenkins build if validation fails