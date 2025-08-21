import sqlite3, pandas as pd
import streamlit as st
import plotly.express as px

DB = "food_wastage.db"

# ---------- Utility Functions ----------
@st.cache_data(ttl=60)
def run_df(sql, params=None):
    with sqlite3.connect(DB) as conn:
        return pd.read_sql(sql, conn, params=params or {})

def exec_sql(sql, params=None):
    with sqlite3.connect(DB) as conn:
        cur = conn.cursor()
        cur.execute(sql, params or {})
        conn.commit()

# ---------- Streamlit Config ----------
st.set_page_config(page_title="Food Wastage Management", layout="wide")
st.title("🍽️ Food Wastage Management System")

# Sidebar filters
st.sidebar.header("🔍 Filters")
cities = run_df("SELECT DISTINCT City FROM providers UNION SELECT DISTINCT Location AS City FROM food_listings").sort_values("City")["City"].tolist()
city = st.sidebar.selectbox("Filter by City", ["-- All --"] + cities)

food_types = run_df("SELECT DISTINCT Food_Type FROM food_listings").sort_values("Food_Type")["Food_Type"].dropna().tolist()
food_type = st.sidebar.selectbox("Filter by Food Type", ["-- All --"] + food_types)

meal_types = run_df("SELECT DISTINCT Meal_Type FROM food_listings").sort_values("Meal_Type")["Meal_Type"].dropna().tolist()
meal_type = st.sidebar.selectbox("Filter by Meal Type", ["-- All --"] + meal_types)

# ---------- KPIs with Colored Boxes ----------
providers_count = run_df("SELECT COUNT(*) AS n FROM providers")["n"][0]
receivers_count = run_df("SELECT COUNT(*) AS n FROM receivers")["n"][0]
listings_count = run_df("SELECT COUNT(*) AS n FROM food_listings")["n"][0]
claims_count = run_df("SELECT COUNT(*) AS n FROM claims WHERE Status='Completed'")["n"][0]

st.markdown("### 📌 Key Stats")

kpi_style = """
<style>
.kpi-card {
    background: linear-gradient(135deg, #2E86C1, #5DADE2);
    padding: 20px;
    border-radius: 15px;
    text-align: center;
    color: white;
    font-size: 18px;
    box-shadow: 2px 2px 10px rgba(0,0,0,0.2);
    transition: transform 0.2s ease-in-out;
}
.kpi-card:hover {
    transform: scale(1.05);
}
.kpi-number {
    font-size: 35px;
    font-weight: bold;
    color: #F7DC6F;
}
</style>
"""
st.markdown(kpi_style, unsafe_allow_html=True)

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.markdown(f"<div class='kpi-card'>🏪<br>Providers<br><span class='kpi-number'>{providers_count}</span></div>", unsafe_allow_html=True)

with col2:
    st.markdown(f"<div class='kpi-card' style='background: linear-gradient(135deg,#27AE60,#58D68D);'>🙋<br>Receivers<br><span class='kpi-number'>{receivers_count}</span></div>", unsafe_allow_html=True)

with col3:
    st.markdown(f"<div class='kpi-card' style='background: linear-gradient(135deg,#8E44AD,#BB8FCE);'>🍱<br>Food Listings<br><span class='kpi-number'>{listings_count}</span></div>", unsafe_allow_html=True)

with col4:
    st.markdown(f"<div class='kpi-card' style='background: linear-gradient(135deg,#E67E22,#F5B041);'>✅<br>Completed Claims<br><span class='kpi-number'>{claims_count}</span></div>", unsafe_allow_html=True)

# ---------- Tabs ----------
tab1, tab2, tab3, tab4 = st.tabs([" Dashboard", " Listings", " Providers", " Claims"])

# ============= DASHBOARD TAB =============
with tab1:
    st.subheader("📊 Key Insights & Visualizations")

    # Providers by City
    df1 = run_df("SELECT City, COUNT(*) AS provider_count FROM providers GROUP BY City")
    fig1 = px.bar(df1, x="City", y="provider_count", title="Providers by City", color="provider_count", color_continuous_scale="Blues")
    st.plotly_chart(fig1, use_container_width=True)

    # Food Listings by City
    df2 = run_df("SELECT Location AS City, COUNT(*) AS listings FROM food_listings GROUP BY Location ORDER BY listings DESC LIMIT 10")
    fig2 = px.bar(df2, x="City", y="listings", title="Top 10 Cities by Food Listings", color="listings", color_continuous_scale="Purples")
    st.plotly_chart(fig2, use_container_width=True)

    # Claim Status Distribution
    q10 = """
    WITH total AS (SELECT COUNT(*) AS n FROM claims)
    SELECT Status,
           COUNT(*) AS count_status,
           ROUND(100.0 * COUNT(*) / (SELECT n FROM total), 2) AS pct
    FROM claims
    GROUP BY Status
    """
    df3 = run_df(q10)
    fig3 = px.pie(df3, names="Status", values="count_status", title="Claims Status Distribution", hole=0.4,
                  color_discrete_sequence=px.colors.qualitative.Set2)
    st.plotly_chart(fig3, use_container_width=True)

    # Most Claimed Meal Type
    q12 = """
    SELECT f.Meal_Type, COUNT(*) AS claims
    FROM claims c
    JOIN food_listings f ON f.Food_ID = c.Food_ID
    GROUP BY f.Meal_Type
    ORDER BY claims DESC
    """
    df4 = run_df(q12)
    fig4 = px.bar(df4, x="Meal_Type", y="claims", title="Most Claimed Meal Types", color="claims", color_continuous_scale="Oranges")
    st.plotly_chart(fig4, use_container_width=True)

