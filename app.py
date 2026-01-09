import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import folium
from streamlit_folium import st_folium
from faker import Faker
import random
from datetime import datetime, timedelta, date
from math import radians, cos, sin, asin, sqrt

# --- CONFIGURATION & SETUP ---
st.set_page_config(page_title="HVAC Tech Optimizer Pro", page_icon="❄️", layout="wide")

fake = Faker()
Faker.seed(42)

# --- CT GEOGRAPHY (Hartford/New Haven Corridor) ---
# We use real lat/lons for accuracy
CT_HUBS = {
    "Hartford": {"lat": 41.7658, "lon": -72.6734},
    "New Haven": {"lat": 41.3083, "lon": -72.9279},
    "Waterbury": {"lat": 41.5582, "lon": -73.0515},
    "New Britain": {"lat": 41.6612, "lon": -72.7795},
    "Middletown": {"lat": 41.5623, "lon": -72.6506},
    "West Hartford": {"lat": 41.7621, "lon": -72.7420},
    "Glastonbury": {"lat": 41.7123, "lon": -72.6082}
}

TECHS = ["Mike (Senior)", "Sarah (Controls)", "Jason (Apprentice)"]

JOB_TYPES = {
    "Maintenance": {"avg_rev": 150, "avg_dur": 60},
    "Repair": {"avg_rev": 450, "avg_dur": 120},
    "Install": {"avg_rev": 3500, "avg_dur": 300},
}

# --- UTILITY FUNCTIONS ---

def haversine(lon1, lat1, lon2, lat2):
    """
    Calculate the great circle distance in miles between two points 
    on the earth (specified in decimal degrees)
    """
    # convert decimal degrees to radians 
    lon1, lat1, lon2, lat2 = map(radians, [lon1, lat1, lon2, lat2])

    # haversine formula 
    dlon = lon2 - lon1 
    dlat = lat2 - lat1 
    a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
    c = 2 * asin(sqrt(a)) 
    r = 3956 # Radius of earth in miles
    return c * r

def generate_smart_data(num_jobs=100):
    """
    Generates data where travel time is based on GEOGRAPHY, not randomness.
    """
    data = []
    end_date = datetime.now()
    start_date = end_date - timedelta(days=14)
    
    # 1. Generate Raw Jobs
    raw_jobs = []
    for _ in range(num_jobs):
        hub_name = random.choice(list(CT_HUBS.keys()))
        hub = CT_HUBS[hub_name]
        
        # Add geospatial jitter (within ~5-10 miles of hub)
        lat = hub["lat"] + random.uniform(-0.1, 0.1)
        lon = hub["lon"] + random.uniform(-0.1, 0.1)
        
        job_date = fake.date_between(start_date=start_date, end_date=end_date)
        tech = random.choice(TECHS)
        j_type = random.choice(list(JOB_TYPES.keys()))
        
        raw_jobs.append({
            "Job ID": fake.bothify(text='JOB-####'),
            "Date": job_date,
            "Tech": tech,
            "Type": j_type,
            "City": hub_name,
            "Lat": lat,
            "Lon": lon,
            "Revenue": JOB_TYPES[j_type]["avg_rev"] * random.uniform(0.9, 1.1),
            "Duration": JOB_TYPES[j_type]["avg_dur"]
        })
    
    # 2. Sort and Calculate Real Travel Time
    df = pd.DataFrame(raw_jobs)
    df = df.sort_values(by=['Tech', 'Date'])
    
    travel_times = []
    distances = []
    
    # Iterate to calculate distance from PREVIOUS job
    for i in range(len(df)):
        curr = df.iloc[i]
        if i == 0 or df.iloc[i-1]['Tech'] != curr['Tech'] or df.iloc[i-1]['Date'] != curr['Date']:
            # First job of the day: Assume travel from 'Shop' (Hartford Center)
            prev_lat, prev_lon = CT_HUBS['Hartford']['lat'], CT_HUBS['Hartford']['lon']
        else:
            prev_lat, prev_lon = df.iloc[i-1]['Lat'], df.iloc[i-1]['Lon']
            
        dist_miles = haversine(prev_lon, prev_lat, curr['Lon'], curr['Lat'])
        # Assume average speed 30mph in city traffic
        travel_min = (dist_miles / 30) * 60 
        
        distances.append(dist_miles)
        travel_times.append(travel_min)
        
    df['Distance (Miles)'] = distances
    df['Travel (Min)'] = travel_times
    
    # Convert dates to datetime for pandas compatibility
    df['Date'] = pd.to_datetime(df['Date'])
    
    return df

# --- SIDEBAR: DATA LOADER ---
st.sidebar.title("🔧 Data Controls")
data_source = st.sidebar.radio("Data Source", ["Generate Synthetic (CT)", "Upload CSV"])

