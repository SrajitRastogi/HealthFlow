import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from dotenv import load_dotenv
import pandas as pd
import hashlib
from datetime import datetime

from scripts.extract_healthcare import extract_healthcare
from scripts.extract_hospitals import extract_hospitals


load_dotenv()

def anonymize_name(name: str) -> str:
    """Hash patient name using SHA-256 (simulate HIPAA-style anonymization)."""
    if pd.isna(name):
        return None
    return hashlib.sha256(name.encode()).hexdigest()


def transform_merge():
    # --- Step 1: Load data ---
    ehr = extract_healthcare()
    hosp = extract_hospitals()

    # --- Step 2: Merge on hospital name ---
    df = pd.merge(ehr, hosp, on="hospital", how="left")

    # --- Step 3: Clean date columns ---
    for col in ["admission_date", "discharge_date"]:
        df[col] = pd.to_datetime(df[col], errors="coerce")

    # --- Step 4: Compute stay duration ---
    df["stay_duration_days"] = (df["discharge_date"] - df["admission_date"]).dt.days
    df["stay_duration_days"] = df["stay_duration_days"].clip(lower=1)

    # --- Step 5: Derived metric: bill per day ---
    df["bill_per_day"] = (df["bill_amount"] / df["stay_duration_days"]).round(2)

    # --- Step 6: Anonymize patient name ---
    # --- Step 6: Anonymize patient name (ensure uniqueness) ---
    df.reset_index(inplace=True)  # adds a unique 'index' column
    df["patient_hash"] = (
        df["patient_name"].astype(str)
        + "_"
        + df["admission_date"].astype(str)
        + "_"
        + df["hospital"].astype(str)
        + "_"
        + df["index"].astype(str)
    ).apply(anonymize_name)

    df = df.drop(columns=["patient_name", "index"])  # drop PII + helper column


    # --- Step 7: Normalize categorical values ---
    if "admission_type" in df.columns:
        df["admission_type"] = df["admission_type"].str.title()
    if "test_result" in df.columns:
        df["test_result"] = df["test_result"].str.title()
    if "gender" in df.columns:
        df["gender"] = df["gender"].str.capitalize()

    # --- Step 8: Handle missing or invalid values ---
    median_bill = df.loc[df["bill_amount"] > 0, "bill_amount"].median()
    df["bill_amount"] = df["bill_amount"].fillna(median_bill)
    df.loc[df["bill_amount"] <= 0, "bill_amount"] = median_bill

    median_bill_per_day = df.loc[df["bill_per_day"] > 0, "bill_per_day"].median()
    df["bill_per_day"] = df["bill_per_day"].fillna(median_bill_per_day)
    df.loc[df["bill_per_day"] <= 0, "bill_per_day"] = median_bill_per_day

    # --- Step 9: Save processed output ---
    output_path = os.getenv("PROCESSED_DATA_PATH")
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    df.to_csv(output_path, index=False)
    print(f"✅ Curated dataset saved → {output_path} ({df.shape[0]} rows, {df.shape[1]} cols)")

    return df


# Local test
if __name__ == "__main__":
    df = transform_merge()
    print(df.head())
