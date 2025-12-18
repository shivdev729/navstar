from folium import Map
# from mplleaflet import display
from geopandas import GeoDataFrame, points_from_xy

m = Map(location=[45.5236, -122.6750])
gd = GeoDataFrame(geometry=points_from_xy([-122.6750, -122.6760], [45.5236, 45.5246])).explore(m=m)

m.save('testing.html')