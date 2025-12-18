"""
A* Route Planner for Delivery Drivers
Main Streamlit Application

Run with: streamlit run app.py
"""

import streamlit as st
import folium
from streamlit_folium import st_folium
import json
from pathlib import Path

# Import our custom modules
from modules.data_loader import DataLoader
from modules.graph_builder import GraphBuilder
from modules.route_calculator import RouteCalculator
from modules.visualizer import MapVisualizer

# Page configuration
st.set_page_config(
    page_title="Delivery Route Planner",
    page_icon="🚚",
    layout="wide"
)

# Initialize session state
if 'start_point' not in st.session_state:
    st.session_state.start_point = None
if 'end_point' not in st.session_state:
    st.session_state.end_point = None
if 'route' not in st.session_state:
    st.session_state.route = None
if 'battery_level' not in st.session_state:
    st.session_state.battery_level = 80.0

# App header
st.title("🚚 Delivery Route Planner with A*")
st.markdown("Find optimal routes considering battery charge and obstacles")

# Sidebar for inputs
with st.sidebar:
    st.header("Route Configuration")
    
    # Battery level
    battery = st.slider(
        "Current Battery Level (%)",
        min_value=0,
        max_value=100,
        value=int(st.session_state.battery_level),
        step=5
    )
    st.session_state.battery_level = float(battery)
    
    # Vehicle range
    max_range = st.number_input(
        "Vehicle Range (km)",
        min_value=50,
        max_value=500,
        value=200,
        step=10
    )
    
    st.divider()
    
    # Input method selection
    st.subheader("Select Points")
    input_method = st.radio(
        "Input Method",
        ["Click on Map", "Enter Coordinates", "Search Location"],
        help="Choose how to select start and end points"
    )
    
    if input_method == "Enter Coordinates":
        st.markdown("**Start Point**")
        start_lat = st.number_input("Start Latitude", value=28.6139, format="%.6f", key="start_lat")
        start_lon = st.number_input("Start Longitude", value=77.2090, format="%.6f", key="start_lon")
        
        st.markdown("**End Point**")
        end_lat = st.number_input("End Latitude", value=28.5355, format="%.6f", key="end_lat")
        end_lon = st.number_input("End Longitude", value=77.3910, format="%.6f", key="end_lon")
        
        if st.button("Set Points from Coordinates"):
            st.session_state.start_point = (start_lat, start_lon)
            st.session_state.end_point = (end_lat, end_lon)
            st.success("Points set successfully!")
    
    elif input_method == "Search Location":
        st.markdown("**Start Location**")
        start_location = st.text_input("Start address", placeholder="e.g., Connaught Place, Delhi")
        
        st.markdown("**End Location**")
        end_location = st.text_input("End address", placeholder="e.g., Noida Sector 18")
        
        st.info("💡 Location search uses approximate coordinates. For exact locations, use coordinates or map clicking.")
        
        if st.button("Search Locations"):
            # Simplified geocoding (in production, use a geocoding API)
            location_db = {
                "connaught place": (28.6315, 77.2167),
                "india gate": (28.6129, 77.2295),
                "noida sector 18": (28.5678, 77.3249),
                "delhi airport": (28.5562, 77.1000),
                "gurgaon cyber city": (28.4950, 77.0890)
            }
            
            start_found = None
            end_found = None
            
            for key, coords in location_db.items():
                if start_location.lower() in key:
                    start_found = coords
                if end_location.lower() in key:
                    end_found = coords
            
            if start_found and end_found:
                st.session_state.start_point = start_found
                st.session_state.end_point = end_found
                st.success(f"Found locations!")
            else:
                st.warning("Location not found. Try coordinates or map clicking instead.")
    
    st.divider()
    
    # if st.session_state.start_point and st.session_state.end_point:
    #     with st.spinner("Calculating optimal route..."):
    #         try:
    #             # Load base data
    #             data_loader = DataLoader(include_user_contributions=True)
                
    #             # Use dynamic graph builder
    #             from modules.dynamic_graph_builder import DynamicGraphBuilder
                
    #             graph_builder = DynamicGraphBuilder(
    #                 data_loader.roads,
    #                 data_loader.charging_stations,
    #                 data_loader.obstacles,
    #                 enable_dynamic_expansion=True  # Enable OSM expansion
    #             )
                
    #             # Calculator will trigger expansion automatically
    #             calculator = RouteCalculator(
    #                 graph_builder,  # Pass the dynamic builder
    #                 data_loader.charging_stations,
    #                 battery_level=st.session_state.battery_level,
    #                 max_range=max_range
    #             )
                
    #             route = calculator.find_route(
    #                 st.session_state.start_point,
    #                 st.session_state.end_point
    #             )
                
    #             st.session_state.route = route
    #             st.success("✅ Route calculated successfully!")
                
    #         except Exception as e:
    #             st.error(f"Error calculating route: {str(e)}")
    if st.button("🗺️ Calculate Route", type="primary", use_container_width=True):
        if st.session_state.start_point and st.session_state.end_point:
            with st.spinner("Calculating optimal route..."):
                try:
                    # Load base data
                    data_loader = DataLoader(include_user_contributions=True)
                    
                    # Use dynamic graph builder
                    from modules.dynamic_graph_builder import DynamicGraphBuilder
                    
                    graph_builder = DynamicGraphBuilder(
                        data_loader.roads,
                        data_loader.charging_stations,
                        data_loader.obstacles,
                        enable_dynamic_expansion=True  # Enable OSM expansion
                    )
                    
                    # Calculator will trigger expansion automatically
                    calculator = RouteCalculator(
                        graph_builder,  # Pass the dynamic builder
                        data_loader.charging_stations,
                        battery_level=st.session_state.battery_level,
                        max_range=max_range
                    )
                    
                    route = calculator.find_route(
                        st.session_state.start_point,
                        st.session_state.end_point
                    )
                    
                    st.session_state.route = route
                    st.success("✅ Route calculated successfully!")
                    
                except Exception as e:
                    st.error(f"Error calculating route: {str(e)}")
    # Clear route button
    if st.button("Clear Route", use_container_width=True):
        st.session_state.route = None
        st.session_state.start_point = None
        st.session_state.end_point = None
        st.rerun()

