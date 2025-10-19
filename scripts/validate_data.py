import os
from dotenv import load_dotenv
import pandas as pd
import json
from datetime import datetime

load_dotenv()

PROCESSED_DATA_PATH = os.getenv("PROCESSED_DATA_PATH")
VALIDATION_PATH = os.getenv("VALIDATION_PATH")

def validate_curated_data():
   

    print("\n🚦 Running lightweight data validation...")
    df = pd.read_csv(PROCESSED_DATA_PATH)

    report = {
        "timestamp": datetime.now().isoformat(),
        "total_rows": len(df),
        "checks": {}
    }

    def add_check(name, condition, desc=""):
        result = bool(condition)
        report["checks"][name] = {"desc": desc, "passed": result}
        if not result:
            print(f"❌ {name} failed → {desc}")
        return result

    # === Core checks ===
    add_check("non_null_diagnosis", df["diagnosis"].notna().all(), "No missing diagnosis values")
    add_check("non_null_hospital", df["hospital"].notna().all(), "No missing hospital names")
    add_check("non_null_gender", df["gender"].notna().all(), "No missing gender values")
    add_check("bill_positive", (df["bill_amount"] > 0).all(), "All bills positive")
    add_check("stay_duration_positive", (df["stay_duration_days"] >= 1).all(), "Stay ≥ 1 day")
    add_check("unique_patient_hash", df["patient_hash"].is_unique, "Each patient_hash unique")

    if "gender" in df.columns:
        add_check("valid_gender_values",set(df["gender"].unique()).issubset({"Male", "Female"}),"Gender limited to Male/Female")

    # === Summary ===
    passed = sum(c["passed"] for c in report["checks"].values())
    failed = sum(not c["passed"] for c in report["checks"].values())
    report["summary"] = {"passed": passed, "failed": failed}

    with open("/Users/srajitrastogi/Desktop/HealthFlow/data/processed/validation_report.json", "w") as f:
        json.dump(report, f, indent=4)

    if failed == 0:
        print("✅ All validation checks passed successfully!")
    else:
        print(f"⚠️  {failed} checks failed — see {os.getenv(VALIDATION_PATH)}")

    return failed == 0


if __name__ == "__main__":
    validate_curated_data()
