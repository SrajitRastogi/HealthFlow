import pandas as pd
import os
from dotenv import load_dotenv


load_dotenv()


RAW_DATA_PATH = os.getenv("RAW_DATA_PATH")
HOSPITAL_DATA_PATH = os.getenv("HOSPITAL_DATA_PATH")

def extract_healthcare():
    
    if not os.path.exists(RAW_DATA_PATH):
        raise FileNotFoundError(f"❌ Healthcare data file not found: {RAW_DATA_PATH}")
   
 

    healthcare_df = pd.read_csv(RAW_DATA_PATH)
    healthcare_df.columns = healthcare_df.columns.str.strip().str.lower().str.replace(" ", "_")

    # --- Basic cleaning ---
    df = healthcare_df.rename(columns={
        'name': 'patient_name',
        'medical_condition': 'diagnosis',
        'date_of_admission': 'admission_date',
        'discharge_date': 'discharge_date',
        'insurance_provider': 'insurer',
        'billing_amount': 'bill_amount',
        'test_results': 'test_result'
    })

    # --- Drop missing key fields ---
    df = df.dropna(subset=['patient_name', 'diagnosis', 'hospital', 'bill_amount'])

    # --- Type conversions ---
    df['age'] = df['age'].fillna(df['age'].median()).astype(int)
    df['bill_amount'] = df['bill_amount'].astype(float)

    # --- Standardize text fields ---
    df['gender'] = df['gender'].str.capitalize()
    df['hospital'] = df['hospital'].str.strip().str.title()
    df['insurer'] = df['insurer'].str.strip().str.title()

    # --- Create synthetic patient_id for easier joins later ---
    df.insert(0, 'patient_id', range(1, len(df) + 1))

    # --- Select relevant columns for the pipeline ---
    healthcare_df = df[['patient_id', 'patient_name', 'age', 'gender', 'diagnosis','hospital', 'insurer', 'bill_amount', 'admission_date','discharge_date', 'admission_type', 'test_result']]

    print(f"✅ Healthcare data extracted: {healthcare_df.shape[0]} records, {healthcare_df.shape[1]} columns")
    return healthcare_df