# Main content area
col1, col2 = st.columns([3, 1])

with col1:
    st.subheader("Interactive Map")
    
    # Load data for visualization
    data_loader = DataLoader()
    visualizer = MapVisualizer()
    
    # Create base map
    m = visualizer.create_base_map(
        charging_stations=data_loader.charging_stations,
        obstacles=data_loader.obstacles
    )
    
    # Add start and end markers
    if st.session_state.start_point:
        folium.Marker(
            st.session_state.start_point,
            popup="Start",
            icon=folium.Icon(color='green', icon='play', prefix='fa'),
            tooltip="Start Point"
        ).add_to(m)
    
    if st.session_state.end_point:
        folium.Marker(
            st.session_state.end_point,
            popup="End",
            icon=folium.Icon(color='red', icon='stop', prefix='fa'),
            tooltip="End Point"
        ).add_to(m)
    
    # Add route if calculated
    if st.session_state.route:
        visualizer.add_route_to_map(m, st.session_state.route)
    
    # Display map
    if input_method == "Click on Map":
        st.info("👆 Click on the map to set Start (green) and End (red) points")
    
    map_data = st_folium(
        m,
        width=None,
        height=600,
        returned_objects=["last_clicked"]
    )
    
    # Handle map clicks
    if input_method == "Click on Map" and map_data.get("last_clicked"):
        clicked_lat = map_data["last_clicked"]["lat"]
        clicked_lng = map_data["last_clicked"]["lng"]
        
        if not st.session_state.start_point:
            st.session_state.start_point = (clicked_lat, clicked_lng)
            st.rerun()
        elif not st.session_state.end_point:
            st.session_state.end_point = (clicked_lat, clicked_lng)
            st.rerun()

