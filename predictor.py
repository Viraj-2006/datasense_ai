import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import r2_score, mean_absolute_error
import warnings
warnings.filterwarnings("ignore")


def select_model(n_rows):
    """Automatically pick the best model based on dataset size."""
    if n_rows < 200:
        return LinearRegression(), "Linear Regression"
    elif n_rows < 5000:
        return RandomForestRegressor(n_estimators=100, random_state=42), "Random Forest"
    else:
        try:
            from xgboost import XGBRegressor
            return XGBRegressor(random_state=42), "XGBoost"
        except ImportError:
            return RandomForestRegressor(n_estimators=100, random_state=42), "Random Forest"


def predict_trends(df):
    """
    Predict future values for numeric columns.
    Uses row index as X (time proxy) and each numeric column as Y.
    Returns predictions and model performance metrics.
    """
    numeric_cols = df.select_dtypes(include="number").columns.tolist()
    date_cols = [col for col in df.columns
                 if "date" in col.lower() or "time" in col.lower()]
    numeric_cols = [col for col in numeric_cols if col not in date_cols]

    if not numeric_cols:
        return {"predictions": [], "model_name": "N/A"}

    results = []
    model, model_name = select_model(len(df))

    # use row index as time proxy (X)
    X = np.arange(len(df)).reshape(-1, 1)

    for col in numeric_cols[:3]:   # max 3 columns
        y = df[col].values

        # train model
        model.fit(X, y)

        # predict next 10 steps
        future_X = np.arange(len(df), len(df) + 10).reshape(-1, 1)
        future_preds = model.predict(future_X)

        # evaluate on training data
        train_preds = model.predict(X)
        r2 = r2_score(y, train_preds)
        mae = mean_absolute_error(y, train_preds)

        # current trend direction
        first_pred = future_preds[0]
        last_pred = future_preds[-1]
        if last_pred > first_pred * 1.05:
            trend = "📈 Upward"
        elif last_pred < first_pred * 0.95:
            trend = "📉 Downward"
        else:
            trend = "➡️ Stable"

        results.append({
            "column": col,
            "current_mean": round(float(np.mean(y)), 2),
            "next_predicted": round(float(future_preds[0]), 2),
            "trend": trend,
            "r2_score": round(float(r2), 3),
            "mae": round(float(mae), 2),
            "confidence": "High" if r2 > 0.7 else "Medium" if r2 > 0.4 else "Low",
            "future_values": [round(float(v), 2) for v in future_preds]
        })

    return {
        "predictions": results,
        "model_name": model_name,
        "rows_used": len(df)
    }