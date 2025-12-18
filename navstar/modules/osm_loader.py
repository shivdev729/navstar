"""
OSM Loader Module - Final Production Version
Downloads road data from OpenStreetMap Overpass API
"""

import requests
import json
import math
from pathlib import Path
from typing import Dict
from datetime import datetime, timedelta


class OSMRoadLoader:
    """
    Fetch road networks from OpenStreetMap
    """
    
    def __init__(self, cache_dir: str = "data/osm_cache"):
        """
        Initialize OSM loader
        
        Args:
            cache_dir: Cache directory
        """
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.overpass_url = "https://overpass-api.de/api/interpreter"
        self.cache_expiry_days = 30
    
    def get_roads_in_bbox(self, min_lat: float, min_lon: float, 
                         max_lat: float, max_lon: float) -> Dict:
        """
        Fetch roads in bounding box
        
        Args:
            min_lat, min_lon: SW corner
            max_lat, max_lon: NE corner
            
        Returns:
            GeoJSON FeatureCollection
        """
        # Check cache
        cache_key = f"{min_lat:.4f}_{min_lon:.4f}_{max_lat:.4f}_{max_lon:.4f}"
        cache_file = self.cache_dir / f"roads_{cache_key}.json"
        
        if cache_file.exists():
            try:
                age = datetime.now() - datetime.fromtimestamp(cache_file.stat().st_mtime)
                if age < timedelta(days=self.cache_expiry_days):
                    print(f"  ⚡ Using cached data")
                    with open(cache_file, 'r') as f:
                        return json.load(f)
            except:
                pass
        
        # Build query
        road_types = ['motorway', 'trunk', 'primary', 'secondary', 
                     'tertiary', 'residential', 'unclassified']
        road_filter = '|'.join(road_types)
        
        query = f"""
        [out:json][timeout:15];
        (
          way["highway"~"^({road_filter})$"]({min_lat},{min_lon},{max_lat},{max_lon});
        );
        out geom;
        """
        
        try:
            print(f"  🌐 Querying OpenStreetMap...")
            response = requests.post(
                self.overpass_url,
                data={'data': query},
                timeout=15
            )
            
            if response.status_code == 429:
                print(f"  ⏸️  Rate limited")
                return self._empty_geojson()
            
            response.raise_for_status()
            osm_data = response.json()
            
            # Convert to GeoJSON
            geojson = self._osm_to_geojson(osm_data)
            
            # Cache if successful
            if geojson.get('features'):
                try:
                    with open(cache_file, 'w') as f:
                        json.dump(geojson, f, indent=2)
                    print(f"  💾 Cached")
                except:
                    pass
            
            return geojson
            
        except requests.exceptions.Timeout:
            print(f"  ⏰ Request timeout")
            return self._empty_geojson()
        except Exception as e:
            print(f"  ❌ Error: {e}")
            return self._empty_geojson()
    
    def _osm_to_geojson(self, osm_data: Dict) -> Dict:
        """Convert OSM JSON to GeoJSON"""
        features = []
        
        for element in osm_data.get('elements', []):
            if element.get('type') == 'way' and 'geometry' in element:
                coords = [[node['lon'], node['lat']] for node in element['geometry']]
                
                if len(coords) < 2:
                    continue
                
                tags = element.get('tags', {})
                
                feature = {
                    'type': 'Feature',
                    'geometry': {
                        'type': 'LineString',
                        'coordinates': coords
                    },
                    'properties': {
                        'name': tags.get('name', 'Unnamed Road'),
                        'highway': tags.get('highway', 'unknown'),
                        'source': 'openstreetmap'
                    }
                }
                features.append(feature)
        
        return {
            'type': 'FeatureCollection',
            'features': features
        }
    
    def _empty_geojson(self) -> Dict:
        """Return empty GeoJSON"""
        return {
            'type': 'FeatureCollection',
            'features': []
        }
    
    def get_roads_around_point(self, lat: float, lon: float, 
                               radius_km: float = 5) -> Dict:
        """
        Fetch roads around a point
        
        Args:
            lat, lon: Center point
            radius_km: Radius in km
            
        Returns:
            GeoJSON FeatureCollection
        """
        # Convert to bbox
        lat_delta = radius_km / 111.0
        lon_delta = radius_km / (111.0 * abs(math.cos(math.radians(lat))))
        
        return self.get_roads_in_bbox(
            lat - lat_delta,
            lon - lon_delta,
            lat + lat_delta,
            lon + lon_delta
        )
    
    def expand_network_for_route(self, start, end, buffer_km: float = 2) -> Dict:
        """
        Fetch roads for entire route area
        
        Args:
            start: (lat, lon) start
            end: (lat, lon) end
            buffer_km: Buffer around route
            
        Returns:
            GeoJSON FeatureCollection
        """
        min_lat = min(start[0], end[0])
        max_lat = max(start[0], end[0])
        min_lon = min(start[1], end[1])
        max_lon = max(start[1], end[1])
        
        # Add buffer
        lat_buffer = buffer_km / 111.0
        lon_buffer = buffer_km / (111.0 * abs(math.cos(math.radians((min_lat + max_lat) / 2))))
        
        return self.get_roads_in_bbox(
            min_lat - lat_buffer,
            min_lon - lon_buffer,
            max_lat + lat_buffer,
            max_lon + lon_buffer
        )
    
    def clear_cache(self):
        """Clear all cached data"""
        count = 0
        for f in self.cache_dir.glob("roads_*.json"):
            f.unlink()
            count += 1
        print(f"✓ Cleared {count} cached files")