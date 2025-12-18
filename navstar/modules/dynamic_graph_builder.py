"""
Dynamic Graph Builder - Final Production Version
Expands network on-demand using OSRM/OSM
"""

from modules.graph_builder import GraphBuilder
from typing import List, Dict, Tuple


class DynamicGraphBuilder(GraphBuilder):
    """
    Graph builder with dynamic network expansion
    Uses OSRM (primary) and OSM (fallback) to download roads as needed
    """
    
    def __init__(self, roads: List[Dict], charging_stations: List[Dict], 
                 obstacles: List[Dict], enable_dynamic_expansion: bool = True):
        """
        Initialize dynamic graph builder
        
        Args:
            roads: Initial road data
            charging_stations: Charging stations
            obstacles: Obstacles
            enable_dynamic_expansion: Enable dynamic downloading
        """
        # Initialize parent
        super().__init__(roads, charging_stations, obstacles)
        
        self.enable_dynamic_expansion = enable_dynamic_expansion
        self.hybrid_router = None
        self.covered_routes = []
        
        # Initialize router
        if enable_dynamic_expansion:
            try:
                from modules.osrm_router import HybridRouter
                self.hybrid_router = HybridRouter()
                print("✅ Dynamic expansion enabled")
            except ImportError as e:
                print(f"⚠️ Could not import OSRM: {e}")
                self.enable_dynamic_expansion = False
        
        # Track base coverage
        if roads:
            try:
                lats = [r['coordinates'][0][0] for r in roads]
                lons = [r['coordinates'][0][1] for r in roads]
                self.base_center = (sum(lats)/len(lats), sum(lons)/len(lons))
                self.base_coverage_radius = 10  # km
            except:
                self.base_center = None
                self.base_coverage_radius = 0
    
    def ensure_route_coverage(self, start: Tuple[float, float], 
                             end: Tuple[float, float]):
        """
        Ensure network has roads for route
        Downloads if needed
        
        Args:
            start: (lat, lon) start
            end: (lat, lon) end
        """
        if not self.enable_dynamic_expansion or not self.hybrid_router:
            return
        
        # Check if already covered
        route_key = (
            round(start[0], 4), round(start[1], 4),
            round(end[0], 4), round(end[1], 4)
        )
        
        if route_key in self.covered_routes:
            print("ℹ️  Route already covered")
            return
        
        # Check if both in base network
        if self._both_in_base(start, end):
            print("ℹ️  Both points in base network")
            self.covered_routes.append(route_key)
            return
        
        print(f"📥 Downloading route...")
        
        try:
            # Get roads from hybrid router
            new_roads = self.hybrid_router.get_roads_for_route(start, end)
            
            if not new_roads:
                print(f"⚠️  No roads found")
                self.covered_routes.append(route_key)
                return
            
            print(f"📦 Adding {len(new_roads)} segments to graph")
            
            # Add to graph
            self._add_roads_to_graph(new_roads)
            
            # Mark as covered
            self.covered_routes.append(route_key)
            
            print(f"✅ Network expanded: {len(self.nodes)} nodes")
            
        except Exception as e:
            print(f"❌ Expansion error: {e}")
            self.covered_routes.append(route_key)
    
    def ensure_point_coverage(self, point: Tuple[float, float]) -> Tuple[float, float]:
        """
        Ensure point is in network (snap to road if needed)
        
        Args:
            point: (lat, lon)
            
        Returns:
            Original or snapped coordinate
        """
        if not self.enable_dynamic_expansion or not self.hybrid_router:
            return point
        
        # Check if already in network
        if self._is_in_network(point):
            return point
        
        print(f"📍 Snapping to road...")
        
        try:
            snapped = self.hybrid_router.snap_to_road(point)
            if snapped != point:
                print(f"  → Snapped: {snapped[0]:.4f}, {snapped[1]:.4f}")
                return snapped
        except Exception as e:
            print(f"⚠️  Snap failed: {e}")
        
        return point
    
    def _both_in_base(self, start: Tuple[float, float], 
                     end: Tuple[float, float]) -> bool:
        """Check if both points in base coverage"""
        if not self.base_center:
            return False
        
        start_dist = self._haversine_distance(start, self.base_center)
        end_dist = self._haversine_distance(end, self.base_center)
        
        return (start_dist <= self.base_coverage_radius and 
                end_dist <= self.base_coverage_radius)
    
    def _is_in_network(self, point: Tuple[float, float], 
                      threshold_km: float = 0.5) -> bool:
        """Check if point near any node"""
        for node in self.nodes:
            if self._haversine_distance(point, node) < threshold_km:
                return True
        return False
    
    def _add_roads_to_graph(self, new_roads: List[Dict]):
        """Add new roads to graph"""
        added = 0
        
        for road in new_roads:
            coords = road['coordinates']
            
            for i in range(len(coords) - 1):
                start = coords[i]
                end = coords[i + 1]
                
                # Skip if hits obstacle
                if self._segment_intersects_obstacle(start, end):
                    continue
                
                distance = self._haversine_distance(start, end)
                
                # Add nodes
                self.nodes.add(start)
                self.nodes.add(end)
                
                # Add edges (avoid duplicates)
                if not any(n['node'] == end for n in self.graph[start]):
                    self.graph[start].append({
                        'node': end,
                        'distance': distance,
                        'road_name': road.get('name', 'Unknown')
                    })
                    added += 1
                
                if not any(n['node'] == start for n in self.graph[end]):
                    self.graph[end].append({
                        'node': start,
                        'distance': distance,
                        'road_name': road.get('name', 'Unknown')
                    })
                    added += 1
        
        if added > 0:
            print(f"  → Added {added} edges")
    
    def get_expansion_stats(self) -> Dict:
        """Get expansion statistics"""
        return {
            'enabled': self.enable_dynamic_expansion,
            'routes_downloaded': len(self.covered_routes),
            'total_nodes': len(self.nodes),
            'total_edges': sum(len(v) for v in self.graph.values()) // 2
        }