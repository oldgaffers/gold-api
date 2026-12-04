import json
from xml.dom.minidom import Attr 
import boto3

ddb = boto3.client('dynamodb')
table = ddb.Table('members_raw')
augmentations_table = ddb.Table('augmentations')

keymap = {
  'salutation': 'Salutation', 
  'firstname': 'Firstname', 
  'lastname': 'Lastname', 
  'id': 'ID', 
  'member': 'Member Number', 
  'email': 'Email', 
  'GDPR': 'GDPR', 
  'status': 'Status',
  'town': 'Town',
  'area': 'Area',
  'smallboats': 'Trailer', 
  'younger_member': 'Younger Member', 
  'interests': 'Interest Areas',
  'mobile': 'Mobile',
  'telephone': 'Telephone',
  'primary': 'Primary',
  'payment': 'Payment Method',
  'type': 'Membership Type',
  'postcode': 'Postcode',
  'address': ['Address1', 'Address2', 'Address3'], 
  'country': 'Country', 
  'yob': 'Year Of Birth', 
  'start': 'Year Joined', 
  'profile': 'profile',
  'crewingprofile': 'crewingprofile',
  'skipper': 'skipper',
  'crewing': 'crewing',
  'lat': 'lat',
  'lon': 'lon',
}

default_values = {
  'salutation': '', 
  'firstname': '', 
  'lastname': '', 
  'id': -1, 
  'member': -1, 
  'email': '', 
  'GDPR': False,
  'smallboats': False, 
  'status': 'Not Paid',
  'town': '',
  'area': '',
  'mobile': '',
  'telephone': '',
  'primary': True,
  'payment': 'unknown',
  'type': 'Single',
  'postcode': '',
  'profile': '',
  'crewingprofile': '',
  'address': [], 
  'country': '', 
  'yob': -1, 
  'start': -1, 
  'skipper': None,
  'crewing': None,
  'lat': None,
  'lon': None,
}

def get_augmented(id):
  try:
    response = table.get_item(Key={'id': id})
    return json.loads(response['Item']['data'])
  except:
    return {}

def put_augmented(member):
  id = member['id']
  existing = get_augmented(id)
  try:
    augmented = {**existing, **member}
  except:
    augmented = existing
  table.put_item(
    Item={
        'id': {'N': str(augmented['id'])},
        'data': {'S': json.dumps(augmented)}
    }
  )

def map_member_list_values(keys, member):
  return [member[k] for k in keys]

def map_member(member, augmentations):
  result = {}
  for key in keymap.keys():
    k = keymap[key]
    if type(k) == list:
      result[key] = map_member_list_values(k, member)
    else:
      result[key] = member.get(k, default_values.get(k, None))
  if result['id'] in augmentations:
    return {**result, **augmentations[result['id']]}
  return result

def get_all_augmentations():
  return augmentations_table.scan()['Items']

def get_all_members():
  members = table.scan()['Items']
  a = get_all_augmentations()
  return [map_member(m, a) for m in members]

def get_members_by_list_of_memberno(l):
  if len(l) == 0:
    return []
  if len(l) == 1:
    return table.query(IndexName='membership', KeyConditionExpression=Attr('Member Number').eq(l[0]))['Items']
  return table.scan(IndexName='membership', FilterExpression=Attr('Member Number').is_in(l))['Items']

def get_members_by_list_of_id(l):
  return table.scan(FilterExpression=Attr('id').is_in(l))['Items']
  
def get_members_by_field(value, field):
  members = get_all_members()
  return len(members), list(filter(lambda member: member[field] == value, members))

def get_members_by_memberno(no):
  return get_members_by_field(no, 'member')

def get_member_by_id(id):
  n, l = get_members_by_field(id, 'id')
  if n == 1:
    return l[0]
  return None