if data_source == "Upload CSV":
    uploaded_file = st.sidebar.file_uploader("Upload ServiceTitan/Jobber Export", type=["csv"])
    if uploaded_file:
        df = pd.read_csv(uploaded_file)
        # Basic validation would go here
        st.sidebar.success("Custom data loaded!")
    else:
        st.info("Awaiting upload. Using sample data for display.")
        df = generate_smart_data(150)
else:
    df = generate_smart_data(150)

# --- GLOBAL FILTERS ---
st.sidebar.header("Filter Views")
tech_filter = st.sidebar.multiselect("Select Technician", options=df['Tech'].unique(), default=df['Tech'].unique())

# Fix: Ensure Date is strictly Date object for input, then convert for Pandas
min_d = df['Date'].min().date()
max_d = df['Date'].max().date()
date_range = st.sidebar.date_input("Date Range", value=(min_d, max_d))

# Apply Filters
mask = (df['Tech'].isin(tech_filter)) & \
       (df['Date'].dt.date >= date_range[0]) & \
       (df['Date'].dt.date <= date_range[1])

filtered_df = df[mask]

# --- MAIN APP ---
st.title("❄️ HVAC Fleet Logic: Connecticut Ops")

if filtered_df.empty:
    st.error("No data found for these filters. Please adjust your selection.")
    st.stop()

# --- KPI ROW ---
# Recalculate basic metrics
filtered_df['Total Time'] = filtered_df['Duration'] + filtered_df['Travel (Min)']
filtered_df['Hourly Yield'] = filtered_df['Revenue'] / (filtered_df['Total Time'] / 60)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Total Revenue", f"${filtered_df['Revenue'].sum():,.0f}")
c2.metric("Avg Travel/Job", f"{filtered_df['Travel (Min)'].mean():.0f} min")
c3.metric("Total Miles Driven", f"{filtered_df['Distance (Miles)'].sum():.1f} mi")
c4.metric("Avg Hourly Yield", f"${filtered_df['Hourly Yield'].mean():.2f}")

st.divider()

# --- TABS ---
tab_map, tab_opt, tab_data = st.tabs(["🗺️ Live Route Map", "🤖 AI Dispatch Suggestions", "📄 Raw Data"])

with tab_map:
    st.subheader("Geospatial Clustering")
    
    # Center map on Hartford
    m = folium.Map(location=[41.7658, -72.6734], zoom_start=9)
    
    colors = {"Mike (Senior)": "red", "Sarah (Controls)": "green", "Jason (Apprentice)": "blue"}
    
    for _, row in filtered_df.iterrows():
        color = colors.get(row['Tech'], "gray")
        folium.CircleMarker(
            location=[row['Lat'], row['Lon']],
            radius=5,
            popup=f"{row['Tech']}: {row['City']}<br>Dist: {row['Distance (Miles)']:.1f}mi",
            color=color, fill=True, fill_color=color
        ).add_to(m)
        
    st_folium(m, width=700, height=500)

with tab_opt:
    st.subheader("Route Optimization Candidates")
    st.markdown("The algorithm identifies jobs assigned to a Tech that are geographically closer to *another* Tech's work cluster for that day.")
    
    # --- SWAP LOGIC ALGORITHM ---
    # 1. Calculate "Centroids" (Avg Lat/Lon) for each Tech
    centroids = filtered_df.groupby('Tech')[['Lat', 'Lon']].mean().reset_index()
    
    recommendations = []
    
    # 2. Check every job against other tech centroids
    for _, job in filtered_df.iterrows():
        current_tech = job['Tech']
        job_lat, job_lon = job['Lat'], job['Lon']
        
        # Find distance to current tech's center
        current_tech_center = centroids[centroids['Tech'] == current_tech].iloc[0]
        dist_to_home_cluster = haversine(job_lon, job_lat, current_tech_center['Lon'], current_tech_center['Lat'])
        
        # Check against other techs
        for _, other in centroids.iterrows():
            if other['Tech'] != current_tech:
                dist_to_other_cluster = haversine(job_lon, job_lat, other['Lon'], other['Lat'])
                
                # If job is significantly closer (>5 miles savings) to other tech's cluster
                if dist_to_other_cluster < (dist_to_home_cluster - 5):
                    savings = dist_to_home_cluster - dist_to_other_cluster
                    recommendations.append({
                        "Job ID": job['Job ID'],
                        "Current Tech": current_tech,
                        "Better Tech": other['Tech'],
                        "Current Dist to Cluster": f"{dist_to_home_cluster:.1f} mi",
                        "New Dist to Cluster": f"{dist_to_other_cluster:.1f} mi",
                        "Est. Mileage Saved": f"{savings:.1f} mi"
                    })
    
    if recommendations:
        rec_df = pd.DataFrame(recommendations)
        st.warning(f"⚠️ Found {len(rec_df)} optimization opportunities")
        st.dataframe(rec_df.sort_values("Est. Mileage Saved", ascending=False))
    else:
        st.success("✅ Routing looks efficient. No obvious geographical swaps detected.")

with tab_data:
    st.dataframe(filtered_df)