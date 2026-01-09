import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import folium
from streamlit_folium import st_folium
from faker import Faker
import random
from datetime import datetime, timedelta
from math import radians, cos, sin, asin, sqrt

# --- CONFIGURATION & SETUP ---
st.set_page_config(page_title="HVAC Tech Optimizer Pro", page_icon="❄️", layout="wide")

fake = Faker()
Faker.seed(42)

# --- HILLSBOROUGH COUNTY, NH GEOGRAPHY ---
southern_hubs = ["Nashua", "Manchester", "Merrimack", "Bedford", "Hudson", "Pelham", "Amherst", "Milford"]
northern_hubs = ["Hillsborough", "Goffstown"]
population = southern_hubs + northern_hubs  # 10 hubs total

NH_HUBS = {
    "Hillsborough": {"lat": 43.1149, "lon": -71.8973},
    "Goffstown": {"lat": 43.0192, "lon": -71.6003},
    "Nashua": {"lat": 42.7654, "lon": -71.4676},
    "Manchester": {"lat": 42.9956, "lon": -71.4548},
    "Merrimack": {"lat": 42.8651, "lon": -71.4934},
    "Bedford": {"lat": 42.9464, "lon": -71.5159},
    "Milford": {"lat": 42.8354, "lon": -71.6490},
    "Amherst": {"lat": 42.8614, "lon": -71.6254},
    "Hudson": {"lat": 42.7648, "lon": -71.4397},
    "Pelham": {"lat": 42.7345, "lon": -71.3245},
}

TECHS = [
    "Mike (Senior)", "Sarah (Controls)", "Jason (Apprentice)",
    "George (Lead Tech)", "Alex (Installer)", "Tom (Service Tech)"
]

JOB_TYPES = ["Maintenance", "Repair", "Install"]
JOB_DETAILS = {
    "Maintenance": {"avg_rev": 150, "avg_dur": 60},
    "Repair": {"avg_rev": 450, "avg_dur": 120},
    "Install": {"avg_rev": 3500, "avg_dur": 300},
}

# --- UTILITY FUNCTIONS ---
def haversine(lon1, lat1, lon2, lat2):
    lon1, lat1, lon2, lat2 = map(radians, [lon1, lat1, lon2, lat2])
    dlon = lon2 - lon1 
    dlat = lat2 - lat1 
    a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
    c = 2 * asin(sqrt(a))
    r = 3956
    return c * r

