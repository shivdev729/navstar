"""
User Contributions Module
Manages user-submitted charging stations and obstacles
"""

import json
from pathlib import Path
from datetime import datetime, timedelta
from typing import List, Dict, Tuple, Optional
import uuid


class UserContributions:
    """
    Manages user-contributed data (charging stations and obstacles)
    """
    
    def __init__(self, data_dir: str = "data"):
        """
        Initialize user contributions manager
        
        Args:
            data_dir: Directory for storing user contributions
        """
        self.data_dir = Path(data_dir)
        self.contributions_file = self.data_dir / "user_contributions.json"
        
        # Create directory if needed
        self.data_dir.mkdir(exist_ok=True)
        
        # Initialize or load contributions
        self.contributions = self._load_contributions()
    
    def _load_contributions(self) -> Dict:
        """Load existing contributions or create new structure"""
        if self.contributions_file.exists():
            try:
                with open(self.contributions_file, 'r') as f:
                    return json.load(f)
            except json.JSONDecodeError:
                return self._create_empty_structure()
        else:
            return self._create_empty_structure()
    
    def _create_empty_structure(self) -> Dict:
        """Create empty contributions structure"""
        return {
            'charging_stations': [],
            'obstacles': [],
            'metadata': {
                'last_updated': datetime.now().isoformat(),
                'total_contributions': 0
            }
        }
    
    def _save_contributions(self):
        """Save contributions to file"""
        self.contributions['metadata']['last_updated'] = datetime.now().isoformat()
        
        with open(self.contributions_file, 'w') as f:
            json.dump(self.contributions, f, indent=2)
    
    def add_charging_station(self, name: str, latitude: float, longitude: float, 
                            power_kw: int, notes: str = "") -> Dict:
        """
        Add a new charging station from user input
        
        Args:
            name: Station name
            latitude: Latitude coordinate
            longitude: Longitude coordinate
            power_kw: Charging power in kW
            notes: Additional notes
            
        Returns:
            Created station dictionary
        """
        station = {
            'id': str(uuid.uuid4()),
            'name': name,
            'latitude': latitude,
            'longitude': longitude,
            'power_kw': power_kw,
            'notes': notes,
            'contributed_at': datetime.now().isoformat(),
            'type': 'charging_station',
            'status': 'active'
        }
        
        self.contributions['charging_stations'].append(station)
        self.contributions['metadata']['total_contributions'] += 1
        self._save_contributions()
        
        return station
    
    def add_obstacle(self, description: str, latitude: float, longitude: float, 
                    radius_km: float = 0.5, notes: str = "", 
                    expiry_days: Optional[int] = 7) -> Dict:
        """
        Add a new obstacle from user input
        
        Args:
            description: Obstacle description
            latitude: Latitude coordinate
            longitude: Longitude coordinate
            radius_km: Affected radius in km
            notes: Additional notes
            expiry_days: Days until obstacle expires (None for permanent)
            
        Returns:
            Created obstacle dictionary
        """
        obstacle = {
            'id': str(uuid.uuid4()),
            'description': description,
            'latitude': latitude,
            'longitude': longitude,
            'radius_km': radius_km,
            'notes': notes,
            'contributed_at': datetime.now().isoformat(),
            'type': 'obstacle',
            'status': 'active'
        }
        
        # Add expiry date if temporary
        if expiry_days is not None:
            expiry_date = datetime.now() + timedelta(days=expiry_days)
            obstacle['expires_at'] = expiry_date.isoformat()
        else:
            obstacle['expires_at'] = None
        
        self.contributions['obstacles'].append(obstacle)
        self.contributions['metadata']['total_contributions'] += 1
        self._save_contributions()
        
        return obstacle
    
    def get_active_charging_stations(self) -> List[Dict]:
        """Get all active user-contributed charging stations"""
        return [
            station for station in self.contributions['charging_stations']
            if station.get('status') == 'active'
        ]
    
    def get_active_obstacles(self) -> List[Dict]:
        """Get all active, non-expired obstacles"""
        now = datetime.now()
        active = []
        
        for obstacle in self.contributions['obstacles']:
            if obstacle.get('status') != 'active':
                continue
            
            # Check if expired
            expires_at = obstacle.get('expires_at')
            if expires_at:
                expiry = datetime.fromisoformat(expires_at)
                if now > expiry:
                    # Mark as expired but keep in system
                    obstacle['status'] = 'expired'
                    continue
            
            active.append(obstacle)
        
        # Save if any obstacles were marked expired
        self._save_contributions()
        
        return active
    
    def get_stations_as_geojson_features(self) -> List[Dict]:
        """Convert active charging stations to GeoJSON features"""
        features = []
        
        for station in self.get_active_charging_stations():
            feature = {
                'type': 'Feature',
                'geometry': {
                    'type': 'Point',
                    'coordinates': [station['longitude'], station['latitude']]
                },
                'properties': {
                    'name': station['name'],
                    'power_kw': station['power_kw'],
                    'available': True,
                    'user_contributed': True,
                    'notes': station.get('notes', ''),
                    'id': station['id']
                }
            }
            features.append(feature)
        
        return features
    
    def get_obstacles_as_geojson_features(self) -> List[Dict]:
        """Convert active obstacles to GeoJSON features"""
        features = []
        
        for obstacle in self.get_active_obstacles():
            feature = {
                'type': 'Feature',
                'geometry': {
                    'type': 'Point',
                    'coordinates': [obstacle['longitude'], obstacle['latitude']]
                },
                'properties': {
                    'description': obstacle['description'],
                    'radius_km': obstacle['radius_km'],
                    'user_contributed': True,
                    'notes': obstacle.get('notes', ''),
                    'expires_at': obstacle.get('expires_at'),
                    'id': obstacle['id']
                }
            }
            features.append(feature)
        
        return features
    
    def delete_contribution(self, contribution_id: str, contribution_type: str) -> bool:
        """
        Mark a contribution as deleted
        
        Args:
            contribution_id: ID of contribution
            contribution_type: 'charging_station' or 'obstacle'
            
        Returns:
            True if found and deleted
        """
        if contribution_type == 'charging_station':
            items = self.contributions['charging_stations']
        elif contribution_type == 'obstacle':
            items = self.contributions['obstacles']
        else:
            return False
        
        for item in items:
            if item['id'] == contribution_id:
                item['status'] = 'deleted'
                self._save_contributions()
                return True
        
        return False
    
    def get_statistics(self) -> Dict:
        """Get contribution statistics"""
        active_stations = len(self.get_active_charging_stations())
        active_obstacles = len(self.get_active_obstacles())
        
        return {
            'total_contributions': self.contributions['metadata']['total_contributions'],
            'active_charging_stations': active_stations,
            'active_obstacles': active_obstacles,
            'last_updated': self.contributions['metadata']['last_updated']
        }
    
    def cleanup_expired_obstacles(self):
        """Remove expired obstacles from active list"""
        # This is called automatically by get_active_obstacles()
        # but can be called manually for cleanup
        self.get_active_obstacles()
    
    def export_to_geojson_files(self):
        """
        Export user contributions to separate GeoJSON files
        for integration with DataLoader
        """
        # Export charging stations
        stations_geojson = {
            'type': 'FeatureCollection',
            'features': self.get_stations_as_geojson_features()
        }
        
        user_stations_file = self.data_dir / "user_charging_stations.geojson"
        with open(user_stations_file, 'w') as f:
            json.dump(stations_geojson, f, indent=2)
        
        # Export obstacles
        obstacles_geojson = {
            'type': 'FeatureCollection',
            'features': self.get_obstacles_as_geojson_features()
        }
        
        user_obstacles_file = self.data_dir / "user_obstacles.geojson"
        with open(user_obstacles_file, 'w') as f:
            json.dump(obstacles_geojson, f, indent=2)