
import os
from dotenv import load_dotenv
import streamlit as st
import pandas as pd
import plotly.express as px
from sqlalchemy import create_engine
from urllib.parse import quote_plus
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score
import plotly.express as px
import numpy as np

# ---------- DB Connection ----------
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
        # unwrap SQLAlchemy connection to a raw psycopg2 connection
        raw_conn = conn.connection
        df = pd.read_sql(query, raw_conn)
    return df
# ---------- Page Config ----------
st.set_page_config(page_title="🏥 HealthFlow Analytics", layout="wide")

# ---------- Load Data ----------
df = load_data()

# ---------- Sidebar Filters ----------
st.sidebar.header("🔍 Filters")
hospital = st.sidebar.selectbox("Hospital", ["All"] + sorted(df["hospital"].dropna().unique().tolist()))
gender = st.sidebar.selectbox("Gender", ["All"] + sorted(df["gender"].dropna().unique().tolist()))
diagnosis = st.sidebar.selectbox("Diagnosis", ["All"] + sorted(df["diagnosis"].dropna().unique().tolist()))

filtered = df.copy()
if hospital != "All": filtered = filtered[filtered["hospital"] == hospital]
if gender != "All": filtered = filtered[filtered["gender"] == gender]
if diagnosis != "All": filtered = filtered[filtered["diagnosis"] == diagnosis]

# ---------- Tabs ----------
tab1, tab2, tab3 = st.tabs(["📊 Overview", "🏥 Hospital Insights", "🤖 ML Predictor"])

# ---------- KPI Cards ----------
with tab1:
    st.markdown("### 🩺 Overview Metrics")
    c1, c2, c3 = st.columns(3)
    c1.metric("Total Patients", f"{len(filtered):,}")
    c2.metric("Avg Bill", f"${filtered['bill_amount'].mean():,.2f}")
    c3.metric("Avg Stay (Days)", round(filtered["stay_duration_days"].mean(), 1))

    # Plotly chart: bills by gender
    fig_gender = px.bar(filtered.groupby("gender", as_index=False)["bill_amount"].mean(),
                        x="gender", y="bill_amount", color="gender",
                        title="Average Bill by Gender")
    st.plotly_chart(fig_gender, use_container_width=True)

# ---------- Hospital Insights ----------
with tab2:
    st.markdown("### 💸 Top 10 Hospitals by Total Billing")
    top_hosp = filtered.groupby("hospital")["bill_amount"].sum().nlargest(10).reset_index()
    fig_top = px.bar(top_hosp, x="hospital", y="bill_amount",
                     title="Top Hospitals by Total Billing",
                     color="bill_amount", color_continuous_scale="teal")
    st.plotly_chart(fig_top, use_container_width=True)

    st.markdown("### 🧬 Avg Bill per Diagnosis")
    diag = filtered.groupby("diagnosis")["bill_amount"].mean().nlargest(10).reset_index()
    fig_diag = px.bar(diag, x="diagnosis", y="bill_amount",
                      title="Avg Bill per Diagnosis", color="diagnosis")
    st.plotly_chart(fig_diag, use_container_width=True)

    st.download_button("⬇️ Download Filtered Data as CSV",
                       data=filtered.to_csv(index=False).encode("utf-8"),
                       file_name="filtered_health_data.csv",
                       mime="text/csv")

# ---------- Placeholder for ML Predictor ----------
with tab3:
    st.markdown("🚧 **Coming Next:** Predict Expected Billing using ML regression model.")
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

    # # ---------------- STREAMLIT UI ---------------- 
    # st.set_page_config(page_title="🧠 ML Predictor - HealthFlow", layout="wide")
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

    # # ----------- LIVE PREDICTION -------------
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
