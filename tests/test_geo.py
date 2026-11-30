import os
import sys
from unittest.mock import Mock, patch

sys.path.append(os.getcwd() + '/gold_api')

from gold_api import geo


def test_init_loads_api_key_once():
    geo.key = None
    with patch('gold_api.geo.boto3.client') as mock_client:
        mock_client.return_value.get_parameter.return_value = {
            'Parameter': {'Value': 'test-key'},
        }

        geo.init()
        geo.init()

    mock_client.assert_called_once_with('ssm')
    assert geo.key == 'test-key'


@patch('gold_api.geo.OSGB36toWGS84', return_value=(51.5, -1.2))
@patch('gold_api.geo.requests.get')
def test_osfind_converts_successful_response(mock_get, mock_convert):
    geo.key = 'test-key'
    mock_get.return_value = Mock(
        ok=True,
        json=lambda: {
            'results': [{
                'GAZETTEER_ENTRY': {
                    'GEOMETRY_X': 123,
                    'GEOMETRY_Y': 456,
                },
            }],
        },
    )

    assert geo.osfind('AB12CD') == {
        'name': 'AB12CD',
        'lat': 51.5,
        'lng': -1.2,
    }
    mock_get.assert_called_once_with(
        'https://api.os.uk/search/names/v1/find',
        headers={'key': 'test-key'},
        params={'query': 'AB12CD', 'maxresults': 1},
    )
    mock_convert.assert_called_once_with(123, 456)


@patch('gold_api.geo.requests.get')
def test_osfind_returns_none_for_failed_request(mock_get):
    mock_get.return_value.ok = False
    assert geo.osfind('AB12CD') is None

    mock_get.side_effect = RuntimeError('request failed')
    assert geo.osfind('AB12CD') is None


def test_haversine_and_distance():
    assert geo.haversine(0, 0, 0, 0) == 0
    assert geo.distance({'lat': 0, 'lng': 0}, 0, 0) == 0
    assert geo.distance({'lat': 0}, 0, 0) is None
    assert geo.distance({'lat': 0, 'lng': 0}, 1, 0) == 60.0


@patch('gold_api.geo.add_location')
@patch('gold_api.geo.geoval', side_effect=lambda value: value)
@patch('gold_api.geo.osfind', return_value={'lat': 51.5, 'lng': -1.2})
def test_addlatlng_geocodes_only_eligible_members(mock_osfind, mock_geoval, mock_add_location):
    members = [
        {
            'id': 1,
            'country': 'United Kingdom',
            'postcode': 'AB1 2CD',
            'lat': None,
        },
        {
            'id': 2,
            'country': 'France',
            'postcode': '12345',
            'lat': None,
        },
        {
            'id': 3,
            'country': 'Eire',
            'postcode': 'XY',
            'lat': None,
        },
    ]

    geo.addlatlng(members)

    assert members[0]['lat'] == 51.5
    assert members[0]['lng'] == -1.2
    assert members[1]['lat'] is None
    mock_osfind.assert_called_once_with('AB12CD')
    mock_add_location.assert_called_once_with(
        members[0],
        {'lat': 51.5, 'lng': -1.2},
    )


@patch('gold_api.geo.addlatlng')
def test_add_proximity_keeps_unlocated_members_and_adds_distance(mock_addlatlng):
    members = [
        {'id': 1, 'lat': 0, 'lng': 0},
        {'id': 2},
    ]

    result = geo.add_proximity(members, 1, 0)

    mock_addlatlng.assert_called_once_with(members)
    assert result[0] == {'id': 1, 'lat': 0, 'lng': 0, 'proximity': 60.0}
    assert result[1] is members[1]
