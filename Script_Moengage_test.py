import os
import sys
current = os.path.dirname(os.path.realpath(__file__))
project_root = os.path.dirname(os.path.dirname(current))
sys.path.append(project_root)

import pandas
import json
import time
import base64
import requests


file_path = "C:\\Users\\William Belli\\Downloads\\relacao_usuarios.parquet"
moEngageAppId = os.getenv('MOENGAGE_APP_ID')  # prd
moEngageApiKey = os.getenv('MOENGAGE_API_KEY')  # prd

# moEngageAppId = os.getenv('MOENGAGEAPPID_HMG')  # hmg
# moEngageApiKey = os.getenv('MOENGAGEAPIKEY_HMG')  # hmg

HEADER = {"Authorization": "Basic " + base64.b64encode((moEngageAppId + ':' + moEngageApiKey).encode('ascii')).decode('ascii')}
# URL = 'https://api-01.moengage.com/v1/customer/moEngageAppId'
URL = 'https://api-01.moengage.com/v1/transition/' + moEngageAppId

df = pandas.read_parquet(file_path)
df_test = df[1008788:]
df_test['birthdate'] = pandas.to_datetime(df_test['birthdate'], errors='coerce')

# Tratar datas fora do intervalo
df_test['birthdate'] = df_test['birthdate'].apply(lambda x: x if pandas.isnull(x) else pandas.NaT if x.year > 2262 else x)

# Adicionar 3 horas à data de nascimento
df_test['birthdate'] = df_test['birthdate'] + pandas.Timedelta(hours=3)

# Formatar a data de nascimento no formato desejado
df_test['birthdate'] = df_test['birthdate'].dt.strftime('%Y-%m-%dT%H:%M:%SZ')

# Substituir valores NaN com None
df_test['birthdate'] = df_test['birthdate'].where(df_test['birthdate'].notnull(), None)

elements = []
user = 0
req_count = 0
fail_count = 0
fail_req = False
time_sleep = 60
while user < len(df_test.index):
    if fail_count == 10:
        print('o limite de falhas foi atingido, processo encerrado!')
        print('requisições efetuadas com sucesso: ', req_count)
        break
  
    if fail_req:
        JSON_PAYLOAD = {
            "type": "transition",
            "elements": elements
        }

        req = requests.post(URL, headers=HEADER, json=JSON_PAYLOAD)
        ret = json.loads(req.content)
        print('>> status: ', ret['status'])
        print('>> usuarios carregados ate o momento: ', user)
        print('>> ret: ', ret)
        

        
        if ret['status'] == 'fail':
            print(ret)
            time.sleep(time_sleep)
            fail_count += 1
            fail_req = True
        else:
            elements = []
            req_count += 1
            print('>> requisicoes efetuadas: ',req_count)

    PAYLOAD = {
        "type": "customer",
        "customer_id": df_test.iloc[user]['id'],
        "attributes": json.loads(df_test.iloc[user][[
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
    string = json.dumps(elements).encode('utf-8')
    json_size = len(string) /1024
    if json_size >= 90 or user % 5000 == 0 or user == len(df_test.index):
        JSON_PAYLOAD = {
            "type": "transition",
            "elements": elements
        }

        req = requests.post(URL, headers=HEADER, json=JSON_PAYLOAD)
        ret = json.loads(req.content)
        print('>> status: ', ret['status'])
        print('>> usuarios carregados ate o momento: ', user)
        print('>> ret: ', ret)
        

        
        if ret['status'] == 'fail':
            print(ret)
            time.sleep(60)
            fail_count += 1
            fail_req = True
        else:
            elements = []
            req_count += 1
            print('>> requisicoes efetuadas: ',req_count)

    if user % 5000 == 0:
        print('>> aguardando 60 segundos')
        time.sleep(60)
        

    # else:
    #     print(f'continuando...\n\nindice atual: {user}')

""" 

import pandas as pd
import json
import time
from datetime import datetime

# Caminho para o arquivo .parquet
file_path = "C:\\Users\William Belli\\Downloads\\relacao_usuarios.parquet"

# Ler o arquivo .parquet em um DataFrame
df = pd.read_parquet(file_path)

# Selecionar os primeiros 100.000 registros do DataFrame (ou menos, se houver menos registros)
df_test = df

# Lista para armazenar os elementos dos lotes
batches = []

# Inicializar variáveis para acompanhar o tamanho atual do lote
current_batch = []
current_batch_size = 0

# Iniciar contagem de tempo
inicio = time.time()

# Iterar sobre os registros do DataFrame
for index, row in df_test.iterrows():
    # Verificar se a data de nascimento é nula
    if pd.notnull(row['birthdate']):
        # Converter a data de nascimento para uma string formatada
        row['birthdate']= pd.to_datetime(row['birthdate'])
        row['birthdate']+=pd.Timedelta(hours=3)
        birthdate_str = row['birthdate'].strftime('%Y-%m-%dT%H:%M:%SZ')
    else:
        birthdate_str = None
    
    # Converter a linha do DataFrame para um dicionário Python
    payload = {
        "type": "customer",
        "customer_id": row['id'],
        "attributes": {
            'first_name': row['first_name'],
            'last_name': row['last_name'],
            'email': row['email'],
            'birthdate': birthdate_str,  # Convertendo para string formatada
            'age': row['age'],
            'gender': row['gender'],
            'mobile': row['mobile'],
            'country': row['country'],
            'in_zig': row['in_zig'],
            'in_net': row['in_net'],
            'in_bal': row['in_bal'],
            'in_sup': row['in_sup']
        }
    }
    
    # Converter o dicionário para uma string JSON
    payload_json = json.dumps(payload)
    
    # Calcular o tamanho do payload em kilobytes
    payload_size_kb = len(payload_json) / 1024
    
    # Verificar se adicionar o payload ao lote atual excede o tamanho máximo do lote
    if current_batch_size + payload_size_kb <= 100:
        current_batch.append(payload)
        current_batch_size += payload_size_kb
    else:
        # Adicionar o lote atual à lista de lotes
        batches.append(current_batch)
        
        # Iniciar um novo lote com o payload atual
        current_batch = [payload]
        current_batch_size = payload_size_kb

# Adicionar o último lote à lista de lotes
if current_batch:
    batches.append(current_batch)

# Parar contagem de tempo
fim = time.time()
tempo_exec = (fim - inicio)/60  # Convertendo para minutos

# Exibir informações
print(f"Número de lotes: {len(batches)}")
print(f"Tempo de montagem de arquivo: {tempo_exec} minutos")



import pandas as pd

# Criar um DataFrame de exemplo com uma coluna de data
df = pd.DataFrame({'data': ['2024-03-07', '2024-03-08', '2024-03-09']})

# Converter a coluna de data para o tipo datetime
df['data'] = pd.to_datetime(df['data'])

# Adicionar uma hora específica
df['data'] += pd.Timedelta(hours=3)

# Formatar a coluna de data no formato desejado
df['data'] = df['data'].dt.strftime('%Y-%m-%dT%H:%M:%SZ')

# Mostrar o DataFrame resultante
print(df) """