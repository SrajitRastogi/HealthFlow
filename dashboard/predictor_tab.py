import os
from dotenv import load_dotenv
import streamlit as st
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score
import plotly.express as px
from sqlalchemy import create_engine
from urllib.parse import quote_plus

# ---------------- CONNECT TO POSTGRES ----------------

load_dotenv()

user = os.getenv("DB_USER")
password = os.getenv("DB_PASSWORD")
host = os.getenv("DB_HOST")
port = os.getenv("DB_PORT")
db = os.getenv("DB_NAME")

password_encoded = quote_plus(password)
engine = create_engine(f"postgresql+psycopg2://{user}:{password_encoded}@{host}:{port}/{db}")

@st.cache_data
def load_data():
    query = "SELECT * FROM curated_health_data"
    with engine.connect() as conn:
        raw_conn = conn.connection
        df = pd.read_sql(query, raw_conn)
    return df

# ---------------- TRAIN MODEL ----------------
@st.cache_resource
def train_model(df):
    df = df.select_dtypes(include=[np.number]).dropna()
    X = df.drop(columns=["bill_amount"])
    y = df["bill_amount"]

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    model = RandomForestRegressor(n_estimators=100, random_state=42)
    model.fit(X_train, y_train)

    preds = model.predict(X_test)
    mae = mean_absolute_error(y_test, preds)
    r2 = r2_score(y_test, preds)

    feature_importance = pd.DataFrame({
        "feature": X.columns,
        "importance": model.feature_importances_
    }).sort_values(by="importance", ascending=False)

    return model, mae, r2, feature_importance

# ---------------- STREAMLIT UI ----------------
st.set_page_config(page_title="🧠 ML Predictor - HealthFlow", layout="wide")
st.title("🧠 ML Predictor – Predict Hospital Bills")

df = load_data()
st.info(f"Dataset loaded: {len(df)} rows")

model, mae, r2, feature_importance = train_model(df)

c1, c2 = st.columns(2)
c1.metric("Mean Absolute Error", f"${mae:,.2f}")
c2.metric("R² Score", f"{r2:.3f}")

st.subheader("Feature Importance")
fig_imp = px.bar(feature_importance, x="importance", y="feature", orientation="h", color="importance")
st.plotly_chart(fig_imp, use_container_width=True)

# ----------- LIVE PREDICTION -------------
st.subheader("🔮 Predict a Bill")

numeric_cols = df.select_dtypes(include=[np.number]).columns.drop("bill_amount")

user_input = {}
cols = st.columns(3)
for i, col in enumerate(numeric_cols):
    user_input[col] = cols[i % 3].number_input(col, value=float(df[col].mean()), format="%.2f")

if st.button("Predict Bill"):
    input_df = pd.DataFrame([user_input])
    pred = model.predict(input_df)[0]
    st.success(f"💰 Predicted Bill Amount: ${pred:,.2f}")
