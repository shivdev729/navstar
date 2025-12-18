"""
Route Calculator Module - Final Production Version
A* algorithm with battery management and charging optimization
"""

import heapq
import math
from typing import List, Dict, Tuple, Optional
from collections import defaultdict


class RouteCalculator:
    """
    Calculates optimal routes using A* algorithm
    Features:
    - Battery level consideration
    - Automatic charging stop planning
    - Obstacle avoidance
    - Dynamic network support
    """
    
    def __init__(self, graph, charging_stations: List[Dict], 
                 battery_level: float = 100.0, max_range: float = 200.0):
        """
        Initialize route calculator
        
        Args:
            graph: Graph object (GraphBuilder or DynamicGraphBuilder)
            charging_stations: List of charging stations
            battery_level: Current battery percentage (0-100)
            max_range: Maximum vehicle range in km at 100% battery
        """
        self.graph_builder = graph
        self.graph = graph.graph if hasattr(graph, 'graph') else graph
        self.charging_stations = charging_stations
        self.battery_level = battery_level
        self.max_range = max_range
        
        # Check if dynamic
        self.is_dynamic = hasattr(graph, 'ensure_route_coverage')
        
        print(f"Route calculator initialized: {battery_level}% battery, {max_range}km max range")
        print(f"Available range: {(battery_level/100.0)*max_range:.1f}km")
    
    def find_route(self, start: Tuple[float, float], 
                   end: Tuple[float, float]) -> Dict:
        """
        Find optimal route from start to end
        
        Args:
            start: Start coordinate (lat, lon)
            end: End coordinate (lat, lon)
            
        Returns:
            Dictionary with route information
        """
        try:
            print(f"\n🗺️ Finding route from {start} to {end}")
            
            # Prepare network if dynamic
            if self.is_dynamic:
                print("🔧 Preparing dynamic network...")
                try:
                    if hasattr(self.graph_builder, 'ensure_route_coverage'):
                        self.graph_builder.ensure_route_coverage(start, end)
                    
                    if hasattr(self.graph_builder, 'ensure_point_coverage'):
                        start = self.graph_builder.ensure_point_coverage(start)
                        end = self.graph_builder.ensure_point_coverage(end)
                    
                    print("✅ Network ready")
                except Exception as e:
                    print(f"⚠️ Network preparation issue: {e}")
            
            # Add start/end as temporary nodes
            if hasattr(self.graph_builder, 'add_temporary_node'):
                self.graph_builder.add_temporary_node(start)
                self.graph_builder.add_temporary_node(end)
            
            # Check distance vs battery
            direct_dist = self._haversine_distance(start, end)
            available_range = (self.battery_level / 100.0) * self.max_range
            
            print(f"📏 Direct distance: {direct_dist:.2f}km")
            print(f"🔋 Available range: {available_range:.2f}km")
            
            if direct_dist > available_range * 0.95:
                print("⚡ Charging stops will be needed")
                return self._find_route_with_charging(start, end, available_range)
            else:
                print("✅ Can reach without charging")
                return self._find_direct_route(start, end)
        
        except Exception as e:
            import traceback
            return {
                'path': [],
                'total_distance': 0,
                'charging_stops': [],
                'obstacles_avoided': [],
                'error': f'Route calculation failed: {str(e)}',
                'details': traceback.format_exc()
            }
    
    def _find_direct_route(self, start: Tuple[float, float], 
                           end: Tuple[float, float]) -> Dict:
        """Find route without charging stops"""
        print("🔍 Running A* pathfinding...")
        
        path = self._astar(start, end)
        
        if path:
            total_distance = self._calculate_path_distance(path)
            obstacles_avoided = self._get_obstacles_avoided(path)
            
            print(f"✅ Route found: {total_distance:.2f}km, {len(path)} waypoints")
            
            return {
                'path': path,
                'total_distance': total_distance,
                'charging_stops': [],
                'obstacles_avoided': obstacles_avoided,
                'num_waypoints': len(path)
            }
        else:
            print("❌ No path found")
            return {
                'path': [],
                'total_distance': 0,
                'charging_stops': [],
                'obstacles_avoided': [],
                'error': 'No path found between start and end points'
            }
    
    def _find_route_with_charging(self, start: Tuple[float, float],
                                  end: Tuple[float, float],
                                  available_range: float) -> Dict:
        """Find route with charging stops"""
        print("⚡ Planning route with charging stops...")
        
        # Find reachable charging stations from start
        reachable_stations = []
        for station in self.charging_stations:
            dist = self._haversine_distance(start, station['coords'])
            if dist <= available_range * 0.85:  # 85% for safety
                reachable_stations.append({
                    'station': station,
                    'dist_from_start': dist
                })
        
        if not reachable_stations:
            return {
                'path': [],
                'total_distance': 0,
                'charging_stops': [],
                'obstacles_avoided': [],
                'error': 'No charging stations within range. Increase battery level or add stations.'
            }
        
        print(f"Found {len(reachable_stations)} reachable stations")
        
        # Try each station
        best_route = None
        best_distance = float('inf')
        
        for item in reachable_stations:
            station = item['station']
            station_coord = station['coords']
            
            # Path to station
            path_to_station = self._astar(start, station_coord, max_distance=available_range * 0.85)
            if not path_to_station:
                continue
            
            # After charging, full range available
            path_from_station = self._astar(station_coord, end, max_distance=self.max_range * 0.85)
            if not path_from_station:
                continue
            
            # Combine paths
            full_path = path_to_station + path_from_station[1:]
            total_distance = self._calculate_path_distance(full_path)
            
            if total_distance < best_distance:
                best_distance = total_distance
                best_route = {
                    'path': full_path,
                    'charging_stops': [station],
                    'total_distance': total_distance
                }
        
        if best_route:
            obstacles_avoided = self._get_obstacles_avoided(best_route['path'])
            best_route['obstacles_avoided'] = obstacles_avoided
            best_route['num_waypoints'] = len(best_route['path'])
            
            print(f"✅ Route with charging found: {best_route['total_distance']:.2f}km")
            return best_route
        else:
            return {
                'path': [],
                'total_distance': 0,
                'charging_stops': [],
                'obstacles_avoided': [],
                'error': 'Could not find route with available charging stations'
            }
    
    def _astar(self, start: Tuple[float, float], 
               end: Tuple[float, float],
               max_distance: Optional[float] = None) -> Optional[List[Tuple[float, float]]]:
        """
        A* pathfinding algorithm
        
        Args:
            start: Start node
            end: End node
            max_distance: Maximum allowed distance (for battery constraint)
            
        Returns:
            Path as list of coordinates, or None
        """
        # Priority queue: (f_score, counter, node)
        counter = 0
        open_set = [(0, counter, start)]
        counter += 1
        
        came_from = {}
        g_score = {start: 0}
        f_score = {start: self._heuristic(start, end)}
        
        closed_set = set()
        iterations = 0
        max_iterations = 10000
        
        while open_set and iterations < max_iterations:
            iterations += 1
            
            _, _, current = heapq.heappop(open_set)
            
            if current in closed_set:
                continue
            
            # Goal reached
            if self._heuristic(current, end) < 0.1:  # Within 100m
                path = self._reconstruct_path(came_from, current)
                print(f"  A* completed in {iterations} iterations")
                return path
            
            closed_set.add(current)
            
            # Get neighbors
            neighbors = self.graph.get(current, [])
            if hasattr(self.graph_builder, 'get_neighbors'):
                neighbors = self.graph_builder.get_neighbors(current)
            
            for neighbor_info in neighbors:
                neighbor = neighbor_info['node']
                edge_distance = neighbor_info['distance']
                
                if neighbor in closed_set:
                    continue
                
                tentative_g = g_score[current] + edge_distance
                
                # Check distance constraint
                if max_distance and tentative_g > max_distance:
                    continue
                
                if neighbor not in g_score or tentative_g < g_score[neighbor]:
                    came_from[neighbor] = current
                    g_score[neighbor] = tentative_g
                    f = tentative_g + self._heuristic(neighbor, end)
                    f_score[neighbor] = f
                    heapq.heappush(open_set, (f, counter, neighbor))
                    counter += 1
        
        print(f"  A* failed after {iterations} iterations")
        return None
    
    def _heuristic(self, node: Tuple[float, float], 
                   goal: Tuple[float, float]) -> float:
        """Heuristic for A* (straight-line distance)"""
        return self._haversine_distance(node, goal)
    
    def _haversine_distance(self, coord1: Tuple[float, float], 
                           coord2: Tuple[float, float]) -> float:
        """Calculate distance in km"""
        lat1, lon1 = coord1
        lat2, lon2 = coord2
        
        R = 6371.0
        
        lat1_rad = math.radians(lat1)
        lat2_rad = math.radians(lat2)
        dlon = math.radians(lon2 - lon1)
        dlat = math.radians(lat2 - lat1)
        
        a = math.sin(dlat/2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon/2)**2
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
        
        return R * c
    
    def _reconstruct_path(self, came_from: Dict, 
                         current: Tuple[float, float]) -> List[Tuple[float, float]]:
        """Reconstruct path from A* came_from dict"""
        path = [current]
        while current in came_from:
            current = came_from[current]
            path.append(current)
        path.reverse()
        return path
    
    def _calculate_path_distance(self, path: List[Tuple[float, float]]) -> float:
        """Calculate total path distance"""
        total = 0.0
        for i in range(len(path) - 1):
            total += self._haversine_distance(path[i], path[i+1])
        return total
    
    def _get_obstacles_avoided(self, path: List[Tuple[float, float]]) -> List[str]:
        """Identify obstacles avoided by route"""
        if not hasattr(self.graph_builder, 'obstacles'):
            return []
        
        avoided = []
        
        # Get path bounding box
        if not path:
            return []
        
        lats = [p[0] for p in path]
        lons = [p[1] for p in path]
        path_center = (sum(lats)/len(lats), sum(lons)/len(lons))
        
        for obstacle in self.graph_builder.obstacles:
            if obstacle['type'] == 'point':
                # Check if obstacle is near path
                dist_to_path = self._haversine_distance(path_center, obstacle['coords'])
                
                if dist_to_path < 5:  # Within 5km
                    # Verify path actually avoids it
                    path_intersects = False
                    for i in range(len(path) - 1):
                        if hasattr(self.graph_builder, '_segment_intersects_obstacle'):
                            if self.graph_builder._segment_intersects_obstacle(path[i], path[i+1]):
                                path_intersects = True
                                break
                    
                    if not path_intersects:
                        avoided.append(obstacle['description'])
        
        return avoided