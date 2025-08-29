import requests
import pandas as pd
from datetime import datetime, timedelta
import os
import time
import json
import logging
from typing import Optional
from dotenv import load_dotenv

load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

COINGECKO_API_KEY = os.getenv("COINGECKO_API_KEY")
EXCHANGERATE_API_KEY = os.getenv("EXCHANGERATE_API_KEY")

# Rate limiting and retry configuration
MAX_RETRIES = 3
RETRY_DELAY = 1  # seconds
RATE_LIMIT_DELAY = 1  # seconds between API calls

def make_request_with_retry(url: str, params: dict, max_retries: int = MAX_RETRIES) -> Optional[dict]:
    """Makes HTTP request with retry logic and rate limiting."""
    for attempt in range(max_retries):
        try:
            time.sleep(RATE_LIMIT_DELAY)  # Rate limiting
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.warning(f"Attempt {attempt + 1} failed: {e}")
            if attempt < max_retries - 1:
                time.sleep(RETRY_DELAY * (2 ** attempt))  # Exponential backoff
            else:
                logger.error(f"All {max_retries} attempts failed for {url}")
                return None

def save_raw_data(data: dict, filename: str):
    """Saves raw API data to file for caching."""
    os.makedirs("data/raw", exist_ok=True)
    filepath = f"data/raw/{filename}"
    with open(filepath, 'w') as f:
        json.dump(data, f)
    logger.info(f"Raw data saved to {filepath}")

def load_cached_data(filename: str, max_age_hours: int = 1) -> Optional[dict]:
    """Loads cached data if it exists and is not too old."""
    filepath = f"data/raw/{filename}"
    if os.path.exists(filepath):
        file_age = time.time() - os.path.getmtime(filepath)
        if file_age < max_age_hours * 3600:
            with open(filepath, 'r') as f:
                logger.info(f"Using cached data from {filepath}")
                return json.load(f)
    return None

def fetch_coingecko_data(coin_id: str, days: int = 365, use_cache: bool = True) -> pd.DataFrame:
    """Fetches historical cryptocurrency data from CoinGecko API."""
    cache_filename = f"{coin_id}_{days}days.json"
    
    # Try to load from cache first
    if use_cache:
        cached_data = load_cached_data(cache_filename)
        if cached_data:
            data = cached_data
        else:
            url = f"https://api.coingecko.com/api/v3/coins/{coin_id}/market_chart"
            params = {
                "vs_currency": "usd",
                "days": days,
                "interval": "daily"
            }
            if COINGECKO_API_KEY:
                params["x_cg_demo_api_key"] = COINGECKO_API_KEY
            
            data = make_request_with_retry(url, params)
            if data:
                save_raw_data(data, cache_filename)
    else:
        url = f"https://api.coingecko.com/api/v3/coins/{coin_id}/market_chart"
        params = {
            "vs_currency": "usd",
            "days": days,
            "interval": "daily"
        }
        if COINGECKO_API_KEY:
            params["x_cg_demo_api_key"] = COINGECKO_API_KEY
        
        data = make_request_with_retry(url, params)
        if data:
            save_raw_data(data, cache_filename)

    if not data:
        logger.error(f"Failed to fetch data for {coin_id}")
        return pd.DataFrame()

    try:
        prices = pd.DataFrame(data['prices'], columns=['timestamp', 'price'])
        prices['date'] = pd.to_datetime(prices['timestamp'], unit='ms').dt.date
        prices = prices.set_index('date')

        market_caps = pd.DataFrame(data['market_caps'], columns=['timestamp', 'market_cap'])
        market_caps['date'] = pd.to_datetime(market_caps['timestamp'], unit='ms').dt.date
        market_caps = market_caps.set_index('date')

        total_volumes = pd.DataFrame(data['total_volumes'], columns=['timestamp', 'total_volume'])
        total_volumes['date'] = pd.to_datetime(total_volumes['timestamp'], unit='ms').dt.date
        total_volumes = total_volumes.set_index('date')

        df = pd.concat([prices, market_caps, total_volumes], axis=1)
        df.index = pd.to_datetime(df.index)
        df = df.rename(columns={'price': 'close_price', 'total_volume': 'volume'})
        df['symbol'] = coin_id
        df['currency'] = 'USD'
        df['open_price'] = df['close_price']  # Simplified for daily interval
        df['high_price'] = df['close_price']  # Simplified for daily interval
        df['low_price'] = df['close_price']   # Simplified for daily interval
        df['daily_change'] = df['close_price'].diff()
        df['daily_change_percent'] = df['close_price'].pct_change() * 100

        result_df = df.reset_index().rename(columns={'index': 'date'})[
            ['symbol', 'currency', 'close_price', 'volume', 'market_cap', 
             'high_price', 'low_price', 'open_price', 'daily_change', 
             'daily_change_percent', 'date']
        ]
        
        # Save processed data
        os.makedirs("data/processed", exist_ok=True)
        processed_filename = f"data/processed/{coin_id}_{days}days.csv"
        result_df.to_csv(processed_filename, index=False)
        logger.info(f"Processed data saved to {processed_filename}")
        
        return result_df
        
    except KeyError as e:
        logger.error(f"Error processing CoinGecko data for {coin_id}: Missing key {e}")
        return pd.DataFrame()
    except Exception as e:
        logger.error(f"Unexpected error processing CoinGecko data for {coin_id}: {e}")
        return pd.DataFrame()

