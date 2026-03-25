import streamlit as st
import pandas as pd
import plotly.express as px
import io

# -------------------------------------------------------------------
# APP CONFIGURATION
# -------------------------------------------------------------------
st.set_page_config(
    page_title="PMO Controlling Dashboard PRO",
    layout="wide",
    page_icon="📊"
)

st.title("📊 PMO Controlling Dashboard – PRO Version")
st.markdown("Upload the Weekly Controlling Excel Report to generate full analytics.")


# -------------------------------------------------------------------
# FILE UPLOADER
# -------------------------------------------------------------------
uploaded_file = st.file_uploader("Upload Excel file", type=["xlsx"])

if uploaded_file:

    # ---------------------------------------------------------------
    # LOAD DATA
    # ---------------------------------------------------------------
    df_raw = pd.read_excel(uploaded_file, sheet_name="Projects", engine="openpyxl")

    # First row contains headers (as in your uploaded file)
    header = df_raw.iloc[0].tolist()
    df = df_raw[1:].copy()
    df.columns = header

    # Remove fully empty columns
    df = df.dropna(axis=1, how="all")

    # Numeric conversion
    numeric_cols = [
        "Over Budget (€)",
        "Total Gross Profit (€)",
        "Remaining Expense Budget (€)",
        "Resource Cost (€)",
        "Total Gross Profit (%)",
        "Over Budget (%)",
    ]

    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    # ---------------------------------------------------------------
    # SECTION 1 — PORTFOLIO KPI
    # ---------------------------------------------------------------
    st.header("📌 Portfolio KPI Overview")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Projects", len(df))
    col2.metric("Average Over Budget (%)", f"{df['Over Budget (%)'].mean():.2f}%")
    col3.metric("Average Gross Profit (%)", f"{df['Total Gross Profit (%)'].mean():.2f}%")
    col4.metric("Total Resource Cost (€)", f"{df['Resource Cost (€)'].sum():,.2f}")

    st.divider()

    # ---------------------------------------------------------------
    # SECTION 2 — PQE COMPANY ANALYSIS
    # ---------------------------------------------------------------
    st.header("🏢 PQE Company Analysis")

    companies = df["PQE Company"].dropna().unique()
    selected_company = st.selectbox("Select PQE Company", companies)

    sub_company = df[df["PQE Company"] == selected_company]

    # Weighted KPI
    total_remaining = sub_company["Remaining Expense Budget (€)"].sum()

    overbudget_weighted = (
        sub_company["Over Budget (€)"].sum() / total_remaining
        if total_remaining != 0 else 0
    )

    grossprofit_weighted = (
        sub_company["Total Gross Profit (€)"].sum() / total_remaining
        if total_remaining != 0 else 0
    )

    colA, colB = st.columns(2)
    colA.metric("Weighted Overbudget", f"{overbudget_weighted:.2%}")
    colB.metric("Weighted Gross Profit", f"{grossprofit_weighted:.2%}")

    # Chart — Overbudget by Project
    st.subheader(f"📉 Overbudget by Project — {selected_company}")
    fig1 = px.bar(
        sub_company,
        x="Project Code",
        y="Over Budget (€)",
        color="Over Budget (€)",
        color_continuous_scale="RdYlGn_r"
    )
    st.plotly_chart(fig1, use_container_width=True)

    st.divider()

    # ---------------------------------------------------------------
    # SECTION 3 — CLIENT ANALYSIS
    # ---------------------------------------------------------------
    st.header("👥 Client Impact Analysis")

    client_summary = (
        sub_company.groupby("Client")
        .agg({
            "Over Budget (€)": "sum",
            "Total Gross Profit (€)": "sum",
            "Resource Cost (€)": "sum",
        })
        .sort_values("Over Budget (€)", ascending=False)
    )

    client_summary["% Overbudget Impact"] = (
        client_summary["Over Budget (€)"] /
        client_summary["Over Budget (€)"].sum()
    )

    st.subheader("Client Impact Table")
    st.dataframe(client_summary)

    fig2 = px.bar(
        client_summary,
        x=client_summary.index,
        y="% Overbudget Impact",
        title=f"Client Impact on Overbudget — {selected_company}"
    )
    st.plotly_chart(fig2, use_container_width=True)

    st.divider()

    # ---------------------------------------------------------------
    # SECTION 4 — PROJECT ANALYSIS
    # ---------------------------------------------------------------
    st.header("📁 Project Analysis")

    colp1, colp2, colp3 = st.columns(3)
    selected_client = colp1.selectbox("Filter by Client", df["Client"].dropna().unique())
    selected_status = colp2.selectbox("Filter by Status", df["Project Status"].dropna().unique())
    selected_project = colp3.selectbox("Filter by Project Code", df["Project Code"].dropna().unique())

    df_filtered = df[
        (df["Client"] == selected_client) &
        (df["Project Status"] == selected_status)
    ]

    st.subheader("Filtered Projects")
    st.dataframe(df_filtered)

    # ---------------------------------------------------------------
    # SECTION 5 — EXPORT ANALYSIS TO EXCEL
    # ---------------------------------------------------------------
    st.header("📤 Export Analysis")

    export_button = st.button("Export as Excel")

    if export_button:
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine="xlsxwriter") as writer:
            df.to_excel(writer, sheet_name="Full Dataset", index=False)
            sub_company.to_excel(writer, sheet_name="PQE Company", index=False)
            client_summary.to_excel(writer, sheet_name="Client Impact", index=True)

        st.download_button(
            label="Download Excel File",
            data=output.getvalue(),
            file_name="PMO_Analysis_English.xlsx"
        )

else:
    st.warning("Please upload your Weekly Controlling Excel file to start.")
