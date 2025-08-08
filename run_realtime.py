import os
import sys
current = os.path.dirname(os.path.realpath(__file__))
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(current))))
sys.path.append(project_root)

from . import load_dimensions
from _shared_libs import (
    powerbi_methods,
    database_connect_methods,
    sharepoint_methods,
    base_methods,
)

url = 'https://zigpay.sharepoint.com/sites/dados'

import datetime
import time
import pandas

""" def calculate_reqs(list_length, max_reqs = 60):
    # Requests per minute
    max_rph = max_reqs
    
    # Calculate time between reqs
    time_between_reqs = 1 / max_rph
    
    # Calculate time to all reqs
    total_time = time_between_reqs * list_length
    
    # Convert to time
    total_time_in_secs = total_time * 60 + 5
    
    return total_time_in_secs """

# def query_and_upload_to_powerbi(query, query_type, run_config, run_conn, last_run_time, context):
#     base_methods.global_log_info(f'Running {query_type} query', context=context)

#     df = pandas.DataFrame(None)
#     try:
#         df = database_connect_methods.create_df_from_sql(query, run_conn)

 #        base_methods.global_log_info(f'Finished {query_type} query with last_dtm as {last_run_time}', context=context)

#         if len(df.index) > 0:
#             last_run_time = df[[run_config[f"{query_type}_filter_time"].split('.')[1]]].max()[0]

#     except UnboundLocalError:
#         if run_config['db_type'] == 'mssql':
#             run_conn = database_connect_methods.connect_mssql()
#         elif run_config['db_type'] == 'pgsql':
#             run_conn = database_connect_methods.connect_pgsql()
            
#         if run_conn:
#             df = database_connect_methods.create_df_from_sql(query, run_conn)
                
#         if len(df.index) > 0:
#             last_run_time = df[[run_config[f"{query_type}_filter_time"].split('.')[1]]].max()[0]
        
#     except Exception as e:
#         print(str(e))
#         base_methods.global_log_info(str(e), context=context)

#     return (df, run_conn, last_run_time)

def get_conn_method(db_type):
    validation_array = {
        "mssql" : database_connect_methods.connect_mssql,
        "pgsql": database_connect_methods.connect_pgsql,
        "mysql": database_connect_methods.connect_mysql
    }

    return validation_array[db_type]
        

def db_connection_test(db_type):
    query_dict = {
        "mssql" : "select intcodigocliente from Cliente where intcodigocliente = 18809",
        "pgsql" : "select id from places limit 1","conn_method" 
        "mysql" : "select intcodigocliente from cliente where intcodigocliente = 18809",
    }

    query = query_dict[db_type]
    conn = get_conn_method(db_type)
    
    df = database_connect_methods.create_df_from_sql(query, conn())
    
    # Connection OK
    if len(df.index) > 0:
        return True 
    # Connection not ok
    else:
        return False


def query_and_upload_to_powerbi(query, query_type, run_config, run_conn, last_run_time, context):
    base_methods.global_log_info(f'Running {query_type} query', context=context)

    df = pandas.DataFrame(None)
    
    # First try connection 
    df = database_connect_methods.create_df_from_sql(query, run_conn)
   
    # Check df has values 
    if len(df.index) > 0:
        last_run_time = df[[run_config[f"{query_type}_filter_time"].split('.')[1]]].max()[0]
        base_methods.global_log_info(f'Finished {query_type} query with last_dtm as {last_run_time}', context=context)
        return (df, run_conn, last_run_time)

    # check if db connection is ok
    if db_connection_test(run_config['db_type']) == True:
        base_methods.global_log_info(f'Finished {query_type} query with last_dtm as {last_run_time}', context=context)
        return (df, run_conn, last_run_time)
    
    # db connection failed 
    else:
        try:
            # make new db connection 
            run_conn = get_conn_method(run_config['db_type'])()
            # try get transactions again 
            df = database_connect_methods.create_df_from_sql(query, run_conn)
            
            # Check df has values 
            if len(df.index) > 0:
                last_run_time = df[[run_config[f"{query_type}_filter_time"].split('.')[1]]].max()[0]
                base_methods.global_log_info(f'Finished {query_type} query with last_dtm as {last_run_time}', context=context)
                return (df, run_conn, last_run_time)
            
            # check if db connection is ok
            if db_connection_test(run_config['db_type']) == True:
                base_methods.global_log_info(f'Finished {query_type} query with last_dtm as {last_run_time}', context=context)
                return (df, run_conn, last_run_time)
            
            # we have db connection problemas 
            else:
                slack_client = context.resources.slack.get_client()
                slack_channel = '#alertas_realtime'
                message = f"Database connection failed"
                slack_client.chat_postMessage(channel=slack_channel, text=message)
                base_methods.global_log_info(f'Database connection failed', 'warn', context=context)
        
        except ConnectionError as e:
            exception = str(e)
            slack_client = context.resources.slack.get_client()
            slack_channel = '#alertas_realtime'
            message = f"Erro de conexão com o banco: \n{exception}"
            slack_client.chat_postMessage(channel=slack_channel, text=message)
            base_methods.global_log_info(f"Erro de conexão com o banco: {exception}", 'warn', context=context)
        except Exception as e:
            print(str(e))
            slack_client = context.resources.slack.get_client()
            slack_channel = '#alertas_realtime'
            message = f"{str(e)}"
            slack_client.chat_postMessage(channel=slack_channel, text=message)
            base_methods.global_log_info(str(e), 'warn', context=context)

              
    base_methods.global_log_info(f'Finished {query_type} query with last_dtm as {last_run_time}', context=context)
    return (df, run_conn, last_run_time)

#    codeventos = "18809"
#    input_datasetid_array = [{"datasetid": "b68a95ef-0fd4-4a79-b1fb-5b9bbfa2b20b", "translate_from":"pt", "translate_to": "es"}]
#    codeventos_principais = '18809'
#    trans_to = 'es'
#    run_estoque = False
#    context = None
#    run_end_date = datetime.datetime(2024, 1, 12, 11, 0, 0)
#    will_run_transacao = True
#    will_run_avaliacao = True
#    will_run_acesso = True
#    will_run_estoque_nadapay = False
#    will_run_status_terminal = False
#    will_run_dimensions = False
#    will_run_pre_carga = False
#    will_run_pessoa = True
#    will_run_campanha = True
#    will_update_dimensions = True
#    will_calc_used_bonus = False
#    event_timezone_adjust = 0
#    full_refresh_hour = None
#    other_product_codeventos = None
#    default_db = True
#    actual_session_only = False
#    run_post_event_pdf = False
#    sharepoint_slug = ''
#    is_organization = False

