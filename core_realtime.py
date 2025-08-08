import os
import sys
current = os.path.dirname(os.path.realpath(__file__))
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(current))))
sys.path.append(project_root)

from . import run_realtime
from . import data_model
from _shared_libs import (
    powerbi_methods,
    base_methods,
)
from dagster import op, Config
from typing import Optional
import requests
import json


url = 'https://zigpay.sharepoint.com/sites/dados'


# dataset_name = 'Realtime_champions_burger_campanha_2024'
# run_estoque_sharepoint = False
# default_mode = 'Push'
# run_post_event_pdf = False
# context = False
# translate_from = 'pt'
# translate_to = 'es'
class CreateDatasetConfig(Config):
    dataset_name: Optional[str] = None
    run_estoque_sharepoint: Optional[bool] = False
    run_post_event_pdf: Optional[bool] = False
    default_mode: Optional[str] = 'Push'
    translate_from: Optional[str] = 'pt'
    translate_to: Optional[list] = ['pt']

@op()
def create_push_dataset_run(context, config: CreateDatasetConfig):
    dataset_name = config.dataset_name
    run_estoque_sharepoint = config.run_estoque_sharepoint
    run_post_event_pdf = config.run_post_event_pdf
    default_mode = config.default_mode
    translate_from = config.translate_from
    translate_to = config.translate_to
    
    returned_datasetid_array = []
    # translate_to = [i.strip() for i in translate_to.split(',')]

    tables = data_model.tables
    relationships = data_model.relationships

    if not run_post_event_pdf:
        i = 0
        while i < len(tables):
            if tables[i]['name'] in ['cesta_produtos', 'dim_produtos_aux', 'dim_cardapio_aux', 'dim_categoria_aux', 'VarPreco', 'VarPublico', 'VarQuantidade']:
                print('found ' + tables[i]['name'])
                tables.pop(i)
                i-=1
            i+=1

        i = 0    
        while i < len(relationships):
            if relationships[i]['name'] in ['9ba345ce-b147-436e-8fc2-9d3c4d82af8d', '9ca345ce-b147-436e-8fc2-9d3c4d82af8d', '0ba345ce-b147-436e-8fc2-9d3c4d82af8d',
                                            'bba345ce-b147-436e-8fc2-9d3c4d82af8d']:
                print('found ' + relationships[i]['name'])
                relationships.pop(i)
                i-=1
            i+=1

    if not run_estoque_sharepoint:
        i = 0
        while i < len(tables):
            if tables[i]['name'] in ['dim_produto_estoque', 'Lancamentos_Estoque', 'dim_ponto_venda_estoque']:
                print('found ' + tables[i]['name'])
                tables.pop(i)
                i-=1
            i+=1
        
        i = 0
        while i < len(relationships):
            if relationships[i]['name'] in ['70a345ce-b147-436e-8fc2-9d3c4d82af8d', '60a345ce-b147-436e-8fc2-9d3c4d82af8d', '71a345ce-b147-436e-8fc2-9d3c4d82af8d', '72a345ce-b147-436e-8fc2-9d3c4d82af8d']:
                print('found ' + relationships[i]['name'])
                relationships.pop(i)
                i-=1
            i+=1

    if dataset_name or dataset_name == '':
        HEADER = powerbi_methods.get_header_token()
        POWERBI_GROUP_ID = os.getenv('POWERBI_REALTIME_GROUP_ID')
        API_URL = f'https://api.powerbi.com/v1.0/myorg/groups/{POWERBI_GROUP_ID}/'
        url = API_URL + 'datasets?defaultRetentionPolicy=None'

        for lang in translate_to:
            # lang = translate_to[0]
            data = {
                'name': dataset_name + f' {lang}',
                'defaultMode': default_mode,
                'tables': tables,
                'relationships': relationships,
            }

            if default_mode == 'PushStreaming':
                data.pop('relationships')

            r = requests.request(method="POST", url=url, headers=HEADER, data=json.dumps(data))
            returned_datasetid = json.loads(r.text)['id']
            
            returned_datasetid_array.append({
                "datasetid": returned_datasetid,
                "translate_from": translate_from,
                "translate_to": lang,
            })
            
            base_methods.global_log_info(f'{dataset_name} {lang} created! with datasetid= {returned_datasetid}', context=context)
    
    return returned_datasetid_array


class RealtimeConfig(Config):
    codeventos: str
    run_end_datetime: str
    will_run_transacao: Optional[bool] = True
    will_run_avaliacao: Optional[bool] = False
    will_run_acesso: Optional[bool] = False
    will_run_estoque_nadapay: Optional[bool] = False
    will_run_status_terminal: Optional[bool] = True
    will_run_dimensions: Optional[bool] = True
    will_run_pre_carga: Optional[bool] = False
    will_run_pessoa: Optional[bool] = False
    will_run_campanha: Optional[bool] = False
    will_update_dimensions: Optional[bool] = True
    will_calc_used_bonus: Optional[bool] = False
    input_datasetid_array: Optional[list] = [{"datasetid":"", "translate_from":"pt", "translate_to":"pt"}]
    codeventos_principais: Optional[str] = None
    run_estoque_sharepoint: Optional[bool] = False
    run_post_event_pdf: Optional[bool] = False
    actual_session_only: Optional[bool] = False
    event_timezone_adjust: Optional[int] = -3
    full_refresh_hour: Optional[int] = None
    other_product_codeventos: Optional[str] = None
    default_db: Optional[bool] = True
    sharepoint_slug: Optional[str] = ''
    is_organization: Optional[bool] = False