with col2:
    st.subheader("Route Details")
    
    if st.session_state.route:
        route = st.session_state.route
        
        # Distance
        st.metric("Total Distance", f"{route['total_distance']:.2f} km")
        
        # Estimated time (assuming 40 km/h average)
        est_time = (route['total_distance'] / 40) * 60
        st.metric("Estimated Time", f"{int(est_time)} min")
        
        # Battery info
        battery_used = (route['total_distance'] / max_range) * 100
        remaining_battery = st.session_state.battery_level - battery_used
        
        st.metric(
            "Battery After Trip",
            f"{max(0, remaining_battery):.1f}%",
            delta=f"-{battery_used:.1f}%"
        )
        
        # Charging stops
        if route['charging_stops']:
            st.markdown("### ⚡ Charging Stops")
            for i, stop in enumerate(route['charging_stops'], 1):
                st.write(f"{i}. {stop['name']}")
                st.caption(f"📍 {stop['coords'][0]:.4f}, {stop['coords'][1]:.4f}")
        else:
            st.success("✅ No charging stops needed!")
        
        # Obstacles avoided
        st.markdown("### 🚧 Route Status")
        if route.get('obstacles_avoided'):
            st.warning(f"Avoided {len(route['obstacles_avoided'])} obstacles")
        else:
            st.success("Clear route - no obstacles!")
    
    else:
        st.info("Calculate a route to see details here")
    
    # Legend
    st.markdown("---")
    st.markdown("### 📍 Map Legend")
    st.markdown("""
    - 🟢 **Green**: Start Point
    - 🔴 **Red**: End Point
    - ⚡ **Blue**: Charging Stations
    - 🚧 **Orange**: Obstacles
    - 🔵 **Blue Line**: Calculated Route
    """)

# Footer
st.markdown("---")
st.markdown(
    """
    <div style='text-align: center; color: gray;'>
    Built with Streamlit, Folium, and A* Algorithm | 
    Considers battery level and obstacles for optimal routing
    </div>
    """,
    unsafe_allow_html=True
)
# import streamlit as st
# import folium
# from folium.plugins import Draw
# from streamlit_folium import st_folium
# import osmnx as ox
# import networkx as nx
# from shapely.geometry import shape, Point

# st.set_page_config(layout="wide")

# # EV Routing Implementation
#     # 1. A* 
#     # 2. GeoJSON Obstacles
#     # 3. Folium Drawin
    
# st.title("EV Router")

# # ---------------------------------------------------------------
# # 1. MAP SETUP
# # ---------------------------------------------------------------

# center = [37.7749, -122.4194]  # San Francisco by default
# m = folium.Map(location=center, zoom_start=13)

# draw = Draw(
#     draw_options={
#         "polyline": True,
#         "polygon": True,
#         "rectangle": True,
#         "circle": False,
#         "marker": True,
#     },
#     edit_options={"edit": True},
# )
# draw.add_to(m)

# st.write("## Draw obstacles, EV chargers (markers), and required paths below:")
# output = st_folium(m, width=1200, height=650)

# # extract GeoJSON data user drew
# geojson = output.get("all_drawings")

# if not geojson:
#     st.stop()

# st.write("### Extracted GeoJSON:")
# st.json(geojson)

# # ---------------------------------------------------------------
# # 2. SEPARATE FEATURES
# # ---------------------------------------------------------------

# obstacles = []
# ev_stations = []
# user_paths = []

# for f in geojson:
#     g = f["geometry"]["type"]
#     if g in ("Polygon", "MultiPolygon", "Rectangle"):
#         obstacles.append(f)
#     elif g == "Point":
#         ev_stations.append(f)
#     elif g == "LineString":
#         user_paths.append(f)

# st.write("### Obstacles:", len(obstacles))
# st.write("### EV Stations:", len(ev_stations))
# st.write("### User-defined Paths:", len(user_paths))

# # ---------------------------------------------------------------
# # 3. LOAD ROAD NETWORK
# # ---------------------------------------------------------------

# st.write("### Loading road network (OSM)...")
# place = "San Francisco, California, USA"
# G = ox.graph_from_place(place, network_type="drive")
# G = ox.project_graph(G)

# # ---------------------------------------------------------------
# # 4. REMOVE OBSTACLES FROM GRAPH
# # ---------------------------------------------------------------

