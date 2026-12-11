from math import radians, sin, cos, asin, sqrt
from ddb_data import add_location, geoval

def haversine(lon1, lat1, lon2, lat2):
  lon1, lat1, lon2, lat2 = map(radians, [lon1, lat1, lon2, lat2])
  dlon = lon2 - lon1
  dlat = lat2 - lat1
  a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
  return 2 * 6371 * asin(sqrt(a))

def distance(ll, lng, lat):
  x = ll.get('lng', None)
  y = ll.get('lat', None)
  if x is None or y is None:
      return None
  d = haversine(x, y, lng, lat)
  d = d / 1.852 # km to nm
  d = float(int(10*d)/10)
  return d

def add_proximity(members, lng, lat):
  m2 = []
  for member in members:
    d = distance(member, lng, lat)
    if d is None:
      m2.append(member)
    else:
      m2.append({**member, 'proximity': d})
  return m2
