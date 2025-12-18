"""
Contribution Page
Allows EV riders to contribute charging stations and obstacles
"""

import streamlit as st
from modules.user_contributions import UserContributions
from modules.visualizer import MapVisualizer
import folium
from streamlit_folium import st_folium

# Page configuration
st.set_page_config(
    page_title="Contribute Data - EV Route Planner",
    page_icon="📍",
    layout="wide"
)

# Initialize contributions manager
if 'contributions_manager' not in st.session_state:
    st.session_state.contributions_manager = UserContributions()

contributions = st.session_state.contributions_manager

# Header
st.title("📍 Contribute to EV Route Network")
st.markdown("""
Help fellow EV riders by sharing information about charging stations and road obstacles!
Your contributions help everyone plan better routes.
""")

# Statistics banner
stats = contributions.get_statistics()
col1, col2, col3 = st.columns(3)
with col1:
    st.metric("Total Contributions", stats['total_contributions'])
with col2:
    st.metric("Active Charging Stations", stats['active_charging_stations'])
with col3:
    st.metric("Active Obstacles", stats['active_obstacles'])

st.markdown("---")

# Tabs for different contribution types
tab1, tab2, tab3 = st.tabs(["⚡ Add Charging Station", "🚧 Report Obstacle", "📊 My Contributions"])

# Tab 1: Add Charging Station
with tab1:
    st.header("Add a Charging Station")
    st.markdown("Share information about EV charging stations you've discovered.")
    
    col_left, col_right = st.columns([2, 1])
    
    with col_left:
        # Map for selecting location
        st.subheader("📍 Select Location")
        
        # Create map
        visualizer = MapVisualizer()
        station_map = folium.Map(
            location=[28.6139, 77.2090],
            zoom_start=11,
            tiles='OpenStreetMap'
        )
        
        # Add existing user-contributed stations
        for station_data in contributions.get_active_charging_stations():
            folium.Marker(
                location=[station_data['latitude'], station_data['longitude']],
                popup=station_data['name'],
                tooltip="User-contributed station",
                icon=folium.Icon(color='lightblue', icon='bolt', prefix='fa')
            ).add_to(station_map)
        
        st.info("👆 Click on the map to select the charging station location")
        
        station_map_data = st_folium(
            station_map,
            width=None,
            height=400,
            returned_objects=["last_clicked"]
        )
    
    with col_right:
        st.subheader("Station Details")
        
        # Get coordinates from map click
        if station_map_data and station_map_data.get("last_clicked"):
            selected_lat = station_map_data["last_clicked"]["lat"]
            selected_lon = station_map_data["last_clicked"]["lng"]
            st.success(f"📍 Selected: {selected_lat:.4f}, {selected_lon:.4f}")
        else:
            selected_lat = None
            selected_lon = None
        
        # Manual coordinate entry
        with st.expander("Or enter coordinates manually"):
            manual_lat = st.number_input("Latitude", value=28.6139, format="%.6f", key="station_lat")
            manual_lon = st.number_input("Longitude", value=77.2090, format="%.6f", key="station_lon")
            if st.button("Use Manual Coordinates", key="use_manual_station"):
                selected_lat = manual_lat
                selected_lon = manual_lon
                st.success("Manual coordinates set!")
        
        # Station information form
        st.markdown("---")
        station_name = st.text_input(
            "Station Name *",
            placeholder="e.g., Central Mall Charging Hub"
        )
        
        power_kw = st.selectbox(
            "Charging Power (kW) *",
            options=[7, 11, 22, 50, 100, 150, 350],
            index=3
        )
        
        notes = st.text_area(
            "Additional Notes",
            placeholder="e.g., Free parking, 24/7 access, fast charging available",
            max_chars=200
        )
        
        # Submit button
        if st.button("🎯 Submit Charging Station", type="primary", use_container_width=True):
            if not station_name:
                st.error("⚠️ Please enter a station name")
            elif selected_lat is None or selected_lon is None:
                st.error("⚠️ Please select a location on the map")
            else:
                # Add the charging station
                try:
                    new_station = contributions.add_charging_station(
                        name=station_name,
                        latitude=selected_lat,
                        longitude=selected_lon,
                        power_kw=power_kw,
                        notes=notes
                    )
                    
                    # Export to GeoJSON for DataLoader
                    contributions.export_to_geojson_files()
                    
                    st.success("✅ Charging station added successfully!")
                    st.balloons()
                    
                    # Show confirmation
                    st.info(f"""
                    **Contribution ID:** {new_station['id'][:8]}...
                    
                    Your contribution will be available to all users immediately!
                    """)
                    
                except Exception as e:
                    st.error(f"❌ Error adding station: {str(e)}")

