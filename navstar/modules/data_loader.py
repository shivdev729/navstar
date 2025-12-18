"""
Data Loader Module - Final Production Version
Handles loading and cleaning of GeoJSON data for roads, charging stations, and obstacles
"""

import json
import geojson
from pathlib import Path
from typing import Dict, List


class DataLoader:
    """
    Loads and processes geographical data from GeoJSON files
    """
    
    def __init__(self, data_dir: str = "data", include_user_contributions: bool = True):
        """
        Initialize the data loader
        
        Args:
            data_dir: Directory containing GeoJSON files
            include_user_contributions: Whether to include user-contributed data
        """
        self.data_dir = Path(data_dir)
        self.include_user_contributions = include_user_contributions
        self.roads = []
        self.charging_stations = []
        self.obstacles = []
        
        # Create data directory if needed
        self.data_dir.mkdir(exist_ok=True)
        
        # Load data
        self._load_data()
    
    def _load_data(self):
        """Load data from files or create sample data"""
        try:
            self._load_roads()
        except FileNotFoundError:
            self._create_sample_roads()
            
        try:
            self._load_charging_stations()
        except FileNotFoundError:
            self._create_sample_charging_stations()
            
        try:
            self._load_obstacles()
        except FileNotFoundError:
            self._create_sample_obstacles()
        
        # Load user contributions
        if self.include_user_contributions:
            self._load_user_contributions()
    
    def _load_roads(self):
        """Load road network from GeoJSON"""
        roads_file = self.data_dir / "roads.geojson"
        
        if roads_file.exists():
            with open(roads_file, 'r') as f:
                data = geojson.load(f)
                self.roads = self._clean_roads_data(data)
        else:
            raise FileNotFoundError("roads.geojson not found")
    
    def _load_charging_stations(self):
        """Load charging stations from GeoJSON"""
        stations_file = self.data_dir / "charging_stations.geojson"
        
        if stations_file.exists():
            with open(stations_file, 'r') as f:
                data = geojson.load(f)
                self.charging_stations = self._clean_stations_data(data)
        else:
            raise FileNotFoundError("charging_stations.geojson not found")
    
    def _load_obstacles(self):
        """Load obstacles from GeoJSON"""
        obstacles_file = self.data_dir / "obstacles.geojson"
        
        if obstacles_file.exists():
            with open(obstacles_file, 'r') as f:
                data = geojson.load(f)
                self.obstacles = self._clean_obstacles_data(data)
        else:
            raise FileNotFoundError("obstacles.geojson not found")
    
    def _clean_roads_data(self, geojson_data: Dict) -> List[Dict]:
        """Clean and validate road network data"""
        cleaned_roads = []
        
        for feature in geojson_data.get('features', []):
            if feature['geometry']['type'] != 'LineString':
                continue
            
            coords = feature['geometry']['coordinates']
            
            if len(coords) < 2:
                continue
            
            # Convert to (lat, lon) format
            cleaned_coords = []
            for coord in coords:
                if len(coord) >= 2:
                    # GeoJSON is [lon, lat], we want [lat, lon]
                    cleaned_coords.append((coord[1], coord[0]))
            
            if len(cleaned_coords) >= 2:
                road = {
                    'coordinates': cleaned_coords,
                    'properties': feature.get('properties', {}),
                    'name': feature.get('properties', {}).get('name', 'Unnamed Road')
                }
                cleaned_roads.append(road)
        
        return cleaned_roads
    
    def _clean_stations_data(self, geojson_data: Dict) -> List[Dict]:
        """Clean and validate charging station data"""
        cleaned_stations = []
        
        for feature in geojson_data.get('features', []):
            if feature['geometry']['type'] != 'Point':
                continue
            
            coords = feature['geometry']['coordinates']
            
            if len(coords) >= 2:
                # GeoJSON is [lon, lat], we want [lat, lon]
                station = {
                    'coords': (coords[1], coords[0]),
                    'name': feature.get('properties', {}).get('name', 'Charging Station'),
                    'power': feature.get('properties', {}).get('power_kw', 50),
                    'available': feature.get('properties', {}).get('available', True),
                    'user_contributed': feature.get('properties', {}).get('user_contributed', False)
                }
                cleaned_stations.append(station)
        
        return cleaned_stations
    
    def _clean_obstacles_data(self, geojson_data: Dict) -> List[Dict]:
        """Clean and validate obstacle data"""
        cleaned_obstacles = []
        
        for feature in geojson_data.get('features', []):
            geom_type = feature['geometry']['type']
            
            if geom_type == 'Point':
                coords = feature['geometry']['coordinates']
                if len(coords) >= 2:
                    obstacle = {
                        'type': 'point',
                        'coords': (coords[1], coords[0]),
                        'radius': feature.get('properties', {}).get('radius_km', 0.5),
                        'description': feature.get('properties', {}).get('description', 'Obstacle'),
                        'user_contributed': feature.get('properties', {}).get('user_contributed', False)
                    }
                    cleaned_obstacles.append(obstacle)
            
            elif geom_type == 'Polygon':
                coords = feature['geometry']['coordinates'][0]
                polygon_coords = [(c[1], c[0]) for c in coords if len(c) >= 2]
                
                if len(polygon_coords) >= 3:
                    obstacle = {
                        'type': 'polygon',
                        'coords': polygon_coords,
                        'description': feature.get('properties', {}).get('description', 'Closed Area'),
                        'user_contributed': feature.get('properties', {}).get('user_contributed', False)
                    }
                    cleaned_obstacles.append(obstacle)
        
        return cleaned_obstacles
    
    def _create_sample_roads(self):
        """Create sample road network for Delhi NCR"""
        sample_roads = [
            # Central Delhi network
            [(28.6139, 77.2090), (28.6200, 77.2200), (28.6300, 77.2300)],
            [(28.6300, 77.2300), (28.6350, 77.2400), (28.6400, 77.2500)],
            
            # Delhi to Noida
            [(28.6300, 77.2300), (28.6100, 77.2600), (28.5900, 77.2900)],
            [(28.5900, 77.2900), (28.5700, 77.3100), (28.5500, 77.3300)],
            [(28.5500, 77.3300), (28.5400, 77.3600), (28.5355, 77.3910)],
            
            # Delhi to Gurgaon
            [(28.6139, 77.2090), (28.5900, 77.1800), (28.5700, 77.1500)],
            [(28.5700, 77.1500), (28.5400, 77.1200), (28.5100, 77.0950)],
            [(28.5100, 77.0950), (28.4900, 77.0850), (28.4700, 77.0750)],
            
            # Noida internal
            [(28.5700, 77.3100), (28.5800, 77.3250), (28.5900, 77.3400)],
            [(28.5500, 77.3300), (28.5600, 77.3450), (28.5700, 77.3600)],
            
            # Gurgaon internal
            [(28.5100, 77.0950), (28.5000, 77.0800), (28.4900, 77.0650)],
            [(28.4900, 77.0850), (28.4800, 77.0750), (28.4700, 77.0650)],
            
            # Connecting roads
            [(28.6200, 77.2200), (28.6100, 77.2400), (28.6000, 77.2600)],
            [(28.6000, 77.2600), (28.5900, 77.2750), (28.5800, 77.2900)],
            [(28.5900, 77.1800), (28.5800, 77.2000), (28.5700, 77.2200)],
            [(28.5700, 77.2200), (28.5600, 77.2400), (28.5500, 77.2600)],
        ]
        
        geojson_data = {
            "type": "FeatureCollection",
            "features": []
        }
        
        for i, road in enumerate(sample_roads):
            feature = {
                "type": "Feature",
                "geometry": {
                    "type": "LineString",
                    "coordinates": [[lon, lat] for lat, lon in road]
                },
                "properties": {
                    "name": f"Road {i+1}",
                    "type": "primary"
                }
            }
            geojson_data["features"].append(feature)
        
        # Save
        roads_file = self.data_dir / "roads.geojson"
        with open(roads_file, 'w') as f:
            json.dump(geojson_data, f, indent=2)
        
        self.roads = self._clean_roads_data(geojson_data)
        print(f"✓ Created {len(self.roads)} sample roads")
    
    def _create_sample_charging_stations(self):
        """Create sample charging stations"""
        stations = [
            {"lat": 28.6250, "lon": 77.2150, "name": "Central Delhi EV Hub", "power": 150},
            {"lat": 28.5600, "lon": 77.3100, "name": "Noida Sector 18 Charging", "power": 100},
            {"lat": 28.5200, "lon": 77.0800, "name": "Gurgaon Cyber Hub Station", "power": 120},
            {"lat": 28.5800, "lon": 77.2500, "name": "East Delhi Charging Point", "power": 80},
            {"lat": 28.5400, "lon": 77.2000, "name": "South Delhi EV Station", "power": 100},
            {"lat": 28.6100, "lon": 77.2700, "name": "ITO Charging Hub", "power": 90},
            {"lat": 28.5500, "lon": 77.3500, "name": "Noida Sector 62 Station", "power": 110},
        ]
        
        geojson_data = {
            "type": "FeatureCollection",
            "features": []
        }
        
        for station in stations:
            feature = {
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": [station["lon"], station["lat"]]
                },
                "properties": {
                    "name": station["name"],
                    "power_kw": station["power"],
                    "available": True
                }
            }
            geojson_data["features"].append(feature)
        
        # Save
        stations_file = self.data_dir / "charging_stations.geojson"
        with open(stations_file, 'w') as f:
            json.dump(geojson_data, f, indent=2)
        
        self.charging_stations = self._clean_stations_data(geojson_data)
        print(f"✓ Created {len(self.charging_stations)} sample charging stations")
    
    def _create_sample_obstacles(self):
        """Create sample obstacles"""
        obstacles = [
            {"lat": 28.5900, "lon": 77.2600, "radius": 0.3, "desc": "Construction Zone - Ring Road"},
            {"lat": 28.5300, "lon": 77.1800, "radius": 0.5, "desc": "Road Repair - NH8"},
            {"lat": 28.5700, "lon": 77.3300, "radius": 0.2, "desc": "Traffic Incident - DND Flyway"},
            {"lat": 28.6050, "lon": 77.2250, "radius": 0.15, "desc": "Waterlogging - CP Area"},
        ]
        
        geojson_data = {
            "type": "FeatureCollection",
            "features": []
        }
        
        for obstacle in obstacles:
            feature = {
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": [obstacle["lon"], obstacle["lat"]]
                },
                "properties": {
                    "radius_km": obstacle["radius"],
                    "description": obstacle["desc"]
                }
            }
            geojson_data["features"].append(feature)
        
        # Save
        obstacles_file = self.data_dir / "obstacles.geojson"
        with open(obstacles_file, 'w') as f:
            json.dump(geojson_data, f, indent=2)
        
        self.obstacles = self._clean_obstacles_data(geojson_data)
        print(f"✓ Created {len(self.obstacles)} sample obstacles")
    
    def _load_user_contributions(self):
        """Load user-contributed data"""
        # Load user charging stations
        user_stations_file = self.data_dir / "user_charging_stations.geojson"
        if user_stations_file.exists():
            try:
                with open(user_stations_file, 'r') as f:
                    data = geojson.load(f)
                    user_stations = self._clean_stations_data(data)
                    for station in user_stations:
                        station['user_contributed'] = True
                    self.charging_stations.extend(user_stations)
                    print(f"✓ Loaded {len(user_stations)} user charging stations")
            except Exception as e:
                print(f"⚠ Error loading user stations: {e}")
        
        # Load user obstacles
        user_obstacles_file = self.data_dir / "user_obstacles.geojson"
        if user_obstacles_file.exists():
            try:
                with open(user_obstacles_file, 'r') as f:
                    data = geojson.load(f)
                    user_obstacles = self._clean_obstacles_data(data)
                    for obstacle in user_obstacles:
                        obstacle['user_contributed'] = True
                    self.obstacles.extend(user_obstacles)
                    print(f"✓ Loaded {len(user_obstacles)} user obstacles")
            except Exception as e:
                print(f"⚠ Error loading user obstacles: {e}")
    
    def get_summary(self) -> Dict:
        """Get summary of loaded data"""
        return {
            'roads': len(self.roads),
            'charging_stations': len(self.charging_stations),
            'obstacles': len(self.obstacles),
            'user_stations': sum(1 for s in self.charging_stations if s.get('user_contributed')),
            'user_obstacles': sum(1 for o in self.obstacles if o.get('user_contributed'))
        }
    
    def reload_data(self):
        """Reload all data including user contributions"""
        self.roads = []
        self.charging_stations = []
        self.obstacles = []
        self._load_data()