import json
import urllib.request
from api import get_schema
import os
import geo
import ddb_data

schema = get_schema()

if os.environ.get('CI', 'false') != 'true':
  geo.init()
  ddb_data.init()

def get_claims(event):
  auth = event['headers']['authorization']
  authorizer = event['requestContext']['authorizer']
  if 'jwt' in authorizer:
    return authorizer['jwt']['claims']
  return authorizer['claims']

def get_user(event):
  claims = get_claims(event)
  auth = event['headers']['authorization']
  aud = claims['aud'].replace('[','').replace(']','').split(' ')
  ui = next((url for url in aud if 'userinfo' in url), None)
  req = urllib.request.Request(ui, headers={'authorization': auth})
  with urllib.request.urlopen(req) as response:
    user = json.loads(response.read())
  return user

def lambda_handler(event, context):
  # print(json.dumps(event))
  claims = {}
  if 'headers' in event:
    user = get_user(event)
    claims = get_claims(event)
  if 'body' in event and event['body'] is not None:
    body = json.loads(event['body'])
    if 'variables' in body:
      result = schema.execute(body['query'], variables=body['variables'], context_value=claims)
    else:
      result = schema.execute(body['query'], context_value=claims)
    return {
        'statusCode': 200,
        'headers': {
          'access-control-allow-origin': 'https://oga.org.uk,https://www.oga.org.uk,http:localhost:3000'
        },
        'body': json.dumps({ 'data': result.data })
    }
  return {
      'statusCode': 200,
      'body': json.dumps({ 'data': 'GET does nothing' })
  }

