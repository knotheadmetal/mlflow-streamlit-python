from supabase import create_client, Client
import os
from dotenv import load_dotenv
import pandas as pd
import logging
from typing import Optional, List, Dict, Any

load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

def get_supabase_client() -> Client:
    """Initializes and returns a Supabase client."""
    if not SUPABASE_URL or not SUPABASE_KEY:
        raise ValueError("Supabase URL and Key must be set in .env file")
    return create_client(SUPABASE_URL, SUPABASE_KEY)

def insert_cotacoes(df: pd.DataFrame) -> Optional[List[Dict[Any, Any]]]:
    """Inserts a DataFrame of quotes into the 'cotacoes' table with error handling."""
    if df.empty:
        logger.warning("Empty DataFrame provided to insert_cotacoes")
        return None
        
    supabase = get_supabase_client()
    
    # Convert DataFrame to records, handling NaN values
    df_clean = df.copy()
    df_clean = df_clean.where(pd.notnull(df_clean), None)  # Replace NaN with None
    
    # Ensure date is in the correct format
    if 'date' in df_clean.columns:
        df_clean['date'] = pd.to_datetime(df_clean['date']).dt.date
    
    data = df_clean.to_dict(orient='records')
    
    try:
        # Use upsert to handle duplicate entries
        response = supabase.table('cotacoes').upsert(data, on_conflict='symbol,currency,date').execute()
        logger.info(f"Successfully upserted {len(response.data)} records into cotacoes table")
        return response.data
    except Exception as e:
        logger.error(f"Error inserting cotacoes: {e}")
        # Try inserting records one by one to identify problematic records
        successful_inserts = 0
        for i, record in enumerate(data):
            try:
                supabase.table('cotacoes').upsert([record], on_conflict='symbol,currency,date').execute()
                successful_inserts += 1
            except Exception as record_error:
                logger.error(f"Error inserting record {i}: {record_error}")
                logger.error(f"Problematic record: {record}")
        
        if successful_inserts > 0:
            logger.info(f"Successfully inserted {successful_inserts} out of {len(data)} records")
        return None

def insert_previsoes(df: pd.DataFrame) -> Optional[List[Dict[Any, Any]]]:
    """Inserts a DataFrame of predictions into the 'previsoes' table with error handling."""
    if df.empty:
        logger.warning("Empty DataFrame provided to insert_previsoes")
        return None
        
    supabase = get_supabase_client()
    
    # Convert DataFrame to records, handling NaN values
    df_clean = df.copy()
    df_clean = df_clean.where(pd.notnull(df_clean), None)  # Replace NaN with None
    
    # Ensure prediction_date is in the correct format
    if 'prediction_date' in df_clean.columns:
        df_clean['prediction_date'] = pd.to_datetime(df_clean['prediction_date']).dt.date
    
    data = df_clean.to_dict(orient='records')
    
    try:
        response = supabase.table('previsoes').insert(data).execute()
        logger.info(f"Successfully inserted {len(response.data)} records into previsoes table")
        return response.data
    except Exception as e:
        logger.error(f"Error inserting previsoes: {e}")
        # Try inserting records one by one to identify problematic records
        successful_inserts = 0
        for i, record in enumerate(data):
            try:
                supabase.table('previsoes').insert([record]).execute()
                successful_inserts += 1
            except Exception as record_error:
                logger.error(f"Error inserting prediction record {i}: {record_error}")
                logger.error(f"Problematic record: {record}")
        
        if successful_inserts > 0:
            logger.info(f"Successfully inserted {successful_inserts} out of {len(data)} predictions")
        return None

def fetch_historical_data(symbol: str, currency: str = None, start_date: str = None, end_date: str = None, limit: int = None) -> pd.DataFrame:
    """Fetches historical data for a given symbol from the 'cotacoes' table."""
    supabase = get_supabase_client()
    
    try:
        query = supabase.table('cotacoes').select('*').eq('symbol', symbol)
        
        if currency:
            query = query.eq('currency', currency)
        if start_date:
            query = query.gte('date', start_date)
        if end_date:
            query = query.lte('date', end_date)
        if limit:
            query = query.limit(limit)
            
        response = query.order('date', desc=False).execute()
        
        if response.data:
            df = pd.DataFrame(response.data)
            df['date'] = pd.to_datetime(df['date'])
            logger.info(f"Fetched {len(df)} historical records for {symbol}")
            return df
        else:
            logger.warning(f"No historical data found for {symbol}")
            return pd.DataFrame()
            
    except Exception as e:
        logger.error(f"Error fetching historical data for {symbol}: {e}")
        return pd.DataFrame()

def fetch_latest_predictions(symbol: str, model_name: str = None, limit: int = 10) -> pd.DataFrame:
    """Fetches latest predictions for a given symbol."""
    supabase = get_supabase_client()
    
    try:
        query = supabase.table('previsoes').select('*').eq('symbol', symbol)
        
        if model_name:
            query = query.eq('model_name', model_name)
            
        response = query.order('created_at', desc=True).limit(limit).execute()
        
        if response.data:
            df = pd.DataFrame(response.data)
            df['prediction_date'] = pd.to_datetime(df['prediction_date'])
            df['created_at'] = pd.to_datetime(df['created_at'])
            logger.info(f"Fetched {len(df)} prediction records for {symbol}")
            return df
        else:
            logger.warning(f"No predictions found for {symbol}")
            return pd.DataFrame()
            
    except Exception as e:
        logger.error(f"Error fetching predictions for {symbol}: {e}")
        return pd.DataFrame()

def get_available_symbols() -> List[str]:
    """Gets list of available symbols in the database."""
    supabase = get_supabase_client()
    
    try:
        response = supabase.table('cotacoes').select('symbol').execute()
        
        if response.data:
            symbols = list(set([record['symbol'] for record in response.data]))
            logger.info(f"Found {len(symbols)} unique symbols in database")
            return sorted(symbols)
        else:
            logger.warning("No symbols found in database")
            return []
            
    except Exception as e:
        logger.error(f"Error fetching available symbols: {e}")
        return []

if __name__ == "__main__":
    # Example Usage (requires .env to be set up)
    # from datetime import date
    # sample_cotacoes = pd.DataFrame([
    #     {
    #         "symbol": "BTC",
    #         "currency": "USD",
    #         "price": 30000.00,
    #         "volume": 1000000.00,
    #         "market_cap": 600000000000.00,
    #         "high_price": 30500.00,
    #         "low_price": 29500.00,
    #         "open_price": 29800.00,
    #         "close_price": 30000.00,
    #         "daily_change": 200.00,
    #         "daily_change_percent": 0.67,
    #         "date": date(2023, 1, 1)
    #     }
    # ])
    # insert_cotacoes(sample_cotacoes)

    # sample_previsoes = pd.DataFrame([
    #     {
    #         "symbol": "BTC",
    #         "model_name": "Prophet",
    #         "predicted_price": 30100.00,
    #         "confidence_interval_lower": 29900.00,
    #         "confidence_interval_upper": 30300.00,
    #         "prediction_date": date(2023, 1, 2)
    #     }
    # ])
    # insert_previsoes(sample_previsoes)

    # df = fetch_historical_data("BTC", "USD")
    # print(df.head())
    print("Database module ready.")


