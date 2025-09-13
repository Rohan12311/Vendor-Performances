import sqlite3
import pandas as pd
import logging
import time
from ingestion_db import ingest_db

logging.basicConfig(
    filename="logs/get_vendor_sales_summary.log", 
    level=logging.DEBUG,
    format='%(asctime)s - %(levelname)s - %(message)s', 
    filemode="a"
)

def create_vendor_summary(connection):
    '''This function will mearge the different tables to get overall vendor summary and adding new column in  the Resultant Data'''

    vendor_sales_summary = pd.read_sql_query("""WITH FreightSummary AS(
        SELECT
            vendorNumber,
            SUM(Freight) AS FreightCost
            FROM vendor_invoice
            GROUP BY VendorNumber                                  
    ),
        PurchaseSummary AS (
            SELECT            
                p.VendorNumber,
                p.vendorName,   
                p.Brand,
                p.Description,
                p.PurchasePrice,
                pp.Price AS ActualPrice,
                pp.Volume,
                SUM(P.Quantity) AS TotalPurchaseQuantity,
                SUM(p.Dollars) AS TotalPurchaseDollars
            FROM Purchases p
            JOIN purchase_prices pp
                ON p.Brand = PP.Brand
            WHERE p.PurchasePrice > 0
            GROUP BY P.VendorNumber, p.VendorName, p.Brand, p.Description, p.PurchasePrice, pp.Price, pp.Volume
        ),
        SalesSummary As (
            SELECT 
                VendorNo,
                Brand,
                SUM(SalesQuantity) AS TotalSalesQuantity,
                SUM(SalesDollars) AS TotalSalesDollars,
                SUM(SalesPrice) AS TotalSalesPrice,
                SUM(ExciseTax) AS TotalExciseTax
            FROM sales
            GROUP BY VendorNo, Brand
        )
    SELECT 
        ps.VendorNumber,
        ps.VendorName,
        ps.Brand,
        ps.Description,
        ps.PurchasePrice,
        ps.ActualPrice,
        ps.Volume,
        ps.TotalPurchaseQuantity,
        ps.TotalPurchaseDollars,
        ss.TotalSalesQuantity,
        ss.TotalSalesDollars,
        ss.TotalSalesPrice,
        ss.TotalExciseTax,
        fs.FreightCost
    FROM PurchaseSummary ps
    LEFT JOIN SalesSummary ss
        ON ps.VendorNumber = ss.VendorNo
        AND ps.Brand = ss.Brand
    LEFT JOIN FreightSummary fs
    ON ps.VendorNumber = fs.VendorNumber
    ORDER BY ps.TotalPurchaseDollars DESC""",connection)

    return vendor_sales_summary


def clean_data(df):
    '''This Function will clean the data'''
    # Changing datatype to float
    df['Volume'] = df['Volume'].astype('float')

    # filling missing value with 0
    df.fillna(0, inplace= True)

    # removing Space from cotegorical columns
    df['vendorName'] = df['vendorName'].str.strip()
    df['Description'] = df['Description'].str.strip()

    # Creating new columns for better analysis
    df['GrossProfit'] = df['TotalSalesDollars'] - df['TotalPurchaseDollars']
    df['ProfitMargin'] = (df['GrossProfit'] / df['TotalSalesDollars']) * 100
    df['StockTurnover']  = df['TotalSalesQuantity'] / df['TotalPurchaseQuantity']
    df['SalesToPurchaseRatio'] = df['TotalSalesDollars'] / df['TotalPurchaseDollars']


    return df

    

if __name__ == '__main__':
    # Creating database connection
    connection = sqlite3.connect('inventory.db')

    start = time.time()
    logging.info('Creating Vendor Summary Table.....')
    summar_df = create_vendor_summary(connection)
    logging.info(summar_df.head())

    logging.info('Cleaning Data....')
    clean_df = clean_data(summar_df)
    logging.info(clean_df.head())

    logging.info('Ingesting Data....')
    ingest_db(clean_df,'vendor_sales_summary',connection)
    end = time.time()
    Total_time = (end - start)/60  
    logging.info('Completed')
    logging.info(f'Total Time Taken: {Total_time} minutes')

    