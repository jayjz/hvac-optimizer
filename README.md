# HVAC Route Efficiency Analyzer ❄️

**A geospatial intelligence prototype for visualizing and reducing "Windshield Time" in Field Service Operations.**

### 🎯 The Business Problem
Residential HVAC contractors often lose **20-30% of billable technician hours** to inefficient routing and scheduling gaps. In a standard 5-tech fleet, unoptimized travel can result in ~$150,000 in lost annual revenue capacity.

### 🛠 The Solution
This application serves as a **Dispatch Decision Support System (DSS)** designed to expose hidden inefficiencies. It allows Dispatch Managers to:
* **Visualize Job Density:** See exactly where the fleet is clustered versus where they are driving.
* **Calculate True Travel Cost:** Uses `Haversine` (Great Circle) physics-based distance calculation rather than simple linear estimates.
* **Identify Swap Candidates:** A "Centroid Logic" algorithm detects when a technician is assigned a job that is geographically closer to another tech's daily cluster.

### 💻 Tech Stack
* **Python 3.9+**
* **Streamlit:** For rapid interactive dashboard deployment.
* **Folium:** For geospatial mapping and cluster visualization.
* **Pandas:** For time-series analysis and data simulation.

### 🚀 How to Run Locally
1. Clone the repository.
2. Install dependencies: `pip install -r requirements.txt`
3. Launch the dashboard: `streamlit run app.py`

### 📊 Key Features
* **Smart Data Generator:** Simulates realistic HVAC scenarios (Maintenance vs. Installs) in the Hartford/New Haven, CT corridor.
* **CSV Import:** Capable of ingesting export data (schema matching required) or running on synthetic simulations.
* **Yield Analysis:** precise calculation of "Hourly Yield" (Revenue / (Job Duration + Travel Time)).

---
*Built by Justin Coulam - MIS Graduate & HVAC Operations Specialist*