def realtime_run (
        context,
        codeventos,
        run_end_datetime,
        created_datasetid_array,
        will_run_transacao = True,
        will_run_avaliacao = False,
        will_run_acesso = False,
        will_run_estoque_nadapay = False,
        will_run_status_terminal = True,
        will_run_dimensions = True,
        will_run_pre_carga = False,
        will_run_pessoa = False,
        will_run_campanha = False,
        will_update_dimensions = True,
        will_calc_used_bonus = False,
        input_datasetid_array = None,
        codeventos_principais = None,
        run_estoque = False,
        run_post_event_pdf = False,
        actual_session_only = False,
        event_timezone_adjust = -3,
        full_refresh_hour = None,
        other_product_codeventos = None,
        default_db = True,
        sharepoint_slug = '',
        is_organization = False,
    ):

    i = 1
    isFirstRun = True
    config_datasetid_array = input_datasetid_array
    to_refresh = False
    fullRefreshFacts = False
    run_end_date = datetime.datetime.strptime(run_end_datetime, '%Y-%m-%d %H:%M:%S')
    
    codeventos = '\'' + '\',\''.join(codeventos.replace(' ', '').split(',')) + '\''
    if is_organization:
        df_to_events = database_connect_methods.create_df_from_sql(
            '''
                select
                        id::text as id
                from
                        places
                where
                        "organizationId"
                in
                        ({})
            '''.format(codeventos),
            database_connect_methods.connect_pgsql()
        )
        events_list = df_to_events['id'].to_list()
        codeventos = "'" + "','".join(events_list) + "'"

    if codeventos_principais == None:
        codeventos_principais = codeventos
    else:
        codeventos_principais = '\'' + '\',\''.join(codeventos_principais.replace(' ', '').split(',')) + '\''

        if is_organization:
            df_to_events = database_connect_methods.create_df_from_sql(
                '''
                    select
                            string_agg(id::text , ',') as id
                    from
                            places
                    where
                            "organizationId"
                    in
                            ({})
                '''.format(codeventos_principais),
                database_connect_methods.connect_pgsql()
            )
            events_list = df_to_events['id'].to_list()
            codeventos_principais = "'" + "','".join(events_list) + "'"

    if codeventos_principais == codeventos:
        split_eventos = codeventos.split(',')
    else:
        split_eventos = codeventos.split(',')
        split_eventos_principais = codeventos_principais.split(',')
        split_eventos = split_eventos + list(set(split_eventos_principais) - set(split_eventos))

    if other_product_codeventos == None:
        pass
    else:
       to_split = '\'' + '\',\''.join(other_product_codeventos.replace(' ', '').split(',')) + '\''
       split_other_codeventos = to_split.split(',')
       split_eventos = split_eventos + list(set(split_other_codeventos) - set(split_eventos))

    event_config_dict = {}

    #database selection
    if default_db:
        conn_net = database_connect_methods.connect_mssql()
    else:
        conn_net = database_connect_methods.connect_mysql()
    
    conn_lake = database_connect_methods.connect_datalake()
    conn_zig = database_connect_methods.connect_pgsql()
    ctx = sharepoint_methods.auth_context(url)

    # validate time interval
    requests_count = 0
    if will_run_transacao:
        requests_count += 1
    if will_run_avaliacao:
        requests_count += 1
    if will_run_acesso:
        requests_count += 1
    if will_run_estoque_nadapay:
        requests_count += 1
    if will_run_status_terminal:
        requests_count += 1
    if will_run_pre_carga:
        requests_count += 1
    if will_run_campanha:
        requests_count += 2


    """ interval_between_reqs = calculate_reqs(len(split_eventos), 70) """
    sleep_interval = (15 * requests_count) + 5

    if len(created_datasetid_array) > 0:
        datasetid_array = created_datasetid_array
    else:
        datasetid_array = config_datasetid_array
    
    product = 'N'
    product_other = 'Z'
    run_config = {
        "db_type": 'mssql',
        "datetime_field_cast": "datetime",
        "cashin_filter_field": 'Transacao.intcodigocliente',
        "cashin_filter_time": 'Transacao.sdtDataHoraConfirmacao',
        "cashout_filter_field": 'Transacao.intcodigocliente',
        "cashout_pix_filter_field": 'CobrancaPIX.dtmConfirmacao',
        "cashout_filter_time": 'Transacao.sdtDataHoraConfirmacao',
        "avaliacao_filter_field": 'QuestionarioAvaliacao.intcodigocliente',
        "avaliacao_filter_time": 'QuestionarioAvaliacaoResposta.dtmVotoConfirmado',
        "estoque_filter_field": 'EstoqueAplicativo.intCodigoCliente',
        "ingresso_filter_field": 'Ingresso.intCodigoCliente',
        "ingresso_acesso_filter_field": 'IngressoAcesso.intCodigoCliente',
        "ingresso_acesso_filter_time": 'IngressoAcesso.dtmRegistro',
        "status_terminal_filter_field": 't.intCodigoCliente',
        "status_terminal_filter_time": 't.dtmRegistro',
        "pre_carga_filter_field": 'movimentobaladeiroevento.intCodigoCliente',
        "pre_carga_filter_time": 'movimentobaladeiroevento.sdtDataHora',
        "pessoa_filter_field": 'Transacao.intcodigocliente',
        "pessoa_filter_time": 'cte_table.sdtDataHoraConfirmacao',
        "campanha_envio_filter_field": 'CampanhaClienteData.intCodigoCliente',
        "campanha_envio_filter_time": 'CampanhaClienteDataProdutoQueima.dtmEnvio',
        "campanha_queima_filter_field": 'CampanhaClienteData.intCodigoCliente',
        "campanha_queima_filter_time": 'CampanhaClienteDataProdutoQueima.dtmQueima',
    }
    run_conn = conn_net
    # run_other_conn = conn_zig

    base_methods.global_log_info(f'''select * from places where id in ({codeventos})''', context=context)
    try_z = database_connect_methods.create_df_from_sql(f'''select * from places where id in ({codeventos})''', conn_zig)
    if len(try_z.index) > 0:
        product = 'Z'
        product_other = 'N'
        # run_other_config = run_config
        run_config = {
            "db_type": 'pgsql',
            "datetime_field_cast": "timestamp",
            "cashin_filter_field": 't."placeId"',
            "cashin_filter_time": 't.date',
            "cashout_filter_field": 't."placeId"',
            "cashout_pix_filter_field": '',
            "cashout_filter_time": 't.date',
            "avaliacao_filter_field": 'QuestionarioAvaliacao.intcodigocliente',
            "avaliacao_filter_time": 'QuestionarioAvaliacaoResposta.dtmVotoConfirmado',
            "estoque_filter_field": 'EstoqueAplicativo.intCodigoCliente',
            "ingresso_filter_field": 'Ingresso.intCodigoCliente',
            "ingresso_acesso_filter_field": 'bar_checkins."placeId"',
            "ingresso_acesso_filter_time": 'bar_checkins.date',
            "status_terminal_filter_field": 't.intCodigoCliente',
            "status_terminal_filter_time": 't.dtmRegistro',
            "pessoa_filter_field": 'checkins."placeId"',
            "pessoa_filter_time": 'cte_table."sdtDataHoraConfirmacao"',
        }
        run_conn = conn_zig
        # run_other_conn = conn_net
    else:
        print('Not Z event')

    for event in split_eventos:
        # event = split_eventos[0]
        try_z = database_connect_methods.create_df_from_sql(f'select * from places where id in ({event})', conn_zig)
        if len(try_z.index) > 0:
            key_name = "db_type_" + event
            value_name = 'pgsql'
            event_config_dict[key_name] = value_name

            key_name = "datetime_field_cast_" + event
            value_name = "timestamp"
            event_config_dict[key_name] = value_name

            key_name = "cashin_filter_field_" + event
            value_name = 't."placeId"'
            event_config_dict[key_name] = value_name

            key_name = "cashin_filter_time_" + event
            value_name = 't.date'
            event_config_dict[key_name] = value_name

            key_name = "cashout_filter_field_" + event
            value_name = 't."placeId"'
            event_config_dict[key_name] = value_name

            key_name = "cashout_pix_filter_field_" + event
            value_name = ''
            event_config_dict[key_name] = value_name

            key_name = "cashout_filter_time_" + event
            value_name = 't.date'
            event_config_dict[key_name] = value_name
            key_name = "pessoa_filter_time_" + event

            value_name = 'sdtDataHoraConfirmacao'
            event_config_dict[key_name] = value_name
        else:
            key_name = "db_type_" + event
            value_name = 'mssql'
            event_config_dict[key_name] = value_name

            key_name = "datetime_field_cast_" + event
            value_name = "datetime"
            event_config_dict[key_name] = value_name

            key_name = "cashin_filter_field_" + event
            value_name = 'Transacao.intcodigocliente'
            event_config_dict[key_name] = value_name

            key_name = "cashin_filter_time_" + event
            value_name = 'Transacao.sdtDataHoraConfirmacao'
            event_config_dict[key_name] = value_name

            key_name = "cashout_filter_field_" + event
            value_name = 'Transacao.intcodigocliente'
            event_config_dict[key_name] = value_name

            key_name = "cashout_pix_filter_field_" + event
            value_name = 'CobrancaPIX.dtmConfirmacao'
            event_config_dict[key_name] = value_name

            key_name = "cashout_filter_time_" + event
            value_name = 'coalesce(PagamentoAdquirente.sdtDataHoraAdquirente, transacao.sdtDataHoraConfirmacao)'#'Transacao.sdtDataHoraConfirmacao'
            event_config_dict[key_name] = value_name
            
            key_name = "pessoa_filter_time_" + event
            value_name = 'sdtDataHoraConfirmacao'
            event_config_dict[key_name] = value_name
            
            key_name = "campanha_envio_filter_time_" + event
            value_name = 'dtmEnvio'
            event_config_dict[key_name] = value_name
            
            key_name = "campanha_queima_filter_time_" + event
            value_name = 'dtmQueima'
            event_config_dict[key_name] = value_name


    session_filter = ''
    if actual_session_only:
        session_id = database_connect_methods.create_df_from_sql(
            f'''
            select
                ClienteData_ID as ids
            from
                ClienteData (nolock)
            where
                1=1
                and (
                    intCodigoCliente in ({codeventos})
                    and getdate() between dtmInicio and dtmFim
                ) or (
                    intcodigocliente = 14409
                    and ClienteData_ID in (18998, 18997, 16386)
                )
            ''',
            conn_net
        )

        if len(session_id.index) > 0:
            session_filter = f'''and ClienteData_ID in ({', '.join(str(x) for x in session_id['ids'])})'''

    

    while run_end_date > datetime.datetime.now() or isFirstRun or fullRefreshFacts:
        
        if isFirstRun:
            isFirstRun = False
            transacao_fr = True
            powerbi_methods.truncate_push_dataset_table(datasetid_array=datasetid_array, table_name='Transacao', context=context)
            powerbi_methods.truncate_push_dataset_table(datasetid_array=datasetid_array, table_name='Avaliacao', context=context)
            powerbi_methods.truncate_push_dataset_table(datasetid_array=datasetid_array, table_name='IngressoAcesso', context=context)
            powerbi_methods.truncate_push_dataset_table(datasetid_array=datasetid_array, table_name='StatusTerminal', context=context)
            powerbi_methods.truncate_push_dataset_table(datasetid_array=datasetid_array, table_name='PreCarga', context=context)
            powerbi_methods.truncate_push_dataset_table(datasetid_array=datasetid_array, table_name='dim_pessoa', context=context)
            powerbi_methods.truncate_push_dataset_table(datasetid_array=datasetid_array, table_name='CampanhaProdutoEnvio', context=context)
            powerbi_methods.truncate_push_dataset_table(datasetid_array=datasetid_array, table_name='CampanhaProdutoQueima', context=context)
            

            max_cashin = datetime.datetime(1900, 1, 1)
            max_cashout = datetime.datetime(1900, 1, 1)
            # max_other_cashin = datetime.datetime(1900, 1, 1)
            # max_other_cashout = datetime.datetime(1900, 1, 1)
            max_avaliacao = datetime.datetime(1900, 1, 1)
            max_ingressoacesso = datetime.datetime(1900, 1, 1)
            max_pre_carga = datetime.datetime(1900, 1, 1)
            max_pessoa = datetime.datetime(1900, 1, 1)
            max_campanha_envio = datetime.datetime(1900, 1, 1)
            max_campanha_queima = datetime.datetime(1900, 1, 1)

            for event in split_eventos:
                key_name = "max_cashin_" + event
                value_name = max_cashin
                event_config_dict[key_name] = value_name

                key_name = "max_cashout_" + event
                value_name = max_cashout
                event_config_dict[key_name] = value_name

            """ if other_product_codeventos:
                for event in split_other_codeventos:
                    key_name = "max_other_cashin_" + event
                    value_name = max_other_cashin
                    event_config_dict[key_name] = value_name

                    key_name = "max_other_cashout_" + event
                    value_name = max_other_cashout
                    event_config_dict[key_name] = value_name """
            
            base_methods.global_log_info(str(event_config_dict), context=context)

            if will_run_dimensions:
                base_methods.global_log_info('Loading Dimensions', context=context)

                load_dimensions.load_core_dimensions(
                    context=context,
                    conn_net=conn_net,
                    conn_lake=conn_lake,
                    conn_zig=conn_zig,
                    product=product,
                    ctx=ctx,
                    intcodigocliente=codeventos,
                    datasetid_array=datasetid_array,
                    intcodigocliente_principal=codeventos_principais,
                    run_estoque_sharepoint=run_estoque,
                    run_post_event_pdf = run_post_event_pdf,
                    first_load=True,
                    run_end_date=run_end_date,
                    sharepoint_slug=sharepoint_slug,
                )

                if other_product_codeventos:
                    load_dimensions.load_core_dimensions(
                        context=context,
                        conn_net=conn_net,
                        conn_lake=conn_lake,
                        conn_zig=conn_zig,
                        product=product_other,
                        ctx=ctx,
                        intcodigocliente=other_product_codeventos,
                        datasetid_array=datasetid_array,
                        intcodigocliente_principal='1',
                        run_estoque_sharepoint=run_estoque,
                        run_post_event_pdf = run_post_event_pdf,
                        first_load=False,
                        run_end_date=run_end_date,
                        sharepoint_slug=sharepoint_slug,
                    )

                base_methods.global_log_info('Finished Dimensions', context=context)

        # Force refresh in determined time every event day
        if full_refresh_hour:
            if (datetime.datetime.now() + datetime.timedelta(hours=event_timezone_adjust)).hour == full_refresh_hour and to_refresh:
                # isFirstRun = True
                to_refresh = False
                fullRefreshFacts = True
            elif (datetime.datetime.now() + datetime.timedelta(hours=event_timezone_adjust) + datetime.timedelta(hours=1)).hour == full_refresh_hour:
                to_refresh = True

        if fullRefreshFacts:
            fullRefreshFacts = False
            transacao_fr = True
            powerbi_methods.truncate_push_dataset_table(datasetid_array=datasetid_array, table_name='Transacao', context=context)
            powerbi_methods.truncate_push_dataset_table(datasetid_array=datasetid_array, table_name='Avaliacao', context=context)
            powerbi_methods.truncate_push_dataset_table(datasetid_array=datasetid_array, table_name='IngressoAcesso', context=context)
            powerbi_methods.truncate_push_dataset_table(datasetid_array=datasetid_array, table_name='StatusTerminal', context=context)
            powerbi_methods.truncate_push_dataset_table(datasetid_array=datasetid_array, table_name='PreCarga', context=context)
            powerbi_methods.truncate_push_dataset_table(datasetid_array=datasetid_array, table_name='dim_pessoa', context=context)
            powerbi_methods.truncate_push_dataset_table(datasetid_array=datasetid_array, table_name='CampanhaProdutoEnvio', context=context)
            powerbi_methods.truncate_push_dataset_table(datasetid_array=datasetid_array, table_name='CampanhaProdutoQueima', context=context)
            

            max_cashin = datetime.datetime(1900, 1, 1)
            max_cashout = datetime.datetime(1900, 1, 1)
            # max_other_cashin = datetime.datetime(1900, 1, 1)
            # max_other_cashout = datetime.datetime(1900, 1, 1)
            max_avaliacao = datetime.datetime(1900, 1, 1)
            max_ingressoacesso = datetime.datetime(1900, 1, 1)
            max_pre_carga = datetime.datetime(1900, 1, 1)
            max_pessoa = datetime.datetime(1900, 1, 1)
            max_campanha_envio = datetime.datetime(1900, 1, 1)
            max_campanha_queima = datetime.datetime(1900, 1, 1)

            for event in split_eventos:
                key_name = "max_cashin_" + event
                value_name = max_cashin
                event_config_dict[key_name] = value_name

                key_name = "max_cashout_" + event
                value_name = max_cashout
                event_config_dict[key_name] = value_name

            """ if other_product_codeventos:
                for event in split_other_codeventos:
                    key_name = "max_other_cashin_" + event
                    value_name = max_other_cashin
                    event_config_dict[key_name] = value_name

                    key_name = "max_other_cashout_" + event
                    value_name = max_other_cashout
                    event_config_dict[key_name] = value_name """
            
            base_methods.global_log_info('Facts will be refreshed! ' + str(event_config_dict), context=context)



        # upload dimensions
        if i % 10 == 0 and will_update_dimensions:
            load_dimensions.load_core_dimensions(
                context=context,
                conn_net=conn_net,
                conn_lake=conn_lake,
                conn_zig=conn_zig,
                product=product,
                ctx=ctx,
                intcodigocliente=codeventos,
                datasetid_array=datasetid_array,
                intcodigocliente_principal=codeventos_principais,
                run_estoque_sharepoint=run_estoque,
                run_post_event_pdf = run_post_event_pdf,
                run_end_date=run_end_date,
                sharepoint_slug=sharepoint_slug,
            )

            if other_product_codeventos:
                load_dimensions.load_core_dimensions(
                    context=context,
                    conn_net=conn_net,
                    conn_lake=conn_lake,
                    conn_zig=conn_zig,
                    product=product_other,
                    ctx=ctx,
                    intcodigocliente=other_product_codeventos,
                    datasetid_array=datasetid_array,
                    intcodigocliente_principal='1',
                    run_estoque_sharepoint=run_estoque,
                    run_post_event_pdf = run_post_event_pdf,
                    run_end_date=run_end_date,
                    truncate_tables=False,
                    sharepoint_slug=sharepoint_slug,
                )
        
        # upload dimensions
        if i % 4 == 0 and run_estoque and will_update_dimensions:
            load_dimensions.load_core_dimensions(
                context=context,
                conn_net=conn_net,
                conn_lake=conn_lake,
                conn_zig=conn_zig,
                product=product,
                ctx=ctx,
                intcodigocliente=codeventos,
                datasetid_array=datasetid_array,
                intcodigocliente_principal=codeventos_principais,
                run_estoque_sharepoint=run_estoque,
                run_post_event_pdf = run_post_event_pdf,
                run_end_date=run_end_date,
                sharepoint_slug=sharepoint_slug,
                upload_estoque=True
            )

            if other_product_codeventos:
                load_dimensions.load_core_dimensions(
                    context=context,
                    conn_net=conn_net,
                    conn_lake=conn_lake,
                    conn_zig=conn_zig,
                    product=product_other,
                    ctx=ctx,
                    intcodigocliente=other_product_codeventos,
                    datasetid_array=datasetid_array,
                    intcodigocliente_principal='1',
                    run_estoque_sharepoint=run_estoque,
                    run_post_event_pdf = run_post_event_pdf,
                    run_end_date=run_end_date,
                    truncate_tables=False,
                    sharepoint_slug=sharepoint_slug,
                    upload_estoque=True
                )

        if will_run_transacao:
            append_used_bonus = ''
            if will_calc_used_bonus:
                with open(os.path.join(current, 'queries', f'{event_config_dict["db_type_" + event]}_used_bonus.sql'), 'r') as f:
                    append_used_bonus = f.read()
            
            if transacao_fr:
                transacao_fr = False
                for event in split_eventos:
                    # event = split_eventos[0]
                    max_cashin = event_config_dict["max_cashin_" + event]
                # upload cashin
                    base_methods.global_log_info(f'''event: {event}''', context=context)
                    with open(os.path.join(current, 'queries', f'{event_config_dict["db_type_" + event]}_cashin.sql'), 'r') as f:
                        cashin_query = f.read()

                        cashin_query = cashin_query.replace(
                            '--{{intcodigocliente}}',
                            f'and {event_config_dict["cashin_filter_field_" + event]} in ({event})'
                        ).replace(
                            '--{{append_where}}',
                            "and " + event_config_dict["cashin_filter_time_" + event] + " > cast('" + max_cashin.strftime('%Y-%m-%d %H:%M:%S.%f')[:-3] + "' as " + event_config_dict["datetime_field_cast_" + event] + ")\n" + session_filter
                        ).replace(
                            '{{event_time_zone}}',
                            str(event_timezone_adjust)
                        )

                    df_cashin = pandas.DataFrame(None)
                    df_cashin, run_conn, max_cashin = query_and_upload_to_powerbi(
                        query=cashin_query,
                        query_type='cashin',
                        run_config=run_config,
                        run_conn=run_conn,
                        last_run_time=max_cashin,
                        context=context)

                    if max_cashin == None:
                        event_config_dict["max_cashin_" + event] = event_config_dict["max_cashin_" + event] 
                    else:
                        event_config_dict["max_cashin_" + event] = max_cashin

                    
                    max_cashout = event_config_dict["max_cashout_" + event]
                    
                    # upload cashout
                    with open(os.path.join(current, 'queries', f'{event_config_dict["db_type_" + event]}_cashout.sql'), 'r') as f:
                        cashout_query = f.read()

                        cashout_query = cashout_query.replace(
                            '--{{intcodigocliente}}',
                            f'and {event_config_dict["cashout_filter_field_" + event]} in ({event})'
                        ).replace(
                            '--{{append_where}}',
                            "and " + event_config_dict["cashout_filter_time_" + event] + " > cast('" + max_cashout.strftime('%Y-%m-%d %H:%M:%S.%f')[:-3] + "' as " + event_config_dict["datetime_field_cast_" + event] + ")\n" + session_filter
                        ).replace(
                            '{{event_time_zone}}',
                            str(event_timezone_adjust)
                        ).replace(
                            '--{{append_pix_where}}',
                            "and " + event_config_dict["cashout_pix_filter_field_" + event] + " > cast('" + max_cashout.strftime('%Y-%m-%d %H:%M:%S.%f')[:-3] + "' as " + event_config_dict["datetime_field_cast_" + event] + ")\n" + session_filter
                        ).replace(
                            '--{{append_used_bonus}}',
                            append_used_bonus
                        )

                    df_cashout = pandas.DataFrame(None)
                    df_cashout, run_conn, max_cashout = query_and_upload_to_powerbi(cashout_query, 'cashout', run_config, run_conn, max_cashout, context)
                    
                    if max_cashout == None:
                        event_config_dict["max_cashout_" + event] = event_config_dict["max_cashout_" + event] 
                    else:
                        event_config_dict["max_cashout_" + event] = max_cashout

                    
                    cols_to_drop = []
                    cols_to_drop = [event_config_dict["cashout_filter_time_" + event].split('.')[1]]

                    df_cashin = df_cashin.reset_index(drop=True)
                    df_cashout = df_cashout.reset_index(drop=True)

                    df_upload = pandas.concat([df_cashin, df_cashout])
                    if 'sdtDataHoraConfirmacao' in df_upload.columns:
                        cols_to_drop += ['sdtDataHoraConfirmacao']
                    
                    for col in cols_to_drop:
                        if col in df_upload.columns:
                            df_upload = df_upload.drop(col, axis=1)

                    if len(df_upload.index) > 0:
                        powerbi_methods.send_to_dataset_table(
                            df=df_upload,
                            datasetid_array=datasetid_array,
                            table_name='Transacao',
                            context=context
                        )
                        base_methods.global_log_info('Transacao loaded ' + 'Event' + event + ' ' + str(len(df_upload.index)) + ' rows', context=context)
                        
                        time.sleep(sleep_interval)
            else:
                df_to_pbi = pandas.DataFrame(None)
                for event in split_eventos:
                    # event = split_eventos[15]
                    max_cashin = event_config_dict["max_cashin_" + event]
                # upload cashin
                    base_methods.global_log_info(f'''event: {event}''', context=context)
                    with open(os.path.join(current, 'queries', f'{event_config_dict["db_type_" + event]}_cashin.sql'), 'r') as f:
                        cashin_query = f.read()

                        cashin_query = cashin_query.replace(
                            '--{{intcodigocliente}}',
                            f'and {event_config_dict["cashin_filter_field_" + event]} in ({event})'
                        ).replace(
                            '--{{append_where}}',
                            "and " + event_config_dict["cashin_filter_time_" + event] + " > cast('" + max_cashin.strftime('%Y-%m-%d %H:%M:%S.%f')[:-3] + "' as " + event_config_dict["datetime_field_cast_" + event] + ")\n" + session_filter
                        ).replace(
                            '{{event_time_zone}}',
                            str(event_timezone_adjust)
                        )

                    df_cashin = pandas.DataFrame(None)
                    df_cashin, run_conn, max_cashin = query_and_upload_to_powerbi(
                        query=cashin_query,
                        query_type='cashin',
                        run_config=run_config,
                        run_conn=run_conn,
                        last_run_time=max_cashin,
                        context=context)

                    if max_cashin == None:
                        event_config_dict["max_cashin_" + event] = event_config_dict["max_cashin_" + event] 
                    else:
                        event_config_dict["max_cashin_" + event] = max_cashin

                    
                    max_cashout = event_config_dict["max_cashout_" + event]
                    
                    # upload cashout
                    with open(os.path.join(current, 'queries', f'{event_config_dict["db_type_" + event]}_cashout.sql'), 'r') as f:
                        cashout_query = f.read()

                        cashout_query = cashout_query.replace(
                            '--{{intcodigocliente}}',
                            f'and {event_config_dict["cashout_filter_field_" + event]} in ({event})'
                        ).replace(
                            '--{{append_where}}',
                            "and " + event_config_dict["cashout_filter_time_" + event] + " > cast('" + max_cashout.strftime('%Y-%m-%d %H:%M:%S.%f')[:-3] + "' as " + event_config_dict["datetime_field_cast_" + event] + ")\n" + session_filter
                        ).replace(
                            '{{event_time_zone}}',
                            str(event_timezone_adjust)
                        ).replace(
                            '--{{append_pix_where}}',
                            "and " + event_config_dict["cashout_pix_filter_field_" + event] + " > cast('" + max_cashout.strftime('%Y-%m-%d %H:%M:%S.%f')[:-3] + "' as " + event_config_dict["datetime_field_cast_" + event] + ")\n" + session_filter
                        ).replace(
                            '--{{append_used_bonus}}',
                            append_used_bonus
                        )

                    df_cashout = pandas.DataFrame(None)
                    df_cashout, run_conn, max_cashout = query_and_upload_to_powerbi(cashout_query, 'cashout', run_config, run_conn, max_cashout, context)
                    
                    if max_cashout == None:
                        event_config_dict["max_cashout_" + event] = event_config_dict["max_cashout_" + event] 
                    else:
                        event_config_dict["max_cashout_" + event] = max_cashout

                            
                    cols_to_drop = []
                    cols_to_drop = [event_config_dict["cashout_filter_time_" + event].split('.')[1]]

                    df_cashin = df_cashin.reset_index(drop=True)
                    df_cashout = df_cashout.reset_index(drop=True)

                    df_upload = pandas.concat([df_cashin, df_cashout])
                    if 'sdtDataHoraConfirmacao' in df_upload.columns:
                        cols_to_drop += ['sdtDataHoraConfirmacao']
                    
                    for col in cols_to_drop:
                        if col in df_upload.columns:
                            df_upload = df_upload.drop(col, axis=1)

                    df_to_pbi = pandas.concat([df_to_pbi, df_upload])

                if len(df_to_pbi.index) > 0:
                    powerbi_methods.send_to_dataset_table(
                        df=df_to_pbi,
                        datasetid_array=datasetid_array,
                        table_name='Transacao',
                        context=context
                    )
                    base_methods.global_log_info('Transacao loaded ' + str(len(df_to_pbi.index)) + ' rows', context=context)
                    
                    time.sleep(sleep_interval)


        if will_run_avaliacao:
            # upload avaliacao
            with open(os.path.join(current, 'queries', f'{run_config["db_type"]}_avaliacao.sql'), 'r') as f:
                avaliacao_query = f.read()
            
            base_methods.global_log_info('Running avaliacao query', context=context)

            df_avaliacao = database_connect_methods.create_df_from_sql(
                avaliacao_query.replace(
                    '--{{intcodigocliente}}',
                    f'and {run_config["avaliacao_filter_field"]} in ({codeventos})'
                ).replace(
                    '--{{append_where}}',
                    "and " + run_config["avaliacao_filter_time"] + " > cast('" + max_avaliacao.strftime('%Y-%m-%d %H:%M:%S.%f')[:-3] + "' as " + run_config['datetime_field_cast'] + ")"
                ),
                run_conn
            )

            base_methods.global_log_info(f'Finished avaliacao query with last_dtm as {max_avaliacao}', context=context)

            if len(df_avaliacao.index) > 0:
                powerbi_methods.send_to_dataset_table(
                    df=df_avaliacao.drop([run_config["avaliacao_filter_time"].split('.')[1]], axis=1),
                    datasetid_array=datasetid_array,
                    table_name='Avaliacao',
                    context=context
                )
                max_avaliacao = df_avaliacao[[run_config["avaliacao_filter_time"].split('.')[1]]].max()[0]


        if will_run_estoque_nadapay:
            # upload estoque nadapay
            with open(os.path.join(current, 'queries', f'{run_config["db_type"]}_estoque.sql'), 'r') as f:
                estoque_query = f.read()
            
            base_methods.global_log_info('Running estoque query', context=context)
            df_estoque = database_connect_methods.create_df_from_sql(
                estoque_query.replace(
                    '--{{intcodigocliente}}',
                    f'and {run_config["estoque_filter_field"]} in ({codeventos})'
                ),
                run_conn
            )

            base_methods.global_log_info('Finished estoque query', context=context)

            powerbi_methods.truncate_push_dataset_table(datasetid_array=datasetid_array, table_name='Estoque_NadaPay', context=context)
            if len(df_estoque.index) > 0:
                powerbi_methods.send_to_dataset_table(
                    df=df_estoque,
                    datasetid_array=datasetid_array,
                    table_name='Estoque_NadaPay',
                    context=context
                )

        if will_run_acesso:
            # upload Ingresso
            if (i == 1 or i % 30 == 0) and run_config["db_type"] != 'pgsql':
                with open(os.path.join(current, 'queries', f'{run_config["db_type"]}_ingresso.sql'), 'r') as f:
                    ingresso_query = f.read()

                base_methods.global_log_info('Running ingresso query', context=context)

                df_ingresso = database_connect_methods.create_df_from_sql(
                    ingresso_query.replace(
                        '--{{intcodigocliente}}',
                        f'and {run_config["ingresso_filter_field"]} in ({codeventos})'
                    ),
                    run_conn
                )

                base_methods.global_log_info('Finished ingresso query', context=context)

                powerbi_methods.truncate_push_dataset_table(datasetid_array=datasetid_array, table_name='Ingresso', context=context)
                if len(df_ingresso.index) > 0:
                    powerbi_methods.send_to_dataset_table(
                        df=df_ingresso,
                        datasetid_array=datasetid_array,
                        table_name='Ingresso',
                        context=context
                    )


            # upload IngressoAcesso
            with open(os.path.join(current, 'queries', f'{run_config["db_type"]}_ingresso_acesso.sql'), 'r') as f:
                ingresso_acesso_query = f.read()

            base_methods.global_log_info('Running ingresso acesso query', context=context)

            df_ingresso_acesso = database_connect_methods.create_df_from_sql(
                ingresso_acesso_query.replace(
                    '--{{intcodigocliente}}',
                    f'and {run_config["ingresso_acesso_filter_field"]} in ({codeventos})'
                ).replace(
                    '--{{append_where}}',
                    "and " + run_config["ingresso_acesso_filter_time"] + " > cast('" + max_ingressoacesso.strftime('%Y-%m-%d %H:%M:%S.%f')[:-3] + "' as " + run_config['datetime_field_cast'] + ")"
                ),
                run_conn
            )

            base_methods.global_log_info('Finished ingresso acesso query', context=context)

            if len(df_ingresso_acesso.index) > 0:
                powerbi_methods.send_to_dataset_table(
                    df=df_ingresso_acesso.drop([run_config["ingresso_acesso_filter_time"].split('.')[1]], axis = 1),
                    datasetid_array=datasetid_array,
                    table_name='IngressoAcesso',
                    context=context
                )
                max_ingressoacesso = df_ingresso_acesso[[run_config["ingresso_acesso_filter_time"].split('.')[1]]].max()[0]


        if will_run_status_terminal:
            if i == 1 or i % 10 == 0 or len(split_eventos) > 5:
                # upload status_terminal
                with open(os.path.join(current, 'queries', f'{run_config["db_type"]}_status_terminal.sql'), 'r') as f:
                    status_terminal_query = f.read()

                base_methods.global_log_info('Running status_terminal query', context=context)

                df_status_terminal = database_connect_methods.create_df_from_sql(
                    status_terminal_query.replace(
                        '--{{intcodigocliente}}',
                        f'and {run_config["status_terminal_filter_field"]} in ({codeventos})'
                    ),
                    run_conn
                )

                base_methods.global_log_info('Finished status_terminal query', context=context)

                powerbi_methods.truncate_push_dataset_table(datasetid_array=datasetid_array, table_name='StatusTerminal', context=context)
                if len(df_status_terminal.index) > 0:
                    powerbi_methods.send_to_dataset_table(
                        df=df_status_terminal.drop([run_config["status_terminal_filter_time"].split('.')[1]], axis=1),
                        datasetid_array=datasetid_array,
                        table_name='StatusTerminal',
                        context=context
                    )


        if will_run_pre_carga:
            # upload PreCarga
            with open(os.path.join(current, 'queries', f'{run_config["db_type"]}_precarga.sql'), 'r') as f:
                precarga_query = f.read()

            base_methods.global_log_info('Running pre carga query', context=context)

            df_precarga_acesso = database_connect_methods.create_df_from_sql(
                precarga_query.replace(
                    '--{{intcodigocliente}}',
                    f'and {run_config["pre_carga_filter_field"]} in ({codeventos})'
                ).replace(
                    '--{{append_where}}',
                    "and " + run_config["pre_carga_filter_time"] + " > cast('" + max_pre_carga.strftime('%Y-%m-%d %H:%M:%S.%f')[:-3] + "' as " + run_config['datetime_field_cast'] + ")"
                ),
                run_conn
            )

            base_methods.global_log_info('Finished pre carga query', context=context)

            if len(df_precarga_acesso.index) > 0:
                powerbi_methods.send_to_dataset_table(
                    df=df_precarga_acesso.drop([run_config["pre_carga_filter_time"].split('.')[1]], axis = 1),
                    datasetid_array=datasetid_array,
                    table_name='PreCarga',
                    context=context
                )
                max_pre_carga = df_precarga_acesso[[run_config["pre_carga_filter_time"].split('.')[1]]].max()[0]


        if will_run_pessoa:
            # upload avaliacao
            with open(os.path.join(current, 'queries', f'{run_config["db_type"]}_pessoa.sql'), 'r') as f:
                pessoa_query = f.read()
            
            base_methods.global_log_info('Running pessoa query', context=context)

            df_pessoa = database_connect_methods.create_df_from_sql(
                pessoa_query.replace(
                    '--{{intcodigocliente}}',
                    f'and {run_config["pessoa_filter_field"]} in ({codeventos})'
                ).replace(
                    '--{{append_where}}',
                    "and " + run_config["pessoa_filter_time"] + " > cast('" + max_pessoa.strftime('%Y-%m-%d %H:%M:%S.%f')[:-3] + "' as " + run_config['datetime_field_cast'] + ")"
                ),
                run_conn
            )

            base_methods.global_log_info(f'Finished pessoa query with last_dtm as {max_pessoa}', context=context)

            if len(df_pessoa.index) > 0:
                powerbi_methods.send_to_dataset_table(
                    df=df_pessoa.drop([run_config["pessoa_filter_time"].split('.')[1].replace("\"", '')], axis=1),
                    datasetid_array=datasetid_array,
                    table_name='dim_pessoa',
                    context=context
                )
                max_pessoa = df_pessoa[[run_config["pessoa_filter_time"].split('.')[1].replace("\"", '')]].max()[0]


        if will_run_campanha:
            # upload CampanhaProdutoEnvio
            with open(os.path.join(current, 'queries', f'{run_config["db_type"]}_campanha_envio.sql'), 'r') as f:
                campanha_envio_query = f.read()

            base_methods.global_log_info('Running campanha produto envio query', context=context)

            df_campanha_envio = database_connect_methods.create_df_from_sql(
                campanha_envio_query.replace(
                    '--{{intcodigocliente}}',
                    f'and {run_config["campanha_envio_filter_field"]} in ({codeventos})'
                ).replace(
                    '--{{append_where}}',
                    "and " + run_config["campanha_envio_filter_time"] + " > cast('" + max_campanha_envio.strftime('%Y-%m-%d %H:%M:%S.%f')[:-3] + "' as " + run_config['datetime_field_cast'] + ")"
                ),
                run_conn
            )

            base_methods.global_log_info('Finished campanha produto envio query', context=context)

            if len(df_campanha_envio.index) > 0:
                powerbi_methods.send_to_dataset_table(
                    df=df_campanha_envio.drop([run_config["campanha_envio_filter_time"].split('.')[1]], axis = 1),
                    datasetid_array=datasetid_array,
                    table_name='CampanhaProdutoEnvio',
                    context=context
                )
                max_campanha_envio = df_campanha_envio[[run_config["campanha_envio_filter_time"].split('.')[1]]].max()[0]
            
            
            # upload CampanhaProdutoQueima
            with open(os.path.join(current, 'queries', f'{run_config["db_type"]}_campanha_queima.sql'), 'r') as f:
                campanha_queima_query = f.read()

            base_methods.global_log_info('Running campanha produto queima query', context=context)

            df_campanha_queima = database_connect_methods.create_df_from_sql(
                campanha_queima_query.replace(
                    '--{{intcodigocliente}}',
                    f'and {run_config["campanha_queima_filter_field"]} in ({codeventos})'
                ).replace(
                    '--{{append_where}}',
                    "and " + run_config["campanha_queima_filter_time"] + " > cast('" + max_campanha_queima.strftime('%Y-%m-%d %H:%M:%S.%f')[:-3] + "' as " + run_config['datetime_field_cast'] + ")"
                ),
                run_conn
            )

            base_methods.global_log_info('Finished campanha produto queima query', context=context)

            if len(df_campanha_queima.index) > 0:
                powerbi_methods.send_to_dataset_table(
                    df=df_campanha_queima.drop([run_config["campanha_queima_filter_time"].split('.')[1]], axis = 1),
                    datasetid_array=datasetid_array,
                    table_name='CampanhaProdutoQueima',
                    context=context
                )
                max_campanha_queima = df_campanha_queima[[run_config["campanha_queima_filter_time"].split('.')[1]]].max()[0]

        i+=1
        print(str(datasetid_array), 'End of ticker run...\n')
        base_methods.global_log_info(f'{codeventos} tick run ended ... waiting {sleep_interval}s', context=context)
        time.sleep(sleep_interval)
    return i



