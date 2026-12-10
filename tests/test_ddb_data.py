import os
import sys
from decimal import Decimal
from unittest.mock import Mock, patch

sys.path.append(os.getcwd() + '/gold_api')

from gold_api import ddb_data


def test_decimal_encoder_and_value_conversion():
    assert ddb_data.DecimalEncoder().encode({'value': Decimal('1.25')}) == '{"value": 1.25}'
    assert ddb_data.mapValue('lat', Decimal(0)) is None
    assert ddb_data.mapValue('lng', Decimal('1.25')) == 1.25
    assert ddb_data.mapValue('count', Decimal('3')) == 3
    assert ddb_data.mapValue('name', 'member') == 'member'


def test_map_keys_and_data():
    row = {
        'ID': 559,
        'membership': Decimal('21'),
        'year_of_birth': Decimal('1970'),
        'year_joined': Decimal('2000'),
        'younger_member': True,
        'address1': '1 High Street',
        'address2': 'Town',
        'address3': 'County',
    }

    assert ddb_data.mapData([row]) == [{
        'id': 559,
        'member': 21,
        'yob': 1970,
        'start': 2000,
        'younger_member': True,
        'address1': '1 High Street',
        'address2': 'Town',
        'address3': 'County',
        'address': ['1 High Street', 'Town', 'County'],
    }]
    assert ddb_data.mapKey('other') == 'other'


@patch('gold_api.ddb_data.boto3.resource')
def test_init(mock_resource):
    table = Mock()
    mock_resource.return_value.Table.return_value = table

    ddb_data.init()

    mock_resource.assert_called_once_with('dynamodb')
    mock_resource.return_value.Table.assert_called_once_with('member_members')
    assert ddb_data.table is table


@patch('gold_api.ddb_data.table')
def test_partial_update_maps_fields(mock_table):
    ddb_data.partial_update({
        'ID': 559,
        'membership': 21,
        'year_joined': 2000,
        'town': 'Town',
    })

    mock_table.update_item.assert_called_once_with(
        Key={'ID': 559, 'membership': 21},
        UpdateExpression='SET #f0=:var0,#f1=:var1',
        ExpressionAttributeNames={'#f0': 'year_joined', '#f1': 'town'},
        ExpressionAttributeValues={':var0': 2000, ':var1': 'Town'},
        ReturnValues='UPDATED_NEW',
    )


@patch('gold_api.ddb_data.table')
def test_put_augmented_uses_membership_and_maps_fields(mock_table):
    ddb_data.put_augmented({
        'id': 559,
        'membership': 21,
        'younger_member': True,
    })

    mock_table.update_item.assert_called_once_with(
        Key={'ID': 559, 'membership': 21},
        UpdateExpression='SET #f0=:var0',
        ExpressionAttributeNames={'#f0': 'younger_member'},
        ExpressionAttributeValues={':var0': True},
        ReturnValues='UPDATED_NEW',
    )


@patch('gold_api.ddb_data.table')
def test_put_augmented_scans_when_membership_is_missing(mock_table):
    mock_table.scan.return_value = {
        'Count': 1,
        'Items': [{'membership': 21}],
    }
    mock_table.update_item.return_value = {'Attributes': {'town': 'Town'}}

    result = ddb_data.put_augmented({'ID': 559, 'town': 'Town'})

    assert result == {'Attributes': {'town': 'Town'}}
    mock_table.scan.assert_called_once()
    assert mock_table.update_item.call_args.kwargs['Key'] == {
        'ID': 559,
        'membership': 21,
    }


@patch('gold_api.ddb_data.table')
def test_put_augmented_returns_when_membership_is_ambiguous(mock_table):
    mock_table.scan.return_value = {'Count': 2, 'Items': []}

    assert ddb_data.put_augmented({'id': 559, 'town': 'Town'}) is None
    mock_table.update_item.assert_not_called()


@patch('gold_api.ddb_data.table')
def test_query_or_scan_query_and_paginated_scans(mock_table):
    mock_table.query.return_value = {
        'Items': [{'ID': 559}],
        'ScannedCount': 4,
    }
    items, total = ddb_data.queryOrScan('membership', [21])
    assert (items, total) == ([{'ID': 559}], 4)
    mock_table.query.assert_called_once()

    mock_table.scan.side_effect = [
        {
            'Items': [{'ID': 559}],
            'ScannedCount': 2,
            'LastEvaluatedKey': {'ID': 559},
        },
        {'Items': [{'ID': 560}], 'ScannedCount': 3},
    ]
    items, total = ddb_data.queryOrScan('membership', [21, 22])

    assert (items, total) == ([{'ID': 559}, {'ID': 560}], 5)
    assert mock_table.scan.call_count == 2
    assert mock_table.scan.call_args.kwargs['ExclusiveStartKey'] == {'ID': 559}


@patch('gold_api.ddb_data.table')
def test_member_accessors_and_location_update(mock_table):
    mock_table.scan.return_value = {
        'Items': [
            {
                'ID': 559,
                'membership': 21,
                'address1': '',
                'address2': '',
                'address3': '',
            },
            {
                'ID': 560,
                'membership': 22,
                'address1': '',
                'address2': '',
                'address3': '',
            },
        ],
        'ScannedCount': 2,
    }
    mock_table.query.return_value = {
        'Items': [{
            'ID': 559,
            'membership': 21,
            'address1': '',
            'address2': '',
            'address3': '',
        }],
        'ScannedCount': 2,
    }

    assert ddb_data.get_total() == mock_table.item_count
    assert ddb_data.get_all_members() == (2, [
        {
            'id': 559, 'member': 21, 'address1': '', 'address2': '',
            'address3': '', 'address': ['', '', ''],
        },
        {
            'id': 560, 'member': 22, 'address1': '', 'address2': '',
            'address3': '', 'address': ['', '', ''],
        },
    ])
    assert ddb_data.get_members_by_list_of_memberno([21])[0] == 2
    assert ddb_data.get_members_by_list_of_id([560]) == (1, [
        {
            'id': 560, 'member': 22, 'address1': '', 'address2': '',
            'address3': '', 'address': ['', '', ''],
        },
    ])
    assert ddb_data.get_member_by_id(560)[0] == 1
    assert ddb_data.get_member_by_id(999) is None

    ddb_data.add_location(
        {'id': 559, 'member': 21},
        {'lat': 51.123456, 'lng': -1.123456},
    )

    assert mock_table.update_item.call_args.kwargs['Key'] == {
        'id': 559,
        'membership': 21,
    }
