import os
import sys
current = os.path.dirname(os.path.realpath(__file__))
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(current))))
sys.path.append(project_root)

from _shared_libs import (
   
    database_connect_methods,
   
)
import time



def db_connection_test(conn_type):
    validation_array = {"mssql": {"query" : "select intcodigocliente from Cliente where intcodigocliente = 18809", "conn_method" : database_connect_methods.connect_mssql},
                        "pgsql": {"query" : "select id from places limit 1","conn_method" :database_connect_methods.connect_pgsql},
                        "mysql": {"query" : "select intcodigocliente from cliente where intcodigocliente = 18809","conn_method" :database_connect_methods.connect_mysql}
                        }
    query = validation_array[conn_type]['query']
    conn = validation_array[conn_type]['conn_method']
    for _ in range(3):  # Tenta conectar 3 vezes
        df = database_connect_methods.create_df_from_sql(query, conn())
        if len(df.index) > 0:
            return True  # Retorna True se conectar com sucesso
        time.sleep(10)  # Espera 10 segundos antes de tentar novamente
    print('slack')  # Se não conseguir conectar após 3 tentativas, imprime 'slack'


def db_transaction_test(conn_type, event):
    
    validation_array = {"mssql": {"query" : "select min(Transacao_Id) from Transacao where intcodigocliente = --{{event}}", "query_2" : "select min(Transacao_Id) from Transacao where intcodigocliente = --{{event}}", "conn_method" : database_connect_methods.connect_mssql},
                        "pgsql": {"query" : """select id from transactions where "placeId" = --{{event}} limit 1""", "query_2" : """select id from recharges where "placeId" = --{{event}} limit 1""", "conn_method" : database_connect_methods.connect_pgsql},
                        "mysql": {"query" : "select intcodigocliente from transacao where intcodigocliente = --{{event}}", "query_2" : "select intcodigocliente from transacao where intcodigocliente = --{{event}}", "conn_method" : database_connect_methods.connect_mysql}
                        }
    query = validation_array[conn_type]['query'].replace('--{{event}}', event)
    query_2 = validation_array[conn_type]['query_2'].replace('--{{event}}', event)    
    conn = validation_array[conn_type]['conn_method']
    for _ in range(3):  # Tenta conectar 3 vezes
        df = database_connect_methods.create_df_from_sql(query, conn())
        if len(df.index) > 0:
            return True  # Retorna True se conectar com sucesso
        df = database_connect_methods.create_df_from_sql(query_2, conn())
        if len(df.index) > 0:
            return True
        time.sleep(10)  # Espera 10 segundos antes de tentar novamente
    print('slack')  # Se não conseguir conectar após 3 tentativas, imprime 'slack'








codeventos = '8925e36b-83de-42ed-802e-cee66a5d7a75'
codeventos = '\'' + '\',\''.join(codeventos.replace(' ', '').split(',')) + '\''

db_transaction_test('pgsql', codeventos)






import pandas as pd


df = pd.DataFrame(None)

validation_array = {"mssql": {"query" : "select intcodigocliente from Cliente where intcodigocliente = 18809", "conn_method" : database_connect_methods.connect_mssql},
                        "pgsql": {"query" : "select id from places limit 1","conn_method" :database_connect_methods.connect_pgsql},
                        "mysql": {"query" : "select intcodigocliente from cliente where intcodigocliente = 18809","conn_method" :database_connect_methods.connect_mysql}
                        }
query = validation_array['mssql']['query']
conn = validation_array['mssql']['conn_method']

try:
    dg = database_connect_methods.create_df_from_sql(query, conn())
except pd.errors.EmptyDataError:
    print('hipotese correta!')


db_connection_test('mssql')

i=1
while i < 200:
   db_connection_test('mysql') 
   i += 1 
    