@st.cache_data
def generate_smart_data(num_jobs=450):
    random.seed(42)
    end_date = datetime.now()
    start_date = end_date - timedelta(days=14)
    
    raw_jobs = []
    for _ in range(num_jobs):
        tech = random.choice(TECHS)
        
        # Hub selection with biases
        if tech == "Jason (Apprentice)":
            # 70% northern hubs, 30% southern
            weights = [3] * len(southern_hubs) + [28] * len(northern_hubs)
            hub_name = random.choices(population, weights=weights)[0]
        else:
            # Natural ~80% southern (uniform over 10 hubs)
            hub_name = random.choice(population)
        
        hub = NH_HUBS[hub_name]
        
        # Base jitter
        lat_jitter = random.uniform(-0.06, 0.06)
        lon_jitter = random.uniform(-0.06, 0.06)
        
        # Inefficiency scatters
        if tech == "George (Lead Tech)":
            lat_jitter = random.uniform(-0.20, 0.20)
            lon_jitter = random.uniform(-0.20, 0.20)
        elif tech == "Sarah (Controls)":
            lat_jitter = random.uniform(-0.10, 0.10)
            lon_jitter = random.uniform(-0.10, 0.10)
        
        lat = hub["lat"] + lat_jitter
        lon = hub["lon"] + lon_jitter
        
        # Job type bias for Sarah (70% cheap maintenance)
        if tech == "Sarah (Controls)":
            j_type = random.choices(JOB_TYPES, weights=[0.7, 0.2, 0.1])[0]
        else:
            j_type = random.choices(JOB_TYPES, weights=[0.5, 0.3, 0.2])[0]
        
        job_date = fake.date_between(start_date=start_date, end_date=end_date)
        
        raw_jobs.append({
            "Job ID": fake.bothify(text='JOB-####'),
            "Date": job_date,
            "Tech": tech,
            "Type": j_type,
            "City": hub_name,
            "Lat": lat,
            "Lon": lon,
            "Revenue": JOB_DETAILS[j_type]["avg_rev"] * random.uniform(0.9, 1.1),
            "Duration": JOB_DETAILS[j_type]["avg_dur"]
        })
    
    df = pd.DataFrame(raw_jobs)
    df = df.sort_values(by=['Tech', 'Date'])
    
    distances = []
    travel_times = []
    shop_lat, shop_lon = NH_HUBS["Hillsborough"]["lat"], NH_HUBS["Hillsborough"]["lon"]
    
    for i in range(len(df)):
        curr = df.iloc[i]
        if i == 0 or df.iloc[i-1]['Tech'] != curr['Tech'] or df.iloc[i-1]['Date'] != curr['Date']:
            prev_lat, prev_lon = shop_lat, shop_lon
        else:
            prev_lat, prev_lon = df.iloc[i-1]['Lat'], df.iloc[i-1]['Lon']
            
        dist_miles = haversine(prev_lon, prev_lat, curr['Lon'], curr['Lat'])
        travel_min = max(15, (dist_miles / 30) * 60)  # Realistic minimum
        
        distances.append(dist_miles)
        travel_times.append(travel_min)
    
    df['Distance (Miles)'] = distances
    df['Travel (Min)'] = travel_times
    df['Date'] = pd.to_datetime(df['Date'])
    
    return df

# --- SIDEBAR & DATA LOADING (unchanged) ---
st.sidebar.title("🔧 Data Controls")
data_source = st.sidebar.radio("Data Source", ["Generate Synthetic (Hillsborough NH)", "Upload CSV"])

if data_source == "Upload CSV":
    uploaded_file = st.sidebar.file_uploader("Upload ServiceTitan/Jobber Export", type=["csv"])
    if uploaded_file:
        df = pd.read_csv(uploaded_file)
        st.sidebar.success("Custom data loaded!")
    else:
        st.info("Awaiting upload — using synthetic Hillsborough NH data.")
        df = generate_smart_data()
else:
    df = generate_smart_data()

st.sidebar.header("Filter Views")
tech_filter = st.sidebar.multiselect("Select Technician", options=df['Tech'].unique(), default=df['Tech'].unique())
min_d = df['Date'].min().date()
max_d = df['Date'].max().date()
date_range = st.sidebar.date_input("Date Range", value=(min_d, max_d))

mask = (df['Tech'].isin(tech_filter)) & (df['Date'].dt.date >= date_range[0]) & (df['Date'].dt.date <= date_range[1])
filtered_df = df[mask].copy()

if filtered_df.empty:
    st.error("No data for selected filters.")
    st.stop()

# --- CALCULATIONS & DASHBOARD (same strong flagging as before) ---
filtered_df['Total Time (Min)'] = filtered_df['Duration'] + filtered_df['Travel (Min)']
filtered_df['Hourly Yield'] = filtered_df['Revenue'] / (filtered_df['Total Time (Min)'] / 60)

fleet_util = (filtered_df['Duration'].sum() / filtered_df['Total Time (Min)'].sum()) * 100

st.title("❄️ HVAC Fleet Logic: Hillsborough County, NH Operations")

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Total Revenue", f"${filtered_df['Revenue'].sum():,.0f}")
c2.metric("Avg Travel/Job", f"{filtered_df['Travel (Min)'].mean():.0f} min")
c3.metric("Total Miles Driven", f"{filtered_df['Distance (Miles)'].sum():.1f} mi")
c4.metric("Avg Hourly Yield", f"${filtered_df['Hourly Yield'].mean():.2f}")
c5.metric("Fleet Utilization", f"{fleet_util:.1f}%", delta=f"{fleet_util-75:.1f}% vs 75% target")

