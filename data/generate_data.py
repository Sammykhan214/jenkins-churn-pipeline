"""
Generates synthetic telecom churn data.
Purpose: Create reproducible dataset for learning Jenkins
In real world: This would be a data extraction script from a warehouse
"""
import pandas as pd
import numpy as np
from datetime import datetime

def generate_churn_data(n_customers=5000, seed=42):
    """Generate synthetic customer churn dataset"""
    np.random.seed(seed)
    
    data = {
        'customer_id': range(1, n_customers + 1),
        'tenure_months': np.random.randint(1, 72, n_customers),
        'monthly_charges': np.random.uniform(20, 120, n_customers),
        'total_charges': np.random.uniform(100, 8000, n_customers),
        'contract_type': np.random.choice(['Month-to-month', 'One year', 'Two year'], n_customers, p=[0.5, 0.3, 0.2]),
        'num_support_tickets': np.random.poisson(2, n_customers),
        'avg_monthly_usage_gb': np.random.normal(50, 20, n_customers),
        'payment_delay_days': np.random.exponential(5, n_customers),
    }
    
    # Churn logic: high tickets + month-to-month contract + high charges
    churn_probability = (
        (data['contract_type'] == 'Month-to-month') * 0.3 +
        (data['num_support_tickets'] > 3) * 0.4 +
        (data['monthly_charges'] > 80) * 0.2 +
        (data['payment_delay_days'] > 10) * 0.1
    )
    data['churn'] = (np.random.random(n_customers) < churn_probability).astype(int)
    
    df = pd.DataFrame(data)
    
    # Add metadata for tracking
    df.attrs['generated_date'] = datetime.now().isoformat()
    df.attrs['seed'] = seed
    
    return df

if __name__ == "__main__":
    df = generate_churn_data()
    df.to_csv('data/churn_data.csv', index=False)
    print(f"✅ Generated {len(df)} records with {df['churn'].sum()} churn cases ({df['churn'].mean()*100:.1f}% churn rate)")