""" def export_pbi_file(reportid, user):
     # conversation = app.client.conversations_open(users=user)
    ret_status = {"percentComplete": 0}

    AUTHORITY_URL = 'https://login.windows.net/common'
    RESOURCE_URL = 'https://analysis.windows.net/powerbi/api'

    context = adal.AuthenticationContext(authority=AUTHORITY_URL, validate_authority=True, api_version=None)
    token = context.acquire_token_with_username_password(resource=RESOURCE_URL, client_id=POWERBI_CLIENT_ID, username=POWERBI_USER, password=POWERBI_PASS)
    access_token = token.get('accessToken')
    HEADER = {'Content-type': 'application/json', 'Authorization': f'Bearer {access_token}'}

    req = requests.post('https://api.powerbi.com/v1.0/myorg/groups/'+POWERBI_GROUP_ID+'/reports/'+reportid+'/ExportTo', headers=HEADER, json={"format": "PDF"})
    ret_export = json.loads(req.content)
   # app.client.chat_postMessage(
   #     text='PBI file export requested started!',
   #     channel=conversation['channel']['id']
   # )

    while ret_status['percentComplete'] < 100:
        req = requests.get('https://api.powerbi.com/v1.0/myorg/groups/'+POWERBI_GROUP_ID+'/reports/'+reportid+'/exports/'+ret_export['id'], headers=HEADER)
        ret_status = json.loads(req.content)

        app.client.chat_postMessage(
            text='PBI file not ready yet! Waiting for 10s',
            channel=conversation['channel']['id']
        )
        time.sleep(10)

    req = requests.get('https://api.powerbi.com/v1.0/myorg/groups/'+POWERBI_GROUP_ID+'/reports/'+reportid+'/exports/'+ret_export['id']+'/file', headers=HEADER)
    new_file = app.client.files_upload(
        content=req.content,
        filename=ret_status['reportName'] + '.pdf',
        title=ret_status['reportName']
    )
    time.sleep(5)
    file_url = new_file.get("file").get("permalink")
    app.client.chat_postMessage(
        text=f'PBI file link! {file_url}',
        channel=conversation['channel']['id']
    ) """