# Tab 2: Report Obstacle
with tab2:
    st.header("Report an Obstacle")
    st.markdown("Help others avoid road closures, construction zones, and other obstacles.")
    
    col_left, col_right = st.columns([2, 1])
    
    with col_left:
        # Map for selecting location
        st.subheader("📍 Select Location")
        
        # Create map
        obstacle_map = folium.Map(
            location=[28.6139, 77.2090],
            zoom_start=11,
            tiles='OpenStreetMap'
        )
        
        # Add existing user-contributed obstacles
        for obstacle_data in contributions.get_active_obstacles():
            folium.Marker(
                location=[obstacle_data['latitude'], obstacle_data['longitude']],
                popup=obstacle_data['description'],
                tooltip="User-reported obstacle",
                icon=folium.Icon(color='orange', icon='exclamation-triangle', prefix='fa')
            ).add_to(obstacle_map)
            
            # Show affected area
            folium.Circle(
                location=[obstacle_data['latitude'], obstacle_data['longitude']],
                radius=obstacle_data['radius_km'] * 1000,
                color='#FF9800',
                fill=True,
                fillColor='#FF9800',
                fillOpacity=0.2
            ).add_to(obstacle_map)
        
        st.info("👆 Click on the map to select the obstacle location")
        
        obstacle_map_data = st_folium(
            obstacle_map,
            width=None,
            height=400,
            returned_objects=["last_clicked"]
        )
    
    with col_right:
        st.subheader("Obstacle Details")
        
        # Get coordinates from map click
        if obstacle_map_data and obstacle_map_data.get("last_clicked"):
            obs_lat = obstacle_map_data["last_clicked"]["lat"]
            obs_lon = obstacle_map_data["last_clicked"]["lng"]
            st.success(f"📍 Selected: {obs_lat:.4f}, {obs_lon:.4f}")
        else:
            obs_lat = None
            obs_lon = None
        
        # Manual coordinate entry
        with st.expander("Or enter coordinates manually"):
            manual_obs_lat = st.number_input("Latitude", value=28.6139, format="%.6f", key="obs_lat")
            manual_obs_lon = st.number_input("Longitude", value=77.2090, format="%.6f", key="obs_lon")
            if st.button("Use Manual Coordinates", key="use_manual_obs"):
                obs_lat = manual_obs_lat
                obs_lon = manual_obs_lon
                st.success("Manual coordinates set!")
        
        # Obstacle information form
        st.markdown("---")
        obstacle_type = st.selectbox(
            "Obstacle Type *",
            options=[
                "Construction Zone",
                "Road Closure",
                "Flooding",
                "Accident",
                "Protest/Rally",
                "Heavy Traffic",
                "Other"
            ]
        )
        
        description = st.text_input(
            "Description *",
            value=obstacle_type if obstacle_type != "Other" else "",
            placeholder="e.g., Road repair work"
        )
        
        radius = st.slider(
            "Affected Radius (km)",
            min_value=0.1,
            max_value=5.0,
            value=0.5,
            step=0.1
        )
        
        expiry_days = st.selectbox(
            "Duration",
            options=[1, 3, 7, 14, 30, None],
            format_func=lambda x: f"{x} days" if x else "Permanent",
            index=2
        )
        
        notes = st.text_area(
            "Additional Notes",
            placeholder="e.g., Alternative route available via Main Street",
            max_chars=200,
            key="obs_notes"
        )
        
        # Submit button
        if st.button("🚧 Submit Obstacle Report", type="primary", use_container_width=True):
            if not description:
                st.error("⚠️ Please enter a description")
            elif obs_lat is None or obs_lon is None:
                st.error("⚠️ Please select a location on the map")
            else:
                # Add the obstacle
                try:
                    new_obstacle = contributions.add_obstacle(
                        description=description,
                        latitude=obs_lat,
                        longitude=obs_lon,
                        radius_km=radius,
                        notes=notes,
                        expiry_days=expiry_days
                    )
                    
                    # Export to GeoJSON for DataLoader
                    contributions.export_to_geojson_files()
                    
                    st.success("✅ Obstacle reported successfully!")
                    st.balloons()
                    
                    # Show confirmation
                    expiry_text = f"{expiry_days} days" if expiry_days else "permanent"
                    st.info(f"""
                    **Report ID:** {new_obstacle['id'][:8]}...
                    
                    **Duration:** {expiry_text}
                    
                    Your report will help other riders avoid this area!
                    """)
                    
                except Exception as e:
                    st.error(f"❌ Error reporting obstacle: {str(e)}")

# Tab 3: View Contributions
with tab3:
    st.header("Recent Contributions")
    st.markdown("View all active user-contributed data")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("⚡ Charging Stations")
        stations = contributions.get_active_charging_stations()
        
        if stations:
            for station in stations[-10:]:  # Show last 10
                with st.expander(f"📍 {station['name']}"):
                    st.write(f"**Power:** {station['power_kw']} kW")
                    st.write(f"**Location:** {station['latitude']:.4f}, {station['longitude']:.4f}")
                    if station.get('notes'):
                        st.write(f"**Notes:** {station['notes']}")
                    st.caption(f"Added: {station['contributed_at'][:10]}")
        else:
            st.info("No charging stations contributed yet. Be the first!")
    
    with col2:
        st.subheader("🚧 Obstacles")
        obstacles = contributions.get_active_obstacles()
        
        if obstacles:
            for obstacle in obstacles[-10:]:  # Show last 10
                with st.expander(f"⚠️ {obstacle['description']}"):
                    st.write(f"**Radius:** {obstacle['radius_km']:.1f} km")
                    st.write(f"**Location:** {obstacle['latitude']:.4f}, {obstacle['longitude']:.4f}")
                    if obstacle.get('notes'):
                        st.write(f"**Notes:** {obstacle['notes']}")
                    
                    if obstacle.get('expires_at'):
                        st.write(f"**Expires:** {obstacle['expires_at'][:10]}")
                    else:
                        st.write("**Duration:** Permanent")
                    
                    st.caption(f"Reported: {obstacle['contributed_at'][:10]}")
        else:
            st.info("No obstacles reported yet.")

# Footer
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: gray;'>
    <p>🙏 Thank you for contributing to the EV community!</p>
    <p>All contributions are anonymous and help improve routing for everyone.</p>
</div>
""", unsafe_allow_html=True)