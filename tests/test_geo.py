import os
import sys

sys.path.append(os.getcwd() + '/gold_api')

from gold_api import geo

def test_haversine_and_distance():
    assert geo.haversine(0, 0, 0, 0) == 0
    assert geo.distance({'lat': 0, 'lng': 0}, 0, 0) == 0
    assert geo.distance({'lat': 0}, 0, 0) is None
    assert geo.distance({'lat': 0, 'lng': 0}, 1, 0) == 60.0

def test_add_proximity_keeps_unlocated_members_and_adds_distance():
    members = [
        {'id': 1, 'lat': 0, 'lng': 0},
        {'id': 2},
    ]

    result = geo.add_proximity(members, 1, 0)

    assert result[0] == {'id': 1, 'lat': 0, 'lng': 0, 'proximity': 60.0}
    assert result[1] is members[1]
