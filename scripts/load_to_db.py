import pandas as pd
from sqlalchemy import create_engine, text
from urllib.parse import quote_plus
import os
from dotenv import load_dotenv

load_dotenv()  # this reads key-value pairs from your .env file


def load_to_postgres(
    csv_path=os.getenv("PROCESSED_DATA_PATH"),
    user=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD"),    
    host=os.getenv("DB_HOST"),
    port=os.getenv("DB_PORT"),
    db=os.getenv("DB_NAME"),
    table_name="curated_health_data"
):
    """
    Loads the curated dataset into PostgreSQL using SQLAlchemy.
    """

    password_encoded = quote_plus(password)

    print("🚀 Connecting to PostgreSQL...")

    # ✅ Build proper SQLAlchemy URL
    db_url = f"postgresql+psycopg2://{user}:{password_encoded}@{host}:{port}/{db}"
    print("🔗 Using URL:", db_url.replace(password, "*****"))
    engine = create_engine(db_url)

    print("📦 Loading dataset...")
    df = pd.read_csv(csv_path)
    print("Read data")

    with engine.connect() as conn:
        with conn.begin():
            df.to_sql(table_name, con=conn, if_exists="replace", index=False)

        

    print(f"✅ Loaded {len(df)} rows into table '{table_name}'")

if __name__ == "__main__":
    load_to_postgres()