st.divider()

tab_perf, tab_map, tab_opt, tab_data = st.tabs(["📊 Technician Performance", "🗺️ Live Route Map", "🤖 AI Dispatch Suggestions", "📄 Raw Data"])

# (The rest of the tabs remain identical to the previous version — strong highlights, errors/warnings for George/Jason/Sarah, etc.)

with tab_perf:
    st.subheader("🚨 Inefficiency Highlights")
    st.markdown("""
    **Critical Issues Detected (Simulated Examples)**:
    - **George (Lead Tech)**: Severely scattered routes → excessive daily travel (often 30–50+ mi jumps).
    - **Jason (Apprentice)**: Routinely sent north for low-value jobs → long commutes, poor yield.
    - **Sarah (Controls)**: High-skill tech on scattered cheap maintenance → wasted expensive labor.
    
    Fixing these could recover **15–25% fleet capacity** ($20k–40k+ annual value).
    """)
    
    st.error("⚠️ MULTIPLE TECH INEFFICIENCIES FLAGGED — See details below")
    
    tech_stats = filtered_df.groupby('Tech').agg(
        Total_Revenue=('Revenue', 'sum'),
        Jobs=('Job ID', 'count'),
        Billable_Min=('Duration', 'sum'),
        Travel_Min=('Travel (Min)', 'sum'),
        Miles=('Distance (Miles)', 'sum')
    ).reset_index()
    
    tech_stats['Billable_Hrs'] = tech_stats['Billable_Min'] / 60
    tech_stats['Travel_Hrs'] = tech_stats['Travel_Min'] / 60
    tech_stats['Total_Hrs'] = tech_stats['Billable_Hrs'] + tech_stats['Travel_Hrs']
    tech_stats['Utilization_%'] = (tech_stats['Billable_Hrs'] / tech_stats['Total_Hrs']) * 100
    tech_stats['Avg_Yield'] = tech_stats['Total_Revenue'] / tech_stats['Total_Hrs']
    tech_stats = tech_stats.round(2)
    
    st.dataframe(tech_stats[['Tech', 'Jobs', 'Total_Revenue', 'Billable_Hrs', 'Travel_Hrs', 'Utilization_%', 'Miles', 'Avg_Yield']])
    
    critical_low_util = tech_stats[tech_stats['Utilization_%'] < 65]
    if not critical_low_util.empty:
        st.error(f"🔥 CRITICAL: {len(critical_low_util)} tech(s) <65% utilization due to routing waste")
        st.dataframe(critical_low_util[['Tech', 'Utilization_%', 'Travel_Hrs']])
    
    low_util = tech_stats[(tech_stats['Utilization_%'] < 75) & (tech_stats['Utilization_%'] >= 65)]
    if not low_util.empty:
        st.warning(f"⚠️ {len(low_util)} tech(s) below 75% target")
        st.dataframe(low_util[['Tech', 'Utilization_%', 'Travel_Hrs']])
    
    low_yield = tech_stats[tech_stats['Avg_Yield'] < tech_stats['Avg_Yield'].quantile(0.3)]
    if not low_yield.empty:
        st.warning(f"💸 Low Hourly Yield Alert: {len(low_yield)} tech(s) in bottom 30% — likely misallocated job types")
        st.dataframe(low_yield[['Tech', 'Avg_Yield', 'Total_Revenue']])
    
    col1, col2 = st.columns(2)
    with col1:
        fig_rev = px.bar(tech_stats, x='Tech', y='Total_Revenue', title="Revenue by Technician", color='Tech')
        st.plotly_chart(fig_rev, use_container_width=True)
        
        fig_util = px.bar(tech_stats, x='Tech', y='Utilization_%', title="Utilization % (Target ≥75%)", color='Tech')
        st.plotly_chart(fig_util, use_container_width=True)
    
    with col2:
        hours_melt = tech_stats.melt(id_vars='Tech', value_vars=['Billable_Hrs', 'Travel_Hrs'], 
                                     var_name='Type', value_name='Hours')
        fig_hours = px.bar(hours_melt, x='Tech', y='Hours', color='Type', title="Billable vs Travel Hours (Red = Waste)",
                           color_discrete_map={'Billable_Hrs': '#2ecc71', 'Travel_Hrs': '#e74c3c'},
                           barmode='stack')
        st.plotly_chart(fig_hours, use_container_width=True)
        
        fig_miles = px.bar(tech_stats, x='Tech', y='Miles', title="Total Miles Driven", color='Tech')
        st.plotly_chart(fig_miles, use_container_width=True)