# ============= FOOD LISTINGS TAB =============
with tab2:
    st.subheader(" Food Listings")
    query = "SELECT * FROM food_listings WHERE 1=1"
    params = {}
    if city and city != "-- All --":
        query += " AND Location = :city"
        params["city"] = city
    if food_type and food_type != "-- All --":
        query += " AND Food_Type = :food_type"
        params["food_type"] = food_type
    if meal_type and meal_type != "-- All --":
        query += " AND Meal_Type = :meal_type"
        params["meal_type"] = meal_type

    df_listings = run_df(query, params)
    st.dataframe(df_listings, use_container_width=True)

    st.markdown("### ➕ Add New Listing")
    with st.form("add_listing"):
        Food_ID = st.number_input("Food_ID", step=1)
        Food_Name = st.text_input("Food_Name")
        Quantity = st.number_input("Quantity", step=1, min_value=1)
        Expiry_Date = st.date_input("Expiry_Date")
        Provider_ID = st.number_input("Provider_ID", step=1)
        Provider_Type = st.text_input("Provider_Type")
        Location = st.text_input("Location")
        Food_Type = st.text_input("Food_Type")
        Meal_Type = st.text_input("Meal_Type")
        submitted = st.form_submit_button("Create Listing")
        if submitted:
            sql = """INSERT INTO food_listings
                     (Food_ID,Food_Name,Quantity,Expiry_Date,Provider_ID,Provider_Type,Location,Food_Type,Meal_Type)
                     VALUES (:Food_ID,:Food_Name,:Quantity,:Expiry_Date,:Provider_ID,:Provider_Type,:Location,:Food_Type,:Meal_Type)"""
            exec_sql(sql, {
                "Food_ID": int(Food_ID),
                "Food_Name": Food_Name,
                "Quantity": int(Quantity),
                "Expiry_Date": str(Expiry_Date),
                "Provider_ID": int(Provider_ID),
                "Provider_Type": Provider_Type,
                "Location": Location,
                "Food_Type": Food_Type,
                "Meal_Type": Meal_Type
            })
            st.success("✅ Listing created!")

# ============= PROVIDERS TAB =============
with tab3:
    st.subheader(" Providers")
    st.dataframe(run_df("SELECT * FROM providers"), use_container_width=True)

    st.markdown("### ➕ Add / Update Provider")
    with st.form("provider_form"):
        Provider_ID = st.number_input("Provider_ID", step=1)
        Name = st.text_input("Name")
        Type = st.text_input("Type")
        Address = st.text_input("Address")
        City_ = st.text_input("City")
        Contact = st.text_input("Contact")
        colA, colB = st.columns(2)
        create_btn = colA.form_submit_button("Create/Replace")
        delete_btn = colB.form_submit_button("Delete by ID")
        if create_btn:
            exec_sql("""INSERT OR REPLACE INTO providers
                        (Provider_ID, Name, Type, Address, City, Contact)
                        VALUES (:Provider_ID,:Name,:Type,:Address,:City,:Contact)""",
                     {"Provider_ID": int(Provider_ID), "Name": Name, "Type": Type,
                      "Address": Address, "City": City_, "Contact": Contact})
            st.success("✅ Provider upserted!")
        if delete_btn:
            exec_sql("DELETE FROM providers WHERE Provider_ID = :Provider_ID", {"Provider_ID": int(Provider_ID)})
            st.warning("⚠️ Provider deleted (if existed).")

# ============= CLAIMS TAB =============
with tab4:
    st.subheader(" Claims")
    st.dataframe(run_df("""
        SELECT c.Claim_ID, c.Status, c.Timestamp,
               f.Food_Name, f.Location, f.Meal_Type,
               r.Name AS Receiver_Name
        FROM claims c
        JOIN food_listings f ON f.Food_ID = c.Food_ID
        JOIN receivers r ON r.Receiver_ID = c.Receiver_ID
        ORDER BY c.Timestamp DESC
    """), use_container_width=True)

    st.markdown("### ➕ Add Claim")
    with st.form("claim_form"):
        Claim_ID = st.number_input("Claim_ID", step=1)
        Food_ID = st.number_input("Food_ID", step=1)
        Receiver_ID = st.number_input("Receiver_ID", step=1)
        Status = st.selectbox("Status", ["Pending","Completed","Cancelled"])
        Timestamp = st.text_input("Timestamp (YYYY-MM-DD HH:MM:SS)")
        submitted = st.form_submit_button("Create Claim")
        if submitted:
            exec_sql("""INSERT INTO claims (Claim_ID, Food_ID, Receiver_ID, Status, Timestamp)
                        VALUES (:Claim_ID,:Food_ID,:Receiver_ID,:Status,:Timestamp)""",
                     {"Claim_ID": int(Claim_ID), "Food_ID": int(Food_ID), "Receiver_ID": int(Receiver_ID),
                      "Status": Status, "Timestamp": Timestamp})
            st.success("✅ Claim created!")