# from shapely.geometry import Polygon

# # ---------------------------------------------------------------
# # 4. REMOVE OBSTACLES FROM GRAPH
# # ---------------------------------------------------------------

# total_removed = 0  # <-- FIX

# for obs in obstacles:
#     poly = shape(obs["geometry"])

#     # If graph is projected, project obstacle too
#     try:
#         poly_proj, _ = ox.project_geometry(poly)
#     except:
#         poly_proj = poly  # fallback

#     remove_nodes = []  # defined *inside* loop, OK here
#     for n, data in G.nodes(data=True):
#         pt = Point(data["x"], data["y"])
#         if poly_proj.contains(pt):
#             remove_nodes.append(n)

#     G.remove_nodes_from(remove_nodes)
#     total_removed += len(remove_nodes)

# st.write(f"Removed {total_removed} nodes inside obstacles.")


# # st.write("Removed", len(remove_nodes), "nodes inside obstacles.")

# # ---------------------------------------------------------------
# # 5. PROCESS EV CHARGING STATIONS
# # ---------------------------------------------------------------

# charger_points = [shape(s["geometry"]) for s in ev_stations]

# # ---------------------------------------------------------------
# # 6. GET START & END LOCATIONS
# # ---------------------------------------------------------------

# st.write("### Enter Start & End Coordinates")

# col1, col2 = st.columns(2)
# with col1:
#     start_lat = st.number_input("Start Lat", value=37.7749)
#     start_lon = st.number_input("Start Lon", value=-122.4194)
# with col2:
#     end_lat = st.number_input("End Lat", value=37.7840)
#     end_lon = st.number_input("End Lon", value=-122.4094)

# start_node = ox.nearest_nodes(G, start_lon, start_lat)
# end_node = ox.nearest_nodes(G, end_lon, end_lat)

# # ---------------------------------------------------------------
# # 7. BATTERY & EV ROUTING SETTINGS
# # ---------------------------------------------------------------

# st.write("### EV Settings")

# battery_range_km = st.slider("Battery range (km)", 10, 300, 50)

# # convert graph to km
# def edge_length_km(u, v):
#     return G[u][v][0]['length'] / 1000


# # ---------------------------------------------------------------
# # 8. A* SEARCH with EV CHARGING
# # ---------------------------------------------------------------

# def reachable_with_battery(route):
#     dist = 0
#     for i in range(len(route)-1):
#         dist += edge_length_km(route[i], route[i+1])
#         if dist > battery_range_km:
#             return False
#     return True
# # Try simulated annealing
# def nearest_charger(node):
#     x = G.nodes[node]["x"]
#     y = G.nodes[node]["y"]
#     pt = Point(x, y)
#     if not charger_points:
#         return None
#     dists = [pt.distance(c) for c in charger_points]
#     return charger_points[dists.index(min(dists))]

# st.write("### Computing route...")

# try:
#     route = nx.astar_path(G, start_node, end_node, weight="length")
#     print(f"Route :{route}")
# except:
#     st.error("No path found.")
#     st.stop()

# # If not reachable → route via charger
# if not reachable_with_battery(route):
#     st.warning("Direct route not reachable. Routing via EV charger.")

#     charger = nearest_charger(start_node)
#     if charger:
#         cx, cy = charger.x, charger.y
#         charger_node = ox.nearest_nodes(G, cx, cy)

#         route1 = nx.astar_path(G, start_node, charger_node, weight="length")
#         route2 = nx.astar_path(G, charger_node, end_node, weight="length")
#         route = route1 + route2[1:]

# # ---------------------------------------------------------------
# # 9. DRAW ROUTE ON FOLIUM
# # ---------------------------------------------------------------

# route_coords = [(G.nodes[n]['y'], G.nodes[n]['x']) for n in route]
# print(route_coords)

# folium.PolyLine(route_coords, color="red", weight=5).add_to(m)
# folium.Marker([start_lat, start_lon], tooltip="Start").add_to(m)
# folium.Marker([end_lat, end_lon], tooltip="End").add_to(m)

# st.write("### Final Route:")
# st_folium(m, width=1200, height=650)
