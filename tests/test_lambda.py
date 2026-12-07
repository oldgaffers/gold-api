import os
import sys
from mock import Mock, patch
sys.path.append(os.getcwd()+'/gold_api')
from gold_api.lambda_function import get_claims, lambda_handler

@patch('gold_api.api.get_schema')
def test_get_members_by_list_of_id(mock_get_schema):
    assert lambda_handler({}, None) == { 'statusCode': 200, 'body': '{"data": "GET does nothing"}' }

@patch('gold_api.lambda_function.schema')
def test_lambda_graphql_request(mock_schema):
    mock_schema.execute.return_value = Mock(data={'members': [{'id': 559}]})

    response = lambda_handler({
        'body': '{"query":"query { members(ids: [559]) { id }}"}',
    }, None)

    assert response['statusCode'] == 200
    assert '"id": 559' in response['body']
    mock_schema.execute.assert_called_once_with(
        'query { members(ids: [559]) { id }}',
        context_value={},
    )

@patch('gold_api.lambda_function.schema')
def test_lambda_graphql_request_with_variables(mock_schema):
    mock_schema.execute.return_value = Mock(data={'members': []})

    response = lambda_handler({
        'body': '{"query":"query($ids: [Int]!) { members(ids: $ids) { id }}","variables":{"ids":[559]}}',
    }, None)

    assert response['statusCode'] == 200
    mock_schema.execute.assert_called_once_with(
        'query($ids: [Int]!) { members(ids: $ids) { id }}',
        variables={'ids': [559]},
        context_value={},
    )

@patch('gold_api.lambda_function.urllib.request.urlopen')
def test_get_user_reads_jwt_claims(mock_urlopen):
    response = Mock()
    response.__enter__ = Mock(return_value=response)
    response.__exit__ = Mock(return_value=False)
    response.read.return_value = b'{"sub":"user-1"}'
    mock_urlopen.return_value = response
    event = {
        'headers': {'authorization': 'Bearer token'},
        'requestContext': {
            'authorizer': {
                'jwt': {
                    'claims': {
                        'aud': '[https://service/userinfo https://service/api]',
                    },
                },
            },
        },
    }

    assert get_claims(event) == {
                        'aud': '[https://service/userinfo https://service/api]',
                    }


@patch('gold_api.lambda_function.urllib.request.urlopen')
def test_get_user_reads_legacy_authorizer_claims(mock_urlopen):
    response = Mock()
    response.__enter__ = Mock(return_value=response)
    response.__exit__ = Mock(return_value=False)
    response.read.return_value = b'{"sub":"legacy-user"}'
    mock_urlopen.return_value = response

    assert get_claims({
        'headers': {'authorization': 'Bearer token'},
        'requestContext': {
            'authorizer': {
                'claims': {'aud': 'https://service/userinfo'},
            },
        },
    }) == {'aud': 'https://service/userinfo'}

