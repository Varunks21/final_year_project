from fileanalysismodel import read_file_to_df, compute_metrics
from generating_scenario_model import generate_scenarios
from get_sector_wise_company_model import get_symbols_by_sector, predict
from rank_companies_model import rank_companies
import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from generate_report import generate_report

st.set_page_config(page_title="Financial Analysis & Scenario App", layout="wide")
st.title("AI ACQUISITION PLANNING & SCENARIO GENERATION")

# --- File upload and analysis ---
uploaded_file = st.file_uploader("Upload your financial transaction file (CSV or Excel/JSON)")

if uploaded_file:
    # Step 1: Read file into dataframe using your model
    df = read_file_to_df(uploaded_file)

    # Step 2: Compute metrics
    metrics = compute_metrics(df)
    st.session_state["metrics"] = metrics  

    st.subheader("Computed Financial Metrics")
    st.json(metrics)

    st.subheader("Sample Data (from metrics)")
    st.dataframe(pd.DataFrame(metrics.get("sample_data", [])).head(20))

    # Step 3: Ensure datetime and derived columns
    df["date"] = pd.to_datetime(df["date"], errors="coerce")

    if "year" not in df.columns:
        df["year"] = df["date"].dt.year
    if "month" not in df.columns:
        df["month"] = df["date"].dt.to_period("M").astype(str)
    if "quarter" not in df.columns:
        df["quarter"] = df["date"].dt.to_period("Q").astype(str)
    if "signed_amount" not in df.columns:
        df["signed_amount"] = df.apply(
            lambda row: row["amount"] if row["direction"] == "in" else -row["amount"], axis=1
        )

    # Sidebar filters
    st.sidebar.header("Filters")
    year_filter = st.sidebar.multiselect("Select Year", sorted(df["year"].dropna().unique()))
    category_filter = st.sidebar.multiselect("Select Category", df["category"].unique())

    filtered_df = df.copy()
    if year_filter:
        filtered_df = filtered_df[filtered_df["year"].isin(year_filter)]
    if category_filter:
        filtered_df = filtered_df[filtered_df["category"].isin(category_filter)]

    st.subheader("Filtered Sample Data")
    st.dataframe(filtered_df.head(20))

    # --- Charts ---
    st.subheader("📈 Financial Visualizations")

    col1, col2 = st.columns(2)

    with col1:
        monthly_flow = filtered_df.groupby("month")["signed_amount"].sum()
        fig, ax = plt.subplots(figsize=(6, 4))
        monthly_flow.plot(kind="line", marker="o", ax=ax)
        ax.set_title("Net Cash Flow Over Time")
        ax.set_xlabel("Month")
        ax.set_ylabel("Cash Flow")
        plt.xticks(rotation=45)
        st.pyplot(fig)

    with col2:
        expense_df = filtered_df[filtered_df["direction"] == "out"]
        if not expense_df.empty:
            category_split = expense_df.groupby("category")["signed_amount"].sum().abs()
            fig, ax = plt.subplots(figsize=(6, 6))
            category_split.plot(kind="pie", autopct="%1.1f%%", ax=ax)
            ax.set_ylabel("")
            ax.set_title("Expense Distribution by Category")
            st.pyplot(fig)

    st.subheader("Quarterly Net Flow")
    quarterly = filtered_df.groupby("quarter")["signed_amount"].sum()
    fig, ax = plt.subplots(figsize=(10, 5))
    quarterly.plot(kind="bar", color="skyblue", ax=ax)
    ax.set_title("Quarterly Net Flow")
    ax.set_xlabel("Quarter")
    ax.set_ylabel("Net Amount")
    st.pyplot(fig)

    st.subheader("Category-wise Trends")
    cat_trends = filtered_df.groupby(["month", "category"])["signed_amount"].sum().unstack().fillna(0)
    fig, ax = plt.subplots(figsize=(12, 6))
    cat_trends.plot(ax=ax)
    ax.set_title("Category Trends Over Time")
    plt.xticks(rotation=45)
    st.pyplot(fig)

else:
    st.info("👆 Upload a dataset (CSV, Excel, or JSON) to see the dashboard.")

# --- Scenario generation ---
st.subheader("💡 Generate Business Collaboration Scenarios")
company_name = st.text_input("Enter the name of your company")
sector = st.text_input("Enter the sector (e.g., Technology, Healthcare)")
description = st.text_area("Describe your company's business")
scenarios=''
if st.button("Generate Scenarios") and sector and description:
    scenarios = generate_scenarios(sector, description)
    st.session_state["company_name"] = company_name
    st.session_state["sector"] = sector
    st.session_state["description"] = description
    st.session_state["scenarios"] = scenarios
    st.subheader("Generated Scenarios")
    st.write(scenarios)

# --- Sector-wise company prediction ---
st.subheader("🔍 Predict Companies in Sector")
intested_sector = st.text_input("Enter the sector you want to go with")
selected_scenario = st.text_area("Give the scenario you want to go with")

if st.button("Select Scenario"):
    st.session_state["intested_sector"] = intested_sector
    st.session_state["selected_scenario"] = selected_scenario

if "intested_sector" in st.session_state:
    all_companies = get_symbols_by_sector(st.session_state["intested_sector"])
    st.session_state["all_companies"] = all_companies

    mode = st.selectbox("Select prediction mode", ["high_growth", "loss_high_cap", "profitable"])
    threshold = st.number_input("Enter your threshold", value=0)

    if st.button("Predict"):
        predicted_companies = predict(all_companies, mode, st.session_state["intested_sector"], threshold)
        st.session_state["mode"] = mode
        st.session_state["threshold"] = threshold
        st.session_state["predicted_companies"] = predicted_companies
        st.subheader("Predicted Companies")
        st.write(predicted_companies)

# --- Rank companies ---
st.subheader("🏆 Rank Companies for Acquisition")
metrics = st.session_state.get("metrics", {})

bank_balance = st.number_input("Enter your company's bank balance", value=0)
yearly_expenditure = st.number_input("Enter your company's yearly expenditure", value=0)
metrics["bank_balance"] = bank_balance
metrics["yearly_expenditure"] = yearly_expenditure
st.session_state["metrics"] = metrics
st.write(metrics)


if st.button("Rank Companies") and "predicted_companies" in st.session_state:
    ranked = rank_companies(
        st.session_state.get("mode"),
        st.session_state.get("predicted_companies", []),
        st.session_state.get("company_name", ""),
        st.session_state.get("description", ""),
        st.session_state.get("selected_scenario", ""),
        st.session_state.get("metrics", "")
    )
    st.session_state["ranked"] = ranked
    st.subheader("Ranked Companies")
    st.write(ranked)
session_data = {
        "company_name": company_name,
        "sector": sector,
        "description": description,
        "scenario": selected_scenario,  # fallback
        "scenarios_full": st.session_state.get("scenarios"),
        "metrics": st.session_state.get("metrics"),
        "companies":st.session_state.get("predicted_companies"),     # expected: list[dict] or DataFrame-like
        "ranked_companies": st.session_state.get("ranked"), # expected: list[dict] or DataFrame-like
        # "bank_balance": bank_balance,
        # "yearly_expenditure": yearly_expenditure
        # "charts": charts
    }
# if st.button("Generate Report"):
#     generate_report(session_data)