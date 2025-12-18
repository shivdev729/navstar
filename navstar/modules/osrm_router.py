"""
OSRM Integration Module - Final Production Version
Fast, reliable routing using OSRM API with OSM fallback
"""

import requests
import json
from pathlib import Path
from typing import List, Dict, Tuple, Optional
from datetime import datetime, timedelta


class OSRMRouter:
    """
    OSRM (Open Source Routing Machine) integration for fast routing
    """
    
    def __init__(self, base_url: str = "http://router.project-osrm.org"):
        """
        Initialize OSRM router
        
        Args:
            base_url: OSRM API URL (public demo server by default)
        """
        self.base_url = base_url
        self.cache_dir = Path("data/osrm_cache")
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.cache_expiry_hours = 24
        
        print(f"✓ OSRM router initialized: {base_url}")
    
    def get_route(self, start: Tuple[float, float], 
                  end: Tuple[float, float]) -> Optional[Dict]:
        """
        Get route from OSRM
        
        Args:
            start: (lat, lon) start
            end: (lat, lon) end
            
        Returns:
            Route data or None
        """
        # Check cache
        cache_key = f"{start[0]:.6f}_{start[1]:.6f}_{end[0]:.6f}_{end[1]:.6f}"
        cache_file = self.cache_dir / f"route_{cache_key}.json"
        
        if cache_file.exists():
            try:
                age = datetime.now() - datetime.fromtimestamp(cache_file.stat().st_mtime)
                if age < timedelta(hours=self.cache_expiry_hours):
                    with open(cache_file, 'r') as f:
                        return json.load(f)
            except:
                pass
        
        # OSRM expects lon,lat format
        url = f"{self.base_url}/route/v1/driving/{start[1]},{start[0]};{end[1]},{end[0]}"
        params = {
            'overview': 'full',
            'geometries': 'geojson',
            'steps': 'true'
        }
        
        try:
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            if data.get('code') == 'Ok' and data.get('routes'):
                route = data['routes'][0]
                
                # Cache result
                try:
                    with open(cache_file, 'w') as f:
                        json.dump(route, f)
                except:
                    pass
                
                return route
            
        except requests.exceptions.Timeout:
            print(f" OSRM timeout")
        except Exception as e:
            print(f" OSRM error: {e}")
        
        return None
    
    def extract_roads_from_route(self, route_data: Dict) -> List[Dict]:
        """
        Extract road segments from OSRM route
        
        Args:
            route_data: OSRM route response
            
        Returns:
            List of road segments
        """
        roads = []
        
        if not route_data or 'geometry' not in route_data:
            return roads
        
        geometry = route_data['geometry']
        
        if isinstance(geometry, dict) and 'coordinates' in geometry:
            coords = geometry['coordinates']
            
            # Create segments
            for i in range(len(coords) - 1):
                road = {
                    'coordinates': [
                        (coords[i][1], coords[i][0]),      # Convert to (lat, lon)
                        (coords[i+1][1], coords[i+1][0])
                    ],
                    'properties': {'source': 'osrm'},
                    'name': f'Route Segment {i+1}'
                }
                roads.append(road)
        
        return roads
    
    def get_nearest_road(self, point: Tuple[float, float]) -> Optional[Tuple[float, float]]:
        """Find nearest road point"""
        url = f"{self.base_url}/nearest/v1/driving/{point[1]},{point[0]}"
        
        try:
            response = requests.get(url, timeout=5)
            response.raise_for_status()
            data = response.json()
            
            if data.get('code') == 'Ok' and data.get('waypoints'):
                location = data['waypoints'][0]['location']
                return (location[1], location[0])  # Return as (lat, lon)
            
        except:
            pass
        
        return None
    
    def clear_cache(self):
        """Clear cached routes"""
        count = 0
        for f in self.cache_dir.glob("route_*.json"):
            f.unlink()
            count += 1
        print(f"✓ Cleared {count} cached routes")


class HybridRouter:
    """
    Hybrid routing with OSRM primary, OSM fallback
    """
    
    def __init__(self):
        """Initialize hybrid router"""
        self.osrm = OSRMRouter()
        self.osm_loader = None
        
        print("✓ Hybrid router initialized")
    
    def get_roads_for_route(self, start: Tuple[float, float], 
                           end: Tuple[float, float]) -> List[Dict]:
        """
        Get roads for route using best available method
        
        Args:
            start: (lat, lon) start
            end: (lat, lon) end
            
        Returns:
            List of road segments
        """
        # Try OSRM first
        print(" Attempting OSRM routing...")
        route_data = self.osrm.get_route(start, end)
        
        if route_data:
            roads = self.osrm.extract_roads_from_route(route_data)
            if roads:
                print(f" OSRM: {len(roads)} segments")
                return roads
        
        # Fallback to OSM
        print(" Falling back to OSM...")
        try:
            from modules.osm_loader import OSMRoadLoader
            
            if self.osm_loader is None:
                self.osm_loader = OSMRoadLoader()
            
            geojson = self.osm_loader.expand_network_for_route(start, end, buffer_km=2)
            
            if geojson.get('features'):
                from modules.data_loader import DataLoader
                data_loader = DataLoader()
                roads = data_loader._clean_roads_data(geojson)
                print(f" OSM: {len(roads)} segments")
                return roads
        
        except Exception as e:
            print(f" OSM failed: {e}")
        
        print(" No roads available")
        return []
    
    def snap_to_road(self, point: Tuple[float, float]) -> Tuple[float, float]:
        """Snap point to nearest road"""
        snapped = self.osrm.get_nearest_road(point)
        return snapped if snapped else point