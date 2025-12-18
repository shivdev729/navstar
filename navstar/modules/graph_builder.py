"""
Graph Builder Module - Final Production Version
Constructs graph with obstacle avoidance (circular radius)
"""

import math
from typing import List, Dict, Tuple, Set
from collections import defaultdict


class GraphBuilder:
    """
    Builds graph from road network with obstacle avoidance
    """
    
    def __init__(self, roads: List[Dict], charging_stations: List[Dict], obstacles: List[Dict]):
        """
        Initialize graph builder
        
        Args:
            roads: List of road segments
            charging_stations: List of charging stations
            obstacles: List of obstacles (with circular radius)
        """
        self.roads = roads
        self.charging_stations = charging_stations
        self.obstacles = obstacles
        self.graph = defaultdict(list)
        self.nodes = set()
        
        print(f"Building graph with {len(roads)} roads, {len(charging_stations)} stations, {len(obstacles)} obstacles")
        self._build_graph()
        print(f"✓ Graph built: {len(self.nodes)} nodes, {sum(len(v) for v in self.graph.values())//2} edges")
    
    def _haversine_distance(self, coord1: Tuple[float, float], 
                           coord2: Tuple[float, float]) -> float:
        """Calculate distance between coordinates in km"""
        lat1, lon1 = coord1
        lat2, lon2 = coord2
        
        R = 6371.0  # Earth radius in km
        
        lat1_rad = math.radians(lat1)
        lat2_rad = math.radians(lat2)
        dlon = math.radians(lon2 - lon1)
        dlat = math.radians(lat2 - lat1)
        
        a = math.sin(dlat/2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon/2)**2
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
        
        return R * c
    
    def _is_near_obstacle(self, coord: Tuple[float, float]) -> bool:
        """Check if coordinate is within any obstacle's radius"""
        for obstacle in self.obstacles:
            if obstacle['type'] == 'point':
                distance = self._haversine_distance(coord, obstacle['coords'])
                if distance <= obstacle['radius']:
                    return True
            
            elif obstacle['type'] == 'polygon':
                if self._point_in_polygon(coord, obstacle['coords']):
                    return True
        
        return False
    
    def _point_in_polygon(self, point: Tuple[float, float], 
                         polygon: List[Tuple[float, float]]) -> bool:
        """Point-in-polygon test using ray casting"""
        x, y = point
        n = len(polygon)
        inside = False
        
        p1x, p1y = polygon[0]
        for i in range(1, n + 1):
            p2x, p2y = polygon[i % n]
            if y > min(p1y, p2y):
                if y <= max(p1y, p2y):
                    if x <= max(p1x, p2x):
                        if p1y != p2y:
                            xinters = (y - p1y) * (p2x - p1x) / (p2y - p1y) + p1x
                        if p1x == p2x or x <= xinters:
                            inside = not inside
            p1x, p1y = p2x, p2y
        
        return inside
    
    def _segment_intersects_obstacle(self, coord1: Tuple[float, float], 
                                    coord2: Tuple[float, float]) -> bool:
        """Check if line segment intersects any obstacle"""
        # Sample points along segment
        num_samples = 20
        for i in range(num_samples + 1):
            t = i / num_samples
            lat = coord1[0] + t * (coord2[0] - coord1[0])
            lon = coord1[1] + t * (coord2[1] - coord1[1])
            
            if self._is_near_obstacle((lat, lon)):
                return True
        
        return False
    
    def _build_graph(self):
        """Build graph from road network"""
        edges_blocked = 0
        edges_added = 0
        
        for road in self.roads:
            coords = road['coordinates']
            
            # Add consecutive pairs as edges
            for i in range(len(coords) - 1):
                start = coords[i]
                end = coords[i + 1]
                
                # Check if segment intersects obstacle
                if self._segment_intersects_obstacle(start, end):
                    edges_blocked += 1
                    continue
                
                # Calculate distance
                distance = self._haversine_distance(start, end)
                
                # Add nodes
                self.nodes.add(start)
                self.nodes.add(end)
                
                # Add bidirectional edges
                self.graph[start].append({
                    'node': end,
                    'distance': distance,
                    'road_name': road['name']
                })
                
                self.graph[end].append({
                    'node': start,
                    'distance': distance,
                    'road_name': road['name']
                })
                
                edges_added += 1
        
        # Add charging stations as nodes
        for station in self.charging_stations:
            station_coord = station['coords']
            
            # Skip if in obstacle
            if self._is_near_obstacle(station_coord):
                continue
            
            self.nodes.add(station_coord)
            self._connect_to_nearest_nodes(station_coord)
        
        if edges_blocked > 0:
            print(f"✓ Blocked {edges_blocked} edges due to obstacles")
    
    def _connect_to_nearest_nodes(self, coord: Tuple[float, float], max_connections: int = 3):
        """Connect coordinate to nearest nodes"""
        distances = []
        for node in self.nodes:
            if node != coord:
                dist = self._haversine_distance(coord, node)
                distances.append((dist, node))
        
        # Sort and take closest
        distances.sort()
        nearest = distances[:max_connections]
        
        # Add edges if not blocked by obstacles
        for dist, node in nearest:
            if not self._segment_intersects_obstacle(coord, node):
                self.graph[coord].append({
                    'node': node,
                    'distance': dist,
                    'road_name': 'Connection'
                })
                
                self.graph[node].append({
                    'node': coord,
                    'distance': dist,
                    'road_name': 'Connection'
                })
    
    def get_nearest_node(self, coord: Tuple[float, float]) -> Tuple[float, float]:
        """Find nearest node to coordinate"""
        if not self.nodes:
            return coord
        
        min_dist = float('inf')
        nearest = None
        
        for node in self.nodes:
            dist = self._haversine_distance(coord, node)
            if dist < min_dist:
                min_dist = dist
                nearest = node
        
        return nearest if nearest else coord
    
    def add_temporary_node(self, coord: Tuple[float, float]):
        """Add temporary node (for start/end points)"""
        if coord not in self.nodes:
            self.nodes.add(coord)
            self._connect_to_nearest_nodes(coord, max_connections=5)
    
    def get_neighbors(self, node: Tuple[float, float]) -> List[Dict]:
        """Get all neighbors of a node"""
        return self.graph.get(node, [])
    
    def get_graph_stats(self) -> Dict:
        """Get graph statistics"""
        total_edges = sum(len(neighbors) for neighbors in self.graph.values()) // 2
        
        return {
            'nodes': len(self.nodes),
            'edges': total_edges,
            'charging_stations': len(self.charging_stations),
            'obstacles': len(self.obstacles)
        }