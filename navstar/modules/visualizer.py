"""
Map Visualizer Module - Final Production Version
Creates interactive Folium maps with all features
"""

import folium
from folium import plugins
from typing import List, Dict, Tuple


class MapVisualizer:
    """
    Creates interactive maps for route visualization
    """
    
    def __init__(self, default_location: Tuple[float, float] = (28.6139, 77.2090)):
        """
        Initialize visualizer
        
        Args:
            default_location: Default map center (lat, lon)
        """
        self.default_location = default_location
        self.default_zoom = 11
    
    def create_base_map(self, charging_stations: List[Dict] = None, 
                       obstacles: List[Dict] = None) -> folium.Map:
        """
        Create base map with charging stations and obstacles
        
        Args:
            charging_stations: List of charging stations
            obstacles: List of obstacles
            
        Returns:
            Folium map object
        """
        # Create map
        m = folium.Map(
            location=self.default_location,
            zoom_start=self.default_zoom,
            tiles='OpenStreetMap',
            control_scale=True
        )
        
        # Add charging stations
        if charging_stations:
            self._add_charging_stations(m, charging_stations)
        
        # Add obstacles with circular radius
        if obstacles:
            self._add_obstacles(m, obstacles)
        
        # Add fullscreen control
        plugins.Fullscreen(
            position='topleft',
            title='Fullscreen',
            title_cancel='Exit fullscreen',
            force_separate_button=True
        ).add_to(m)
        
        return m
    
    def _add_charging_stations(self, m: folium.Map, stations: List[Dict]):
        """Add charging station markers"""
        for station in stations:
            is_user = station.get('user_contributed', False)
            color = 'lightblue' if is_user else 'blue'
            
            # Popup
            badge = " 👤" if is_user else ""
            popup_html = f"""
            <div style="font-family: Arial; width: 220px;">
                <h4 style="margin: 0 0 10px 0; color: #2196F3;">
                    ⚡ {station['name']}{badge}
                </h4>
                <p style="margin: 5px 0;"><b>Power:</b> {station['power']} kW</p>
                <p style="margin: 5px 0;"><b>Status:</b> 
                    {'✅ Available' if station.get('available', True) else '🔴 Busy'}
                </p>
                <p style="margin: 5px 0; font-size: 0.9em; color: #666;">
                    📍 {station['coords'][0]:.4f}, {station['coords'][1]:.4f}
                </p>
                {f"<p style='margin: 5px 0; font-size: 0.8em; color: #999;'>👤 User Contributed</p>" if is_user else ""}
            </div>
            """
            
            # Marker
            folium.Marker(
                location=station['coords'],
                popup=folium.Popup(popup_html, max_width=250),
                tooltip=f"⚡ {station['name']}",
                icon=folium.Icon(color=color, icon='bolt', prefix='fa')
            ).add_to(m)
            
            # Coverage circle
            folium.Circle(
                location=station['coords'],
                radius=200,  # 200m coverage
                color='#2196F3' if not is_user else '#81D4FA',
                fill=True,
                fillColor='#2196F3' if not is_user else '#81D4FA',
                fillOpacity=0.1,
                weight=1
            ).add_to(m)
    
    def _add_obstacles(self, m: folium.Map, obstacles: List[Dict]):
        """Add obstacle markers with circular avoidance radius"""
        for obstacle in obstacles:
            is_user = obstacle.get('user_contributed', False)
            
            if obstacle['type'] == 'point':
                badge = " 👤" if is_user else ""
                popup_html = f"""
                <div style="font-family: Arial; width: 200px;">
                    <h4 style="margin: 0 0 10px 0; color: #FF9800;">
                        🚧 Obstacle{badge}
                    </h4>
                    <p style="margin: 5px 0;">{obstacle['description']}</p>
                    <p style="margin: 5px 0; font-size: 0.9em;">
                        <b>Avoidance Radius:</b> {obstacle['radius']:.2f} km
                    </p>
                    {f"<p style='margin: 5px 0; font-size: 0.8em; color: #999;'>👤 User Reported</p>" if is_user else ""}
                </div>
                """
                
                # Marker
                folium.Marker(
                    location=obstacle['coords'],
                    popup=folium.Popup(popup_html, max_width=220),
                    tooltip=f"🚧 {obstacle['description']}",
                    icon=folium.Icon(color='orange', icon='exclamation-triangle', prefix='fa')
                ).add_to(m)
                
                # Avoidance radius circle
                folium.Circle(
                    location=obstacle['coords'],
                    radius=obstacle['radius'] * 1000,  # km to meters
                    color='#FF9800',
                    fill=True,
                    fillColor='#FF9800',
                    fillOpacity=0.25,
                    weight=2,
                    dashArray='5, 5'
                ).add_to(m)
            
            elif obstacle['type'] == 'polygon':
                badge = " 👤" if is_user else ""
                popup_html = f"""
                <div style="font-family: Arial; width: 200px;">
                    <h4 style="margin: 0 0 10px 0; color: #FF5722;">
                        🚧 Closed Area{badge}
                    </h4>
                    <p style="margin: 5px 0;">{obstacle['description']}</p>
                    {f"<p style='margin: 5px 0; font-size: 0.8em; color: #999;'>👤 User Reported</p>" if is_user else ""}
                </div>
                """
                
                folium.Polygon(
                    locations=obstacle['coords'],
                    popup=folium.Popup(popup_html, max_width=220),
                    tooltip=f"🚧 {obstacle['description']}",
                    color='#FF5722',
                    fill=True,
                    fillColor='#FF5722',
                    fillOpacity=0.3,
                    weight=2
                ).add_to(m)
    
    def add_route_to_map(self, m: folium.Map, route: Dict):
        """
        Add calculated route to map
        
        Args:
            m: Folium map
            route: Route dictionary from RouteCalculator
        """
        if not route.get('path'):
            return
        
        path = route['path']
        
        # Route line
        folium.PolyLine(
            locations=path,
            color='#4CAF50',
            weight=6,
            opacity=0.8,
            tooltip=f"Route: {route['total_distance']:.2f} km"
        ).add_to(m)
        
        # Animated route
        plugins.AntPath(
            locations=path,
            color='#4CAF50',
            weight=4,
            opacity=0.6,
            delay=1000,
            dash_array=[10, 20]
        ).add_to(m)
        
        # Waypoint markers
        step = max(1, len(path) // 15)  # Show ~15 waypoints
        for i, point in enumerate(path):
            if i % step == 0 and i not in [0, len(path)-1]:
                folium.CircleMarker(
                    location=point,
                    radius=4,
                    color='#4CAF50',
                    fill=True,
                    fillColor='#4CAF50',
                    fillOpacity=0.8
                ).add_to(m)
        
        # Charging stops
        for i, station in enumerate(route.get('charging_stops', []), 1):
            popup_html = f"""
            <div style="font-family: Arial; width: 220px;">
                <h4 style="margin: 0 0 10px 0; color: #FF9800;">
                    ⚡ Charging Stop #{i}
                </h4>
                <p style="margin: 5px 0;"><b>{station['name']}</b></p>
                <p style="margin: 5px 0;">Power: {station['power']} kW</p>
                <p style="margin: 5px 0; font-size: 0.9em; color: #666;">
                    📍 {station['coords'][0]:.4f}, {station['coords'][1]:.4f}
                </p>
            </div>
            """
            
            folium.Marker(
                location=station['coords'],
                popup=folium.Popup(popup_html, max_width=250),
                tooltip=f"⚡ Charging Stop {i}",
                icon=folium.Icon(color='orange', icon='charging-station', prefix='fa')
            ).add_to(m)
        
        # Fit bounds
        if len(path) > 1:
            m.fit_bounds(path)
    
    def add_start_end_markers(self, m: folium.Map, 
                             start: Tuple[float, float], 
                             end: Tuple[float, float]):
        """Add start and end markers"""
        folium.Marker(
            location=start,
            popup='<b>🟢 Start Point</b>',
            tooltip='Start',
            icon=folium.Icon(color='green', icon='play', prefix='fa')
        ).add_to(m)
        
        folium.Marker(
            location=end,
            popup='<b>🔴 End Point</b>',
            tooltip='End',
            icon=folium.Icon(color='red', icon='stop', prefix='fa')
        ).add_to(m)