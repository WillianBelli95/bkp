import os
import sys
current = os.path.dirname(os.path.realpath(__file__))
project_root = os.path.dirname(os.path.dirname(current))
sys.path.append(project_root)

import base64
import requests
import json
import time
from _shared_libs import (
    database_connect_methods,
)




moEngageAppId = os.getenv('MOENGAGE_APP_ID')  # prd
moEngageApiKey = os.getenv('MOENGAGE_API_KEY')  # prd

# moEngageAppId = os.getenv('MOENGAGEAPPID_HMG')  # hmg
# moEngageApiKey = os.getenv('MOENGAGEAPIKEY_HMG')  # hmg

HEADER = {"Authorization": "Basic " + base64.b64encode((moEngageAppId + ':' + moEngageApiKey).encode('ascii')).decode('ascii')}
# URL = 'https://api-01.moengage.com/v1/customer/moEngageAppId'
URL = 'https://api-01.moengage.com/v1/transition/' + moEngageAppId


df_users = database_connect_methods.create_df_from_sql(
    '''
select
		documento as id,
		primeiro_nome as first_name,
		ultimo_nome as last_name,
		CASE WHEN DATE_TRUNC('year', aniversario) < '1900-01-01' THEN NULL
         ELSE aniversario end as birthdate,
		idade::int as "age",
		genero as gender,
		email,
		celular as mobile,
		pais as country,
		in_zig,
		in_net,
		in_bal,
		in_sup
from
		metabase.usuarios
where
		1=1
and 
		not estrangeiro
and 
		email is not null
  ''',
    database_connect_methods.connect_datalake()
)
df_users_copy = df_users_copy.iloc[527500:]
df_users_copy[874200:]
df_users_copy.shape

elements = []
user = 0
while user < len(df_users_copy.index):
    PAYLOAD = {
        "type": "customer",
        "customer_id": df_users_copy.iloc[user]['id'],
        "attributes": json.loads(df_users_copy.iloc[user][[
            'first_name',
            'last_name',
            'email',
            'birthdate',
            'age',
            'gender',
            'mobile',
            'country',
            'in_zig',
            'in_net',
            'in_bal',
            'in_sup'            
        ]].to_json())
    }
    user += 1
    elements.append(PAYLOAD)

    if user == len(df_users_copy.index) or user % 100 == 0:
        JSON_PAYLOAD = {
            "type": "transition",
            "elements": elements
        }

        req = requests.post(URL, headers=HEADER, json=JSON_PAYLOAD)
        ret = json.loads(req.content)
        print('>> ', user, ' size: ', len(json.dumps(JSON_PAYLOAD).encode('utf-8')), '\nstatus: ', ret['status'])
        # break
        elements = []
        req_count += 1

        if ret['status'] == 'fail':
            break

    if req_count % 4500 == 0:
        time.sleep(60)


df_users_copy.iloc[288200:]

df_users.to_parquet('C:\\Users\\William Belli\\Downloads\\relacao_usuarios.parquet')