# Map, AI Suggestions, and Raw Data tabs remain the same as previous version (strong flagging)

with tab_map:
    st.subheader("Geospatial Clustering — Look for scattered orange/blue/green dots")
    m = folium.Map(location=[42.95, -71.55], zoom_start=10)
    
    folium.Marker(
        [NH_HUBS["Hillsborough"]["lat"], NH_HUBS["Hillsborough"]["lon"]],
        popup="Shop Base", icon=folium.Icon(color="black", icon="home")
    ).add_to(m)
    
    colors = {
        "Mike (Senior)": "red", "Sarah (Controls)": "green", "Jason (Apprentice)": "blue",
        "George (Lead Tech)": "orange", "Alex (Installer)": "purple", "Tom (Service Tech)": "pink"
    }
    
    for _, row in filtered_df.iterrows():
        folium.CircleMarker(
            location=[row['Lat'], row['Lon']],
            radius=6,
            popup=f"{row['Tech']}<br>{row['City']}<br>Dist: {row['Distance (Miles)']:.1f} mi<br>Type: {row['Type']}",
            color=colors.get(row['Tech'], "gray"),
            fill=True, fill_color=colors.get(row['Tech'], "gray")
        ).add_to(m)
    
    st_folium(m, width=900, height=600)

with tab_opt:
    st.subheader("AI Dispatch Suggestions — Heavy flags on George, Jason, and Sarah")
    
    centroids = filtered_df.groupby('Tech')[['Lat', 'Lon']].mean().reset_index()
    recommendations = []
    
    for _, job in filtered_df.iterrows():
        current_tech = job['Tech']
        job_lat, job_lon = job['Lat'], job['Lon']
        
        current_center = centroids[centroids['Tech'] == current_tech].iloc[0]
        dist_home = haversine(job_lon, job_lat, current_center['Lon'], current_center['Lat'])
        
        for _, other in centroids.iterrows():
            if other['Tech'] != current_tech:
                dist_other = haversine(job_lon, job_lat, other['Lon'], other['Lat'])
                if dist_other < (dist_home - 5):
                    savings = dist_home - dist_other
                    recommendations.append({
                        "Job ID": job['Job ID'],
                        "Current Tech": current_tech,
                        "Better Tech": other['Tech'],
                        "Savings (mi)": round(savings, 1),
                        "Job Type": job['Type']
                    })
    
    if recommendations:
        rec_df = pd.DataFrame(recommendations)
        total_saved_mi = rec_df['Savings (mi)'].sum()
        est_hours_saved = total_saved_mi / 30
        est_annual_savings = est_hours_saved * 45 * 52
        
        st.error(f"🔥 {len(rec_df)} HIGH-IMPACT swap opportunities detected")
        colm1, colm2, colm3 = st.columns(3)
        colm1.metric("Total Mileage Savings", f"{total_saved_mi:.1f} mi", delta_color="inverse")
        colm2.metric("Est. Time Savings", f"{est_hours_saved:.1f} hrs (period)")
        colm3.metric("Est. Annual $ Saved", f"${est_annual_savings:.0f}")
        
        st.dataframe(rec_df.sort_values("Savings (mi)", ascending=False))
    else:
        st.success("✅ Routing efficient overall.")

with tab_data:
    st.dataframe(filtered_df)

st.caption("Prototype v4.1 — Fixed weights error + multiple inefficiencies aggressively flagged")