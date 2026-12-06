from __future__ import annotations

from pathlib import Path

import pandas as pd
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier

from src.io_utils import write_json_sorted

FEATURE_COLS = ["price", "price_ratio", "user_bucket"]
TARGET_COL = "converteu"


def run_ml(input_path: Path, output_path: Path) -> None:
    df = pd.read_parquet(input_path)
    X = df[FEATURE_COLS]
    y = df[TARGET_COL]
    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.3,
        random_state=42,
        shuffle=True,
    )
    model = DecisionTreeClassifier(random_state=42)
    model.fit(X_train, y_train)
    preds = model.predict(X_test)
    acc = round(float(accuracy_score(y_test, preds)), 4)
    write_json_sorted(output_path, {"accuracy": acc})