def fetch_exchangerate_data(base_currency: str, target_currency: str, start_date: datetime, end_date: datetime, use_cache: bool = True) -> pd.DataFrame:
    """Fetches historical FIAT currency data from ExchangeRate-API."""
    cache_filename = f"{base_currency}_{target_currency}_{start_date.strftime('%Y%m%d')}_{end_date.strftime('%Y%m%d')}.json"
    
    # Try to load from cache first
    if use_cache:
        cached_data = load_cached_data(cache_filename)
        if cached_data:
            data = cached_data
        else:
            url = f"https://api.exchangerate.host/timeseries"
            params = {
                "base": base_currency,
                "symbols": target_currency,
                "start_date": start_date.strftime('%Y-%m-%d'),
                "end_date": end_date.strftime('%Y-%m-%d')
            }
            if EXCHANGERATE_API_KEY:
                params["access_key"] = EXCHANGERATE_API_KEY
            
            data = make_request_with_retry(url, params)
            if data:
                save_raw_data(data, cache_filename)
    else:
        url = f"https://api.exchangerate.host/timeseries"
        params = {
            "base": base_currency,
            "symbols": target_currency,
            "start_date": start_date.strftime('%Y-%m-%d'),
            "end_date": end_date.strftime('%Y-%m-%d')
        }
        if EXCHANGERATE_API_KEY:
            params["access_key"] = EXCHANGERATE_API_KEY
        
        data = make_request_with_retry(url, params)
        if data:
            save_raw_data(data, cache_filename)

    if not data or 'rates' not in data or not data['rates']:
        logger.error(f"No rates found for {base_currency}/{target_currency} between {start_date} and {end_date}")
        return pd.DataFrame()

    try:
        df = pd.DataFrame.from_dict(data['rates'], orient='index')
        df.index = pd.to_datetime(df.index)
        df = df.rename(columns={target_currency: 'close_price'})
        df['symbol'] = f"{base_currency}/{target_currency}"
        df['currency'] = target_currency
        df['volume'] = None  # Not available from this API
        df['market_cap'] = None  # Not available from this API
        df['open_price'] = df['close_price']  # Simplified
        df['high_price'] = df['close_price']  # Simplified
        df['low_price'] = df['close_price']   # Simplified
        df['daily_change'] = df['close_price'].diff()
        df['daily_change_percent'] = df['close_price'].pct_change() * 100

        result_df = df.reset_index().rename(columns={'index': 'date'})[
            ['symbol', 'currency', 'close_price', 'volume', 'market_cap', 
             'high_price', 'low_price', 'open_price', 'daily_change', 
             'daily_change_percent', 'date']
        ]
        
        # Save processed data
        os.makedirs("data/processed", exist_ok=True)
        processed_filename = f"data/processed/{base_currency}_{target_currency}_{start_date.strftime('%Y%m%d')}_{end_date.strftime('%Y%m%d')}.csv"
        result_df.to_csv(processed_filename, index=False)
        logger.info(f"Processed data saved to {processed_filename}")
        
        return result_df
        
    except KeyError as e:
        logger.error(f"Error processing ExchangeRate-API data for {base_currency}/{target_currency}: Missing key {e}")
        return pd.DataFrame()
    except Exception as e:
        logger.error(f"Unexpected error processing ExchangeRate-API data for {base_currency}/{target_currency}: {e}")
        return pd.DataFrame()

if __name__ == "__main__":
    # Example Usage
    print("Fetching Bitcoin data...")
    btc_data = fetch_coingecko_data("bitcoin", days=7)
    print(btc_data.head())

    print("\nFetching Ethereum data...")
    eth_data = fetch_coingecko_data("ethereum", days=7)
    print(eth_data.head())

    print("\nFetching USD/BRL data...")
    end_date = datetime.now()
    start_date = end_date - timedelta(days=7)
    usd_brl_data = fetch_exchangerate_data("USD", "BRL", start_date, end_date)
    print(usd_brl_data.head())

    print("\nFetching EUR/USD data...")
    eur_usd_data = fetch_exchangerate_data("EUR", "USD", start_date, end_date)
    print(eur_usd_data.head())


