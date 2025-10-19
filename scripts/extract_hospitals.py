import pandas as pd
import os
from dotenv import load_dotenv


load_dotenv()

HOSPITAL_DATA_PATH = os.getenv("HOSPITAL_DATA_PATH")

def extract_hospitals():
    """
    Loads and cleans the CMS hospital metadata.
    Returns a simplified DataFrame with standardized hospital info.
    """

    df = pd.read_csv(HOSPITAL_DATA_PATH, low_memory=False)
    df.columns = df.columns.str.strip().str.lower()

    print("Columns in hospital dataset:", list(df.columns)[:12])

    # --- Rename for consistency ---
    df = df.rename(columns={
        'provider id': 'hospital_id',
        'hospital name': 'hospital',
        'hospital type': 'hospital_type'
    })

    # --- Keep only relevant columns that actually exist ---
    keep_cols = [col for col in ['hospital_id', 'hospital', 'city', 'state', 'hospital_type'] if col in df.columns]
    hospital_df = df[keep_cols].drop_duplicates()

    # --- Normalize ---
    if 'hospital' in hospital_df.columns:
        hospital_df['hospital'] = hospital_df['hospital'].astype(str).str.strip().str.title()

    print(f"✅ Hospital data extracted: {hospital_df.shape[0]} records, columns = {hospital_df.columns.tolist()}")
    return hospital_df
