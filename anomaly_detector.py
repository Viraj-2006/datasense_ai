import pandas as pd
import numpy as np


def detect_anomalies(df):
    """
    Detect anomalies in numeric columns using IQR method.
    Returns a summary of anomalies found.
    """
    numeric_cols = df.select_dtypes(include="number").columns.tolist()
    date_cols = [col for col in df.columns
                 if "date" in col.lower() or "time" in col.lower()]
    numeric_cols = [col for col in numeric_cols if col not in date_cols]

    if not numeric_cols:
        return {"anomalies": [], "total_anomalies": 0, "summary": []}

    anomaly_rows = set()
    summary = []

    for col in numeric_cols:
        Q1 = df[col].quantile(0.25)
        Q3 = df[col].quantile(0.75)
        IQR = Q3 - Q1

        lower_fence = Q1 - (1.5 * IQR)
        upper_fence = Q3 + (1.5 * IQR)

        # find rows outside fences
        outliers = df[(df[col] < lower_fence) | (df[col] > upper_fence)]

        if len(outliers) > 0:
            anomaly_rows.update(outliers.index.tolist())
            summary.append({
                "column": col,
                "count": len(outliers),
                "lower_fence": round(lower_fence, 2),
                "upper_fence": round(upper_fence, 2),
                "min_outlier": round(outliers[col].min(), 2),
                "max_outlier": round(outliers[col].max(), 2),
            })

    # get the actual anomalous rows
    anomaly_df = df.loc[list(anomaly_rows)].head(10)  # max 10 rows to display
    anomalies = anomaly_df.to_dict(orient="records")

    # round floats for display
    for row in anomalies:
        for key, val in row.items():
            if isinstance(val, float):
                row[key] = round(val, 2)

    return {
        "anomalies": anomalies,
        "column_names": df.columns.tolist(),
        "total_anomalies": len(anomaly_rows),
        "summary": summary,
        "total_rows": len(df)
    }