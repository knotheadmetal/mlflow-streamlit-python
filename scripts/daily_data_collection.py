#!/usr/bin/env python3
"""
Daily Data Collection Script
Collects daily cryptocurrency and FIAT currency data and stores in Supabase.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import datetime, timedelta
import logging
from utils.data_fetcher import fetch_coingecko_data, fetch_exchangerate_data
from utils.database import insert_cotacoes
import pandas as pd

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('data_collection.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Configuration
CRYPTOCURRENCIES = [
    'bitcoin', 'ethereum', 'binancecoin', 'cardano', 'solana',
    'polkadot', 'dogecoin', 'avalanche-2', 'chainlink', 'polygon'
]

FIAT_PAIRS = [
    ('USD', 'BRL'),
    ('EUR', 'USD'),
    ('GBP', 'USD'),
    ('JPY', 'USD'),
    ('CAD', 'USD')
]

def collect_crypto_data():
    """Collects cryptocurrency data for the last 2 days."""
    logger.info("Starting cryptocurrency data collection...")
    all_data = []
    
    for crypto in CRYPTOCURRENCIES:
        try:
            logger.info(f"Fetching data for {crypto}...")
            df = fetch_coingecko_data(crypto, days=2, use_cache=False)
            
            if not df.empty:
                # Get only the latest day's data (yesterday)
                df['date'] = pd.to_datetime(df['date'])
                latest_date = df['date'].max()
                df_latest = df[df['date'] == latest_date].copy()
                
                if not df_latest.empty:
                    all_data.append(df_latest)
                    logger.info(f"Successfully collected data for {crypto}: {len(df_latest)} records")
                else:
                    logger.warning(f"No latest data found for {crypto}")
            else:
                logger.warning(f"No data returned for {crypto}")
                
        except Exception as e:
            logger.error(f"Error collecting data for {crypto}: {e}")
            continue
    
    if all_data:
        combined_df = pd.concat(all_data, ignore_index=True)
        logger.info(f"Combined cryptocurrency data: {len(combined_df)} total records")
        
        # Insert into database
        try:
            insert_cotacoes(combined_df)
            logger.info("Successfully inserted cryptocurrency data into database")
        except Exception as e:
            logger.error(f"Error inserting cryptocurrency data: {e}")
    else:
        logger.warning("No cryptocurrency data to insert")

def collect_fiat_data():
    """Collects FIAT currency data for the last 2 days."""
    logger.info("Starting FIAT currency data collection...")
    all_data = []
    
    end_date = datetime.now()
    start_date = end_date - timedelta(days=2)
    
    for base, target in FIAT_PAIRS:
        try:
            logger.info(f"Fetching data for {base}/{target}...")
            df = fetch_exchangerate_data(base, target, start_date, end_date, use_cache=False)
            
            if not df.empty:
                # Get only the latest day's data
                df['date'] = pd.to_datetime(df['date'])
                latest_date = df['date'].max()
                df_latest = df[df['date'] == latest_date].copy()
                
                if not df_latest.empty:
                    all_data.append(df_latest)
                    logger.info(f"Successfully collected data for {base}/{target}: {len(df_latest)} records")
                else:
                    logger.warning(f"No latest data found for {base}/{target}")
            else:
                logger.warning(f"No data returned for {base}/{target}")
                
        except Exception as e:
            logger.error(f"Error collecting data for {base}/{target}: {e}")
            continue
    
    if all_data:
        combined_df = pd.concat(all_data, ignore_index=True)
        logger.info(f"Combined FIAT data: {len(combined_df)} total records")
        
        # Insert into database
        try:
            insert_cotacoes(combined_df)
            logger.info("Successfully inserted FIAT data into database")
        except Exception as e:
            logger.error(f"Error inserting FIAT data: {e}")
    else:
        logger.warning("No FIAT data to insert")

def main():
    """Main function to run daily data collection."""
    logger.info("Starting daily data collection process...")
    
    try:
        collect_crypto_data()
        collect_fiat_data()
        logger.info("Daily data collection completed successfully")
    except Exception as e:
        logger.error(f"Error in daily data collection: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()

