import pandas as pd
import os
from sqlalchemy import create_engine  # sqlalchemy help to connect SQL 
# And create_engine use to create data base
import logging
import time

logging.basicConfig(
    filename="logs/ingestion.log", 
    level=logging.DEBUG,
    format='%(asctime)s - %(levelname)s - %(message)s', 
    filemode="a"
)


engine = create_engine('sqlite:///inventory.db')

def ingest_db(df, table_name, engine):
    '''Storing dataframe in Database'''
    df.to_sql(table_name,engine,if_exists='replace',index=False) 


def load_raw_data():
    '''This function load the CSV as dataframe and ingest into database'''
    start = time.time()

    for file in os.listdir('data'):

        if '.csv' in file:
            df = pd.read_csv('data/'+file)
            logging.info(f'Ingesting {file}')
            ingest_db(df, file[:-4],engine) 
            
    end = time.time()
    total_time = (end - start)/60
    logging.info('-------Ingetion complete-------')
        
    logging.info(f'Total Time Taken: {total_time} minutes')

if __name__ == '__main__':
    load_raw_data()