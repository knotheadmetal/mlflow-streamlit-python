#!/usr/bin/env python3
"""
Model Training Script
Trains Prophet, ARIMA, and LSTM models on historical data and saves them with MLflow tracking.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
import numpy as np
import mlflow
import mlflow.keras
import mlflow.sklearn
from datetime import datetime, timedelta
import logging
from typing import Dict, Any

from utils.models import ProphetModel, ARIMAModel, LSTMModel
from utils.database import fetch_historical_data, get_available_symbols, insert_previsoes
from utils.data_fetcher import fetch_coingecko_data

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('model_training.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Configuration
PREDICTION_HORIZON = 7  # Days to predict
MIN_DATA_POINTS = 100   # Minimum data points required for training
TEST_SYMBOLS = ['bitcoin', 'ethereum']  # Symbols to use for testing

def setup_mlflow():
    """Setup MLflow tracking."""
    mlflow.set_tracking_uri("sqlite:///mlflow.db")
    experiment_name = "Cryptocurrency_Price_Prediction"
    
    try:
        experiment_id = mlflow.create_experiment(experiment_name)
    except mlflow.exceptions.MlflowException:
        experiment_id = mlflow.get_experiment_by_name(experiment_name).experiment_id
    
    mlflow.set_experiment(experiment_name)
    logger.info(f"MLflow experiment set: {experiment_name} (ID: {experiment_id})")

def prepare_training_data(symbol: str, min_points: int = MIN_DATA_POINTS) -> pd.DataFrame:
    """Prepare training data for a given symbol."""
    logger.info(f"Preparing training data for {symbol}")
    
    # Try to get data from database first
    df = fetch_historical_data(symbol, limit=365)
    
    if df.empty or len(df) < min_points:
        logger.info(f"Insufficient database data for {symbol}, fetching from API...")
        # Fetch from API
        df = fetch_coingecko_data(symbol, days=365, use_cache=True)
        
        if df.empty or len(df) < min_points:
            logger.warning(f"Insufficient data for {symbol}: {len(df)} points (need {min_points})")
            return pd.DataFrame()
    
    # Prepare data
    df['date'] = pd.to_datetime(df['date'])
    df = df.set_index('date').sort_index()
    
    # Remove any duplicate dates
    df = df[~df.index.duplicated(keep='first')]
    
    logger.info(f"Prepared {len(df)} data points for {symbol}")
    return df

def train_prophet_model(data: pd.DataFrame, symbol: str) -> Dict[str, Any]:
    """Train Prophet model and return metrics."""
    logger.info(f"Training Prophet model for {symbol}")
    
    with mlflow.start_run(run_name=f"Prophet_{symbol}"):
        try:
            # Split data for evaluation
            train_size = int(len(data) * 0.8)
            train_data = data.iloc[:train_size]
            test_data = data.iloc[train_size:]
            
            # Train model
            model = ProphetModel()
            model.train(train_data)
            
            # Make predictions on test set
            test_horizon = len(test_data)
            if test_horizon > 0:
                predictions = model.predict(test_horizon)
                
                # Evaluate
                y_true = test_data['close_price'].values
                y_pred = predictions['predicted_price'].values[:len(y_true)]
                
                metrics = model.evaluate(pd.Series(y_true), pd.Series(y_pred))
            else:
                metrics = {"mae": np.nan, "rmse": np.nan, "mape": np.nan, "directional_accuracy": np.nan}
            
            # Log parameters and metrics
            mlflow.log_param("model_type", "Prophet")
            mlflow.log_param("symbol", symbol)
            mlflow.log_param("train_size", len(train_data))
            mlflow.log_param("test_size", len(test_data))
            
            for metric_name, metric_value in metrics.items():
                mlflow.log_metric(metric_name, metric_value)
            
            # Save model
            model_path = f"models/prophet_{symbol}.pkl"
            os.makedirs("models", exist_ok=True)
            model.save_model(model_path)
            
            # Log model artifact
            mlflow.log_artifact(model_path)
            
            # Generate future predictions
            future_predictions = model.predict(PREDICTION_HORIZON)
            future_predictions['symbol'] = symbol
            future_predictions['model_name'] = 'Prophet'
            future_predictions = future_predictions.rename(columns={'date': 'prediction_date'})
            
            # Save predictions to database
            insert_previsoes(future_predictions)
            
            logger.info(f"Prophet model training completed for {symbol}")
            return metrics
            
        except Exception as e:
            logger.error(f"Error training Prophet model for {symbol}: {e}")
            mlflow.log_param("error", str(e))
            return {"mae": np.nan, "rmse": np.nan, "mape": np.nan, "directional_accuracy": np.nan}

def train_arima_model(data: pd.DataFrame, symbol: str) -> Dict[str, Any]:
    """Train ARIMA model and return metrics."""
    logger.info(f"Training ARIMA model for {symbol}")
    
    with mlflow.start_run(run_name=f"ARIMA_{symbol}"):
        try:
            # Split data for evaluation
            train_size = int(len(data) * 0.8)
            train_data = data.iloc[:train_size]
            test_data = data.iloc[train_size:]
            
            # Train model
            model = ARIMAModel(order=(5, 1, 0))
            model.train(train_data)
            
            # Make predictions on test set
            test_horizon = len(test_data)
            if test_horizon > 0:
                predictions = model.predict(test_horizon)
                
                # Evaluate
                y_true = test_data['close_price'].values
                y_pred = predictions['predicted_price'].values[:len(y_true)]
                
                metrics = model.evaluate(pd.Series(y_true), pd.Series(y_pred))
            else:
                metrics = {"mae": np.nan, "rmse": np.nan, "mape": np.nan, "directional_accuracy": np.nan}
            
            # Log parameters and metrics
            mlflow.log_param("model_type", "ARIMA")
            mlflow.log_param("symbol", symbol)
            mlflow.log_param("order", str(model.order))
            mlflow.log_param("train_size", len(train_data))
            mlflow.log_param("test_size", len(test_data))
            mlflow.log_param("aic", model.model_fit.aic if model.model_fit else np.nan)
            
            for metric_name, metric_value in metrics.items():
                mlflow.log_metric(metric_name, metric_value)
            
            # Save model
            model_path = f"models/arima_{symbol}.pkl"
            os.makedirs("models", exist_ok=True)
            model.save_model(model_path)
            
            # Log model artifact
            mlflow.log_artifact(model_path)
            
            # Generate future predictions
            future_predictions = model.predict(PREDICTION_HORIZON)
            future_predictions['symbol'] = symbol
            future_predictions['model_name'] = 'ARIMA'
            future_predictions = future_predictions.rename(columns={'date': 'prediction_date'})
            
            # Save predictions to database
            insert_previsoes(future_predictions)
            
            logger.info(f"ARIMA model training completed for {symbol}")
            return metrics
            
        except Exception as e:
            logger.error(f"Error training ARIMA model for {symbol}: {e}")
            mlflow.log_param("error", str(e))
            return {"mae": np.nan, "rmse": np.nan, "mape": np.nan, "directional_accuracy": np.nan}

def train_lstm_model(data: pd.DataFrame, symbol: str) -> Dict[str, Any]:
    """Train LSTM model and return metrics."""
    logger.info(f"Training LSTM model for {symbol}")
    
    with mlflow.start_run(run_name=f"LSTM_{symbol}"):
        try:
            # Split data for evaluation
            train_size = int(len(data) * 0.8)
            train_data = data.iloc[:train_size]
            test_data = data.iloc[train_size:]
            
            # Train model
            model = LSTMModel(look_back=60, epochs=50, batch_size=32)
            model.train(train_data)
            
            # Make predictions on test set
            test_horizon = len(test_data)
            if test_horizon > 0:
                predictions = model.predict(test_horizon)
                
                # Evaluate
                y_true = test_data['close_price'].values
                y_pred = predictions['predicted_price'].values[:len(y_true)]
                
                metrics = model.evaluate(pd.Series(y_true), pd.Series(y_pred))
            else:
                metrics = {"mae": np.nan, "rmse": np.nan, "mape": np.nan, "directional_accuracy": np.nan}
            
            # Log parameters and metrics
            mlflow.log_param("model_type", "LSTM")
            mlflow.log_param("symbol", symbol)
            mlflow.log_param("look_back", model.look_back)
            mlflow.log_param("epochs", model.epochs)
            mlflow.log_param("batch_size", model.batch_size)
            mlflow.log_param("train_size", len(train_data))
            mlflow.log_param("test_size", len(test_data))
            
            for metric_name, metric_value in metrics.items():
                mlflow.log_metric(metric_name, metric_value)
            
            # Save model
            model_path = f"models/lstm_{symbol}.h5"
            os.makedirs("models", exist_ok=True)
            model.save_model(model_path)
            
            # Log model artifact
            mlflow.log_artifact(model_path)
            mlflow.log_artifact(model_path.replace('.h5', '_data.pkl'))
            
            # Generate future predictions
            future_predictions = model.predict(PREDICTION_HORIZON)
            future_predictions['symbol'] = symbol
            future_predictions['model_name'] = 'LSTM'
            future_predictions = future_predictions.rename(columns={'date': 'prediction_date'})
            
            # Save predictions to database
            insert_previsoes(future_predictions)
            
            logger.info(f"LSTM model training completed for {symbol}")
            return metrics
            
        except Exception as e:
            logger.error(f"Error training LSTM model for {symbol}: {e}")
            mlflow.log_param("error", str(e))
            return {"mae": np.nan, "rmse": np.nan, "mape": np.nan, "directional_accuracy": np.nan}

def train_all_models(symbol: str) -> Dict[str, Dict[str, Any]]:
    """Train all models for a given symbol."""
    logger.info(f"Starting model training for {symbol}")
    
    # Prepare data
    data = prepare_training_data(symbol)
    if data.empty:
        logger.error(f"No data available for {symbol}")
        return {}
    
    results = {}
    
    # Train Prophet
    try:
        results['Prophet'] = train_prophet_model(data, symbol)
    except Exception as e:
        logger.error(f"Failed to train Prophet for {symbol}: {e}")
        results['Prophet'] = {"mae": np.nan, "rmse": np.nan, "mape": np.nan, "directional_accuracy": np.nan}
    
    # Train ARIMA
    try:
        results['ARIMA'] = train_arima_model(data, symbol)
    except Exception as e:
        logger.error(f"Failed to train ARIMA for {symbol}: {e}")
        results['ARIMA'] = {"mae": np.nan, "rmse": np.nan, "mape": np.nan, "directional_accuracy": np.nan}
    
    # Train LSTM
    try:
        results['LSTM'] = train_lstm_model(data, symbol)
    except Exception as e:
        logger.error(f"Failed to train LSTM for {symbol}: {e}")
        results['LSTM'] = {"mae": np.nan, "rmse": np.nan, "mape": np.nan, "directional_accuracy": np.nan}
    
    return results

def main():
    """Main function to run model training."""
    logger.info("Starting model training process...")
    
    # Setup MLflow
    setup_mlflow()
    
    # Get symbols to train on
    symbols = TEST_SYMBOLS  # Use test symbols for now
    
    all_results = {}
    
    for symbol in symbols:
        logger.info(f"Processing symbol: {symbol}")
        try:
            results = train_all_models(symbol)
            all_results[symbol] = results
            
            # Log summary
            logger.info(f"Results for {symbol}:")
            for model_name, metrics in results.items():
                logger.info(f"  {model_name}: MAE={metrics.get('mae', 'N/A'):.4f}, RMSE={metrics.get('rmse', 'N/A'):.4f}")
                
        except Exception as e:
            logger.error(f"Error processing {symbol}: {e}")
            continue
    
    logger.info("Model training process completed")
    
    # Print summary
    print("\n" + "="*50)
    print("TRAINING SUMMARY")
    print("="*50)
    
    for symbol, results in all_results.items():
        print(f"\n{symbol.upper()}:")
        for model_name, metrics in results.items():
            mae = metrics.get('mae', np.nan)
            rmse = metrics.get('rmse', np.nan)
            mape = metrics.get('mape', np.nan)
            da = metrics.get('directional_accuracy', np.nan)
            
            print(f"  {model_name:>7}: MAE={mae:>8.4f} | RMSE={rmse:>8.4f} | MAPE={mape:>6.2f}% | DA={da:>6.2f}%")

if __name__ == "__main__":
    main()