@op(
    required_resource_keys={'slack'},
)
def core_realtime_run(context, config: RealtimeConfig, created_datasetid_array: list):
    run_post_event_pdf = config.run_post_event_pdf
    
    base_methods.global_log_info(str(config.input_datasetid_array) + '\n\n' + str(created_datasetid_array), context=context)

    i = run_realtime.realtime_run(
        context = context,
        codeventos = config.codeventos,
        run_end_datetime = config.run_end_datetime,
        created_datasetid_array = created_datasetid_array,
        will_run_transacao = config.will_run_transacao,
        will_run_avaliacao = config.will_run_avaliacao,
        will_run_acesso = config.will_run_acesso,
        will_run_estoque_nadapay = config.will_run_estoque_nadapay,
        will_run_status_terminal = config.will_run_status_terminal,
        will_run_dimensions = config.will_run_dimensions,
        will_run_pre_carga = config.will_run_pre_carga,
        will_run_pessoa = config.will_run_pessoa,
        will_run_campanha = config.will_run_campanha,
        will_update_dimensions = config.will_update_dimensions,
        will_calc_used_bonus = config.will_calc_used_bonus,
        input_datasetid_array = config.input_datasetid_array,
        codeventos_principais = config.codeventos_principais,
        run_estoque = config.run_estoque_sharepoint,
        run_post_event_pdf = run_post_event_pdf,
        actual_session_only = config.actual_session_only,
        event_timezone_adjust = config.event_timezone_adjust,
        full_refresh_hour = config.full_refresh_hour,
        other_product_codeventos = config.other_product_codeventos,
        default_db = config.default_db,
        sharepoint_slug = config.sharepoint_slug,
        is_organization = config.is_organization
    )

    if run_post_event_pdf and i <= 2:
        pass
        



# datasetid = 'db5ddc40-917d-4715-9731-61c7c849367b'
# reportId = '8f2f0ee7-9517-4be2-8429-d5d8f6f1c2ae'

def rebind_powerbi_report(reportId, datasetid):
    HEADER = powerbi_methods.get_header_token()
    POWERBI_GROUP_ID = os.getenv('POWERBI_REALTIME_GROUP_ID')
    
    url = f'https://api.powerbi.com/v1.0/myorg/groups/{POWERBI_GROUP_ID}/reports/{reportId}/Rebind'
    r = requests.request(method="POST", url=url, headers=HEADER, data=json.dumps({"datasetId": datasetid}))
    r.status_code


# datasets = ['0ab084b5-2124-40bd-b5c2-3f7491ced4e4', '69cd8ef1-8d3a-44d0-b039-5b9232b78645', 'd1dcf6cf-d70b-4512-993b-381a6a60bb30', '934b3d31-122f-44b9-89ed-485290cd62e9', '818d9f8c-f08c-42bc-b661-bc04696123f1', 'ce2aca95-4921-4e80-9fd9-86d8f10c2a1c', 'ab8068ce-133f-4cbb-8e85-716381bbe4c2', 'da130543-47bb-442a-a651-b49e2731df32', 'effb52d9-df49-4bb0-90f6-2a26cd7acd06', 'fbbb8dca-ea98-4804-a11f-c71582eb63b4']

# datasetId = 'e1aa2492-4c6d-481e-b84f-53e2791c46d0'
# tableName = 'dim_produto_sistema'
tableDef =    {
        'name': 'dim_produto_sistema',
        'columns': [
            {'name': 'id_produto',                          'dataType': 'String'},
            {'name': 'id_produto_sistema',                  'dataType': 'String'},
            {'name': 'qtd_produto_sistema',                 'dataType': 'double'},
            {'name': 'valor_produto_sistema',               'dataType': 'double'},
            {'name': 'nome_produto_sistema',                'dataType': 'String'},
        ]
    }

datasets = ['ed85cd65-385b-4900-9346-ef905fe98fe0']

def update_powerbi_table(datasetId, tableName, tableDef):
    HEADER = powerbi_methods.get_header_token()
    POWERBI_GROUP_ID = os.getenv('POWERBI_REALTIME_GROUP_ID')
    
    for datasetId in datasets:
        url = f'https://api.powerbi.com/v1.0/myorg/groups/{POWERBI_GROUP_ID}/datasets/{datasetId}/tables/{tableName}'
        r = requests.request(method="PUT", url=url, headers=HEADER, data=json.dumps(tableDef))
        print(r.status_code)