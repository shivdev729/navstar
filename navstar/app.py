"""
A* Route Planner for Delivery Drivers - Final Production Version
Features:
- A* route calculation with battery management
- Dynamic network expansion (OSRM + OSM)
- EV charging station planning
- Obstacle avoidance with circular radius
- User contributions

Run with: streamlit run app.py
"""

import streamlit as st
import folium
from streamlit_folium import st_folium
import traceback

# Import custom modules
from modules.data_loader import DataLoader
from modules.graph_builder import GraphBuilder
from modules.route_calculator import RouteCalculator
from modules.visualizer import MapVisualizer

# Page configuration
st.set_page_config(
    page_title="EV Delivery Route Planner",
    page_icon="🚚",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Simple, clean styling
st.markdown("""
<style>
    .stApp {
        background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
    }
    
    .main-header {
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        padding: 1.5rem;
        border-radius: 10px;
        color: white;
        margin-bottom: 2rem;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
    }
    
    .metric-card {
        background: white;
        padding: 1rem;
        border-radius: 8px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        margin-bottom: 1rem;
    }
    
    .info-box {
        background: #e3f2fd;
        padding: 1rem;
        border-radius: 8px;
        border-left: 4px solid #2196f3;
        margin: 1rem 0;
    }
    
    .warning-box {
        background: #fff3e0;
        padding: 1rem;
        border-radius: 8px;
        border-left: 4px solid #ff9800;
        margin: 1rem 0;
    }
    
    .success-box {
        background: #e8f5e9;
        padding: 1rem;
        border-radius: 8px;
        border-left: 4px solid #4caf50;
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'start_point' not in st.session_state:
    st.session_state.start_point = None
if 'end_point' not in st.session_state:
    st.session_state.end_point = None
if 'route' not in st.session_state:
    st.session_state.route = None
if 'battery_level' not in st.session_state:
    st.session_state.battery_level = 80.0
if 'enable_dynamic' not in st.session_state:
    st.session_state.enable_dynamic = False

# Header
st.markdown("""
<div class="main-header">
    <h1 style="margin:0;">🚚 EV Delivery Route Planner</h1>
    <p style="margin:0; opacity:0.9;">A* Algorithm with Battery Management & Obstacle Avoidance</p>
</div>
""", unsafe_allow_html=True)

# Sidebar Navigation
with st.sidebar:
    st.markdown("## 🧭 Navigation")
    st.page_link("app.py", label="🗺️ Route Planner")
    try:
        st.page_link("pages/contribute.py", label="📍 Contribute Data")
    except:
        pass
    st.markdown("---")

# Sidebar Configuration
with st.sidebar:
    st.header("⚙️ Configuration")
    
    # Dynamic network toggle
    with st.expander("🌐 Network Settings", expanded=True):
        enable_dynamic = st.checkbox(
            "Enable Dynamic Network Expansion",
            value=st.session_state.enable_dynamic,
            help="Download roads from OSRM/OSM for new locations"
        )
        st.session_state.enable_dynamic = enable_dynamic
        
        if enable_dynamic:
            st.markdown('<div class="warning-box">⚡ First download may take 5-10 seconds</div>', unsafe_allow_html=True)
        else:
            st.markdown('<div class="info-box">📍 Using pre-loaded road network</div>', unsafe_allow_html=True)
    
    # Battery and vehicle settings
    with st.expander("🔋 Battery & Vehicle", expanded=True):
        battery = st.slider(
            "Current Battery Level (%)",
            min_value=0,
            max_value=100,
            value=int(st.session_state.battery_level),
            step=5,
            help="Current battery charge percentage"
        )
        st.session_state.battery_level = float(battery)
        
        max_range = st.number_input(
            "Vehicle Range at 100% (km)",
            min_value=50,
            max_value=500,
            value=200,
            step=10,
            help="Maximum distance on full charge"
        )
        
        # Show available range
        available_range = (battery / 100.0) * max_range
        st.metric("Available Range", f"{available_range:.1f} km")
    
    st.markdown("---")
    
    # Point selection
    st.header("📍 Select Points")
    
    input_method = st.radio(
        "Input Method",
        ["Click on Map", "Enter Coordinates", "Search Location"],
        help="Choose how to select start and end points"
    )
    
    # Coordinate input
    if input_method == "Enter Coordinates":
        st.markdown("**🟢 Start Point**")
        col1, col2 = st.columns(2)
        with col1:
            start_lat = st.number_input("Latitude", value=28.6139, format="%.6f", key="start_lat")
        with col2:
            start_lon = st.number_input("Longitude", value=77.2090, format="%.6f", key="start_lon")
        
        st.markdown("**🔴 End Point**")
        col3, col4 = st.columns(2)
        with col3:
            end_lat = st.number_input("Latitude", value=28.5355, format="%.6f", key="end_lat")
        with col4:
            end_lon = st.number_input("Longitude", value=77.3910, format="%.6f", key="end_lon")
        
        if st.button("✅ Set Points", use_container_width=True):
            st.session_state.start_point = (start_lat, start_lon)
            st.session_state.end_point = (end_lat, end_lon)
            st.success("Points set!")
            st.rerun()
    
    # Location search
    elif input_method == "Search Location":
        location_db = {
            "connaught place": (28.6315, 77.2167),
            "cp": (28.6315, 77.2167),
            "india gate": (28.6129, 77.2295),
            "noida sector 18": (28.5678, 77.3249),
            "noida": (28.5678, 77.3249),
            "delhi airport": (28.5562, 77.1000),
            "igi airport": (28.5562, 77.1000),
            "gurgaon cyber city": (28.4950, 77.0890),
            "gurgaon": (28.4950, 77.0890),
            "cyber city": (28.4950, 77.0890),
            "dwarka": (28.5921, 77.0460),
            "rohini": (28.7495, 77.0736),
            "nehru place": (28.5494, 77.2501),
            "saket": (28.5244, 77.2066),
            "lajpat nagar": (28.5677, 77.2431),
            "vasant kunj": (28.5215, 77.1579)
        }
        
        start_loc = st.text_input("🟢 Start Location", placeholder="e.g., Connaught Place", key="start_search")
        end_loc = st.text_input("🔴 End Location", placeholder="e.g., Noida Sector 18", key="end_search")
        
        if st.button("🔍 Search Locations", use_container_width=True):
            start_found = None
            end_found = None
            
            for key, coords in location_db.items():
                if start_loc and start_loc.lower() in key:
                    start_found = coords
                if end_loc and end_loc.lower() in key:
                    end_found = coords
            
            if start_found and end_found:
                st.session_state.start_point = start_found
                st.session_state.end_point = end_found
                st.success("✅ Locations found!")
                st.rerun()
            else:
                missing = []
                if not start_found and start_loc:
                    missing.append("start")
                if not end_found and end_loc:
                    missing.append("end")
                if missing:
                    st.warning(f"❌ Could not find: {', '.join(missing)}")
    
    # Show current points
    st.markdown("---")
    st.markdown("**Current Selection:**")
    if st.session_state.start_point:
        st.success(f"🟢 Start: {st.session_state.start_point[0]:.4f}, {st.session_state.start_point[1]:.4f}")
    else:
        st.info("🟢 Start: Not set")
    
    if st.session_state.end_point:
        st.success(f"🔴 End: {st.session_state.end_point[0]:.4f}, {st.session_state.end_point[1]:.4f}")
    else:
        st.info("🔴 End: Not set")
    
    st.markdown("---")
    
    # Action buttons
    col_calc, col_clear = st.columns(2)
    
    with col_calc:
        calc_btn = st.button("🗺️ Calculate", type="primary", use_container_width=True)
    
    with col_clear:
        clear_btn = st.button("🗑️ Clear", use_container_width=True)
    
    # Calculate route
    if calc_btn:
        if st.session_state.start_point and st.session_state.end_point:
            with st.spinner("🔄 Calculating optimal route..."):
                try:
                    # Load data
                    data_loader = DataLoader(include_user_contributions=True)
                    
                    # Choose graph builder based on dynamic setting
                    if st.session_state.enable_dynamic:
                        try:
                            from modules.dynamic_graph_builder import DynamicGraphBuilder
                            
                            with st.spinner("🌐 Initializing dynamic network..."):
                                graph_builder = DynamicGraphBuilder(
                                    data_loader.roads,
                                    data_loader.charging_stations,
                                    data_loader.obstacles,
                                    enable_dynamic_expansion=True
                                )
                            st.info("✅ Dynamic network ready")
                        except ImportError:
                            st.warning("⚠️ Dynamic builder not available, using static network")
                            graph_builder = GraphBuilder(
                                data_loader.roads,
                                data_loader.charging_stations,
                                data_loader.obstacles
                            )
                    else:
                        graph_builder = GraphBuilder(
                            data_loader.roads,
                            data_loader.charging_stations,
                            data_loader.obstacles
                        )
                    
                    # Create calculator
                    calculator = RouteCalculator(
                        graph_builder,
                        data_loader.charging_stations,
                        battery_level=st.session_state.battery_level,
                        max_range=max_range
                    )
                    
                    # Calculate route
                    with st.spinner("🔍 Finding optimal path..."):
                        route = calculator.find_route(
                            st.session_state.start_point,
                            st.session_state.end_point
                        )
                    
                    st.session_state.route = route
                    
                    if route.get('error'):
                        st.error(f"⚠️ {route['error']}")
                    else:
                        st.success("✅ Route calculated!")
                        st.balloons()
                
                except Exception as e:
                    st.error(f"❌ Error: {str(e)}")
                    with st.expander("🔍 Error Details"):
                        st.code(traceback.format_exc())
        else:
            st.warning("⚠️ Please select both start and end points!")
    
    # Clear route
    if clear_btn:
        st.session_state.route = None
        st.session_state.start_point = None
        st.session_state.end_point = None
        st.success("🗑️ Cleared!")
        st.rerun()

# Main content
col_map, col_details = st.columns([2.5, 1])

with col_map:
    st.subheader("🗺️ Interactive Map")
    
    # Instructions for map clicking
    if input_method == "Click on Map":
        st.markdown('<div class="info-box">👆 Click on the map to set <b>Start</b> (green) and <b>End</b> (red) points</div>', unsafe_allow_html=True)
    
    try:
        # Load data
        data_loader = DataLoader(include_user_contributions=True)
        visualizer = MapVisualizer()
        
        # Create map
        m = visualizer.create_base_map(
            charging_stations=data_loader.charging_stations,
            obstacles=data_loader.obstacles
        )
        
        # Add markers
        if st.session_state.start_point:
            folium.Marker(
                st.session_state.start_point,
                popup="<b>Start Point</b>",
                icon=folium.Icon(color='green', icon='play', prefix='fa'),
                tooltip="Start"
            ).add_to(m)
        
        if st.session_state.end_point:
            folium.Marker(
                st.session_state.end_point,
                popup="<b>End Point</b>",
                icon=folium.Icon(color='red', icon='stop', prefix='fa'),
                tooltip="End"
            ).add_to(m)
        
        # Add route
        if st.session_state.route and not st.session_state.route.get('error'):
            visualizer.add_route_to_map(m, st.session_state.route)
        
        # Display map
        map_data = st_folium(
            m,
            width=None,
            height=600,
            returned_objects=["last_clicked"]
        )
        
        # Handle map clicks
        if input_method == "Click on Map" and map_data and map_data.get("last_clicked"):
            lat = map_data["last_clicked"]["lat"]
            lng = map_data["last_clicked"]["lng"]
            
            if not st.session_state.start_point:
                st.session_state.start_point = (lat, lng)
                st.rerun()
            elif not st.session_state.end_point:
                st.session_state.end_point = (lat, lng)
                st.rerun()
            else:
                st.info("Both points set. Click 'Clear' to reset.")
    
    except Exception as e:
        st.error(f"❌ Map error: {str(e)}")

with col_details:
    st.subheader("📊 Route Details")
    
    if st.session_state.route and not st.session_state.route.get('error'):
        route = st.session_state.route
        
        # Key metrics
        st.markdown('<div class="metric-card">', unsafe_allow_html=True)
        st.metric("📏 Total Distance", f"{route['total_distance']:.2f} km")
        st.markdown('</div>', unsafe_allow_html=True)
        
        st.markdown('<div class="metric-card">', unsafe_allow_html=True)
        est_time = (route['total_distance'] / 40) * 60
        st.metric("⏱️ Estimated Time", f"{int(est_time)} min", help="Based on 40 km/h average")
        st.markdown('</div>', unsafe_allow_html=True)
        
        st.markdown('<div class="metric-card">', unsafe_allow_html=True)
        battery_used = (route['total_distance'] / max_range) * 100
        remaining = st.session_state.battery_level - battery_used
        st.metric(
            "🔋 Battery After Trip",
            f"{max(0, remaining):.1f}%",
            delta=f"-{battery_used:.1f}%",
            delta_color="inverse"
        )
        st.markdown('</div>', unsafe_allow_html=True)
        
        st.markdown("---")
        
        # Charging stops
        st.markdown("### ⚡ Charging Stops")
        if route.get('charging_stops'):
            for i, stop in enumerate(route['charging_stops'], 1):
                with st.container():
                    st.markdown(f"**{i}. {stop['name']}**")
                    st.caption(f"📍 {stop['coords'][0]:.4f}, {stop['coords'][1]:.4f}")
                    st.caption(f"⚡ {stop['power']} kW")
                    if stop.get('user_contributed'):
                        st.caption("👤 User Contributed")
        else:
            st.markdown('<div class="success-box">✅ No charging stops needed!</div>', unsafe_allow_html=True)
        
        st.markdown("---")
        
        # Obstacles
        st.markdown("### 🚧 Route Status")
        if route.get('obstacles_avoided'):
            st.markdown(f'<div class="warning-box">⚠️ Avoided {len(route["obstacles_avoided"])} obstacle(s)</div>', unsafe_allow_html=True)
            with st.expander("Show avoided obstacles"):
                for obs in route['obstacles_avoided']:
                    st.text(f"• {obs}")
        else:
            st.markdown('<div class="success-box">✅ Clear route - no obstacles!</div>', unsafe_allow_html=True)
        
        # Route statistics
        with st.expander("📈 Advanced Stats"):
            st.write(f"**Waypoints:** {route.get('num_waypoints', len(route['path']))}")
            st.write(f"**Battery Usage:** {battery_used:.1f}%")
            if 'iterations' in route:
                st.write(f"**A* Iterations:** {route['iterations']}")
    
    else:
        st.markdown('<div class="info-box">👈 Calculate a route to see details</div>', unsafe_allow_html=True)
        
        # Help section
        with st.expander("📖 How to Use"):
            st.markdown("""
            **Steps:**
            1. Select input method
            2. Choose start & end points
            3. Adjust battery level
            4. Click 'Calculate'
            
            **Features:**
            - ✅ A* optimal pathfinding
            - ✅ Battery management
            - ✅ Auto charging stops
            - ✅ Obstacle avoidance
            - ✅ Dynamic network expansion
            """)
    
    # Legend
    st.markdown("---")
    st.markdown("### 📍 Legend")
    st.markdown("""
    🟢 Start Point  
    🔴 End Point  
    ⚡ Charging Station  
    🚧 Obstacle (avoid radius)  
    🔵 Calculated Route  
    👤 User Contributed
    """)

# Footer
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: #666; padding: 1rem;'>
    <p><b>🚚 EV Delivery Route Planner</b> | Built with A* Algorithm</p>
    <p style='font-size: 0.9em;'>Features: Battery Management • Obstacle Avoidance • Dynamic Network • Charging Optimization</p>
</div>
""", unsafe_allow_html=True)