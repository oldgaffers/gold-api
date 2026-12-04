import os
import sys
from mock import Mock, patch
sys.path.append(os.getcwd()+'/gold_api')
from gold_api.bucket_data import (
    get_all_augmentations,
    get_all_members,
    get_augmented,
    get_member_by_id,
    get_members_by_field,
    get_members_by_list_of_id,
    get_members_by_list_of_memberno,
    json_from_object,
    map_member,
    put_augmented,
)

test_member = {
        'id': 559,
        'salutation': '',
        'firstname': '',
        'lastname': '',
        'member': 0,
        'GDPR': False,
        'smallboats': False,
        'younger_member': False,
        'status': '',
        'telephone': '',
        'mobile': '',
        'area': '',
        'town': '',
        'interests': [],
        'email': '',
        'primary': True,
        'skipper': { 'text': 'careful' },
        'crewing': { 'text': 'some text' },
        'postcode': '',
        'type': '',
        'payment': '',
        'address': [''],
        'country': '',
        'yob': 0,
        'start': 0,
    }

@patch('gold_api.bucket_data.get_all_members')
def test_get_members_by_list_of_id(mock_get_all_members):
    mock_get_all_members.side_effect=[],[{'id': 559}]
    total, members = get_members_by_list_of_id([])
    assert members == []
    assert total == 0
    total, members = get_members_by_list_of_id([559])
    assert members == [{'id': 559}]

@patch('gold_api.bucket_data.s3')
def test_json_from_object(mock_s3):
    mock_s3.get_object.return_value = {
        'Body': Mock(read=Mock(return_value=b'{"id": 559}'))
    }

    assert json_from_object('boatregister', 'members/559.json') == {'id': 559}

def test_map_member_defaults_and_address():
    member = {
        'ID': 559,
        'Address1': '1 High Street',
        'Address2': 'Town',
        'Address3': 'County',
    }

    result = map_member(member, {})

    assert result['id'] == 559
    assert result['address'] == ['1 High Street', 'Town', 'County']

@patch('gold_api.bucket_data.get_members_by_field')
def test_get_member_by_id(mock_get_members_by_field):
    mock_get_members_by_field.side_effect = [
        (1, [test_member]),
        (0, []),
    ]

    assert get_member_by_id(559) == test_member
    assert get_member_by_id(560) is None

@patch('gold_api.bucket_data.json_from_object')
@patch('gold_api.bucket_data.s3')
def test_get_all_augmentations_reads_json_files_only(mock_s3, mock_json):
    mock_s3.list_objects_v2.return_value = {
        'Contents': [
            {'Key': 'members/559.json'},
            {'Key': 'members/readme.txt'},
        ],
    }
    mock_json.return_value = {'id': 559, 'skipper': {'text': 'careful'}}

    assert get_all_augmentations() == {
        559: {'id': 559, 'skipper': {'text': 'careful'}},
    }
    mock_json.assert_called_once_with('boatregister', 'members/559.json')

@patch('gold_api.bucket_data.get_all_augmentations', return_value={})
@patch('gold_api.bucket_data.json_from_object', return_value=[{
    'ID': 559,
    'Address1': '',
    'Address2': '',
    'Address3': '',
}])
def test_get_all_members_maps_bucket_records(mock_json, mock_augmentations):
    result = get_all_members()

    assert result[0]['id'] == 559
    assert result[0]['address'] == ['', '', '']
    mock_json.assert_called_once_with('boatregister', 'gold/latest.json')
    mock_augmentations.assert_called_once_with()

@patch('gold_api.bucket_data.json_from_object', side_effect=ValueError('not found'))
def test_get_augmented_returns_empty_mapping_when_missing(mock_json):
    assert get_augmented(559) == {}
    mock_json.assert_called_once_with('boatregister', 'members/559.json')

@patch('gold_api.bucket_data.get_augmented', return_value={'id': 559, 'town': 'Old'})
@patch('gold_api.bucket_data.s3')
def test_put_augmented_merges_existing_data(mock_s3, mock_get_augmented):
    put_augmented({'id': 559, 'town': 'New'})

    mock_get_augmented.assert_called_once_with(559)
    mock_s3.put_object.assert_called_once_with(
        Body='{"id": 559, "town": "New"}',
        Bucket='boatregister',
        Key='members/559.json',
    )

@patch('gold_api.bucket_data.get_all_members', return_value=[
    {'id': 559, 'member': 21, 'town': 'Town'},
    {'id': 560, 'member': 22, 'town': 'Village'},
])
def test_member_filters_return_total_and_matches(mock_get_all_members):
    assert get_members_by_list_of_memberno([22]) == (
        2,
        [{'id': 560, 'member': 22, 'town': 'Village'}],
    )
    assert get_members_by_field('Town', 'town') == (
        2,
        [{'id': 559, 'member': 21, 'town': 'Town'}],
    )
    mock_get_all_members.assert_called_with()
