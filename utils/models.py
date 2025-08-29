import pandas as pd
import numpy as np
from prophet import Prophet
from statsmodels.tsa.arima.model import ARIMA
from sklearn.preprocessing import MinMaxScaler
from sklearn.metrics import mean_absolute_error, mean_squared_error
import tensorflow as tf
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import LSTM, Dense, Dropout
from tensorflow.keras.callbacks import EarlyStopping
import mlflow
import mlflow.keras
import mlflow.sklearn
import pickle
import logging
from typing import Dict, Any, Tuple
import warnings
warnings.filterwarnings('ignore')

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class BaseModel:
    def __init__(self, model_name: str):
        self.model_name = model_name
        self.model = None
        self.is_trained = False

    def train(self, data: pd.DataFrame) -> None:
        """Train the model with the provided data."""
        raise NotImplementedError

    def predict(self, horizon: int, data: pd.DataFrame = None) -> pd.DataFrame:
        """Make predictions for the specified horizon."""
        raise NotImplementedError

    def evaluate(self, y_true: pd.Series, y_pred: pd.Series) -> Dict[str, float]:
        """Evaluate model performance with various metrics."""
        # Handle NaN values
        mask = ~(pd.isna(y_true) | pd.isna(y_pred))
        y_true_clean = y_true[mask]
        y_pred_clean = y_pred[mask]
        
        if len(y_true_clean) == 0:
            logger.warning("No valid data points for evaluation")
            return {"mae": np.nan, "rmse": np.nan, "mape": np.nan, "directional_accuracy": np.nan}
        
        mae = mean_absolute_error(y_true_clean, y_pred_clean)
        rmse = np.sqrt(mean_squared_error(y_true_clean, y_pred_clean))
        
        # MAPE calculation with handling for zero values
        mape_values = np.abs((y_true_clean - y_pred_clean) / y_true_clean)
        mape_values = mape_values[np.isfinite(mape_values)]  # Remove inf values
        mape = np.mean(mape_values) * 100 if len(mape_values) > 0 else np.nan

        # Directional Accuracy
        if len(y_true_clean) > 1:
            y_true_diff = np.diff(y_true_clean)
            y_pred_diff = np.diff(y_pred_clean)
            directional_accuracy = np.mean(np.sign(y_true_diff) == np.sign(y_pred_diff)) * 100
        else:
            directional_accuracy = np.nan

        return {
            "mae": mae, 
            "rmse": rmse, 
            "mape": mape, 
            "directional_accuracy": directional_accuracy
        }

    def save_model(self, filepath: str) -> None:
        """Save the trained model to file."""
        raise NotImplementedError

    def load_model(self, filepath: str) -> None:
        """Load a trained model from file."""
        raise NotImplementedError

class ProphetModel(BaseModel):
    def __init__(self):
        super().__init__("Prophet")
        self.model = Prophet(
            daily_seasonality=True, 
            weekly_seasonality=True, 
            yearly_seasonality=True,
            changepoint_prior_scale=0.05,
            seasonality_prior_scale=10.0,
            interval_width=0.95
        )

    def train(self, data: pd.DataFrame) -> None:
        """Train Prophet model with the provided data."""
        try:
            # Prepare data for Prophet
            df_prophet = data.reset_index()
            if 'date' not in df_prophet.columns:
                df_prophet = df_prophet.reset_index()
            
            df_prophet = df_prophet.rename(columns={'date': 'ds', 'close_price': 'y'})[['ds', 'y']]
            df_prophet = df_prophet.dropna()
            
            if len(df_prophet) < 2:
                raise ValueError("Insufficient data for training Prophet model")
            
            logger.info(f"Training Prophet model with {len(df_prophet)} data points")
            self.model.fit(df_prophet)
            self.is_trained = True
            logger.info("Prophet model training completed")
            
        except Exception as e:
            logger.error(f"Error training Prophet model: {e}")
            raise

    def predict(self, horizon: int, data: pd.DataFrame = None) -> pd.DataFrame:
        """Make predictions using Prophet model."""
        if not self.is_trained:
            raise ValueError("Model must be trained before making predictions")
        
        try:
            future = self.model.make_future_dataframe(periods=horizon)
            forecast = self.model.predict(future)
            
            # Return only future predictions
            predictions = forecast[['ds', 'yhat', 'yhat_lower', 'yhat_upper']].tail(horizon).copy()
            predictions = predictions.rename(columns={
                'ds': 'date', 
                'yhat': 'predicted_price', 
                'yhat_lower': 'confidence_interval_lower', 
                'yhat_upper': 'confidence_interval_upper'
            })
            
            logger.info(f"Generated {len(predictions)} Prophet predictions")
            return predictions
            
        except Exception as e:
            logger.error(f"Error making Prophet predictions: {e}")
            raise

    def save_model(self, filepath: str) -> None:
        """Save Prophet model to file."""
        with open(filepath, 'wb') as f:
            pickle.dump(self.model, f)
        logger.info(f"Prophet model saved to {filepath}")

    def load_model(self, filepath: str) -> None:
        """Load Prophet model from file."""
        with open(filepath, 'rb') as f:
            self.model = pickle.load(f)
        self.is_trained = True
        logger.info(f"Prophet model loaded from {filepath}")

class ARIMAModel(BaseModel):
    def __init__(self, order: Tuple[int, int, int] = (5, 1, 0)):
        super().__init__("ARIMA")
        self.order = order
        self.model_fit = None
        self.training_data = None

    def train(self, data: pd.DataFrame) -> None:
        """Train ARIMA model with the provided data."""
        try:
            # Prepare data for ARIMA
            if 'close_price' not in data.columns:
                raise ValueError("Data must contain 'close_price' column")
            
            price_series = data['close_price'].dropna()
            
            if len(price_series) < max(self.order) + 10:
                raise ValueError("Insufficient data for training ARIMA model")
            
            logger.info(f"Training ARIMA{self.order} model with {len(price_series)} data points")
            
            self.model = ARIMA(price_series, order=self.order)
            self.model_fit = self.model.fit()
            self.training_data = price_series
            self.is_trained = True
            
            logger.info("ARIMA model training completed")
            logger.info(f"AIC: {self.model_fit.aic:.2f}")
            
        except Exception as e:
            logger.error(f"Error training ARIMA model: {e}")
            raise

    def predict(self, horizon: int, data: pd.DataFrame = None) -> pd.DataFrame:
        """Make predictions using ARIMA model."""
        if not self.is_trained:
            raise ValueError("Model must be trained before making predictions")
        
        try:
            # Get forecast
            forecast_result = self.model_fit.get_forecast(steps=horizon)
            forecast = forecast_result.predicted_mean
            conf_int = forecast_result.conf_int()
            
            # Create date range for predictions
            last_date = self.training_data.index[-1] if hasattr(self.training_data.index[-1], 'date') else pd.Timestamp.now()
            if not isinstance(last_date, pd.Timestamp):
                last_date = pd.Timestamp(last_date)
            
            dates = pd.date_range(start=last_date + pd.Timedelta(days=1), periods=horizon, freq='D')
            
            predictions = pd.DataFrame({
                "date": dates,
                "predicted_price": forecast.values,
                "confidence_interval_lower": conf_int.iloc[:, 0].values,
                "confidence_interval_upper": conf_int.iloc[:, 1].values
            })
            
            logger.info(f"Generated {len(predictions)} ARIMA predictions")
            return predictions
            
        except Exception as e:
            logger.error(f"Error making ARIMA predictions: {e}")
            raise

    def save_model(self, filepath: str) -> None:
        """Save ARIMA model to file."""
        model_data = {
            'model_fit': self.model_fit,
            'order': self.order,
            'training_data': self.training_data
        }
        with open(filepath, 'wb') as f:
            pickle.dump(model_data, f)
        logger.info(f"ARIMA model saved to {filepath}")

    def load_model(self, filepath: str) -> None:
        """Load ARIMA model from file."""
        with open(filepath, 'rb') as f:
            model_data = pickle.load(f)
        
        self.model_fit = model_data['model_fit']
        self.order = model_data['order']
        self.training_data = model_data['training_data']
        self.is_trained = True
        logger.info(f"ARIMA model loaded from {filepath}")

class LSTMModel(BaseModel):
    def __init__(self, look_back: int = 60, epochs: int = 50, batch_size: int = 32):
        super().__init__("LSTM")
        self.scaler = MinMaxScaler(feature_range=(0, 1))
        self.look_back = look_back
        self.epochs = epochs
        self.batch_size = batch_size
        self.training_data = None

    def create_dataset(self, dataset: np.ndarray, look_back: int = 1) -> Tuple[np.ndarray, np.ndarray]:
        """Create dataset for LSTM training."""
        dataX, dataY = [], []
        for i in range(len(dataset) - look_back - 1):
            a = dataset[i:(i + look_back), 0]
            dataX.append(a)
            dataY.append(dataset[i + look_back, 0])
        return np.array(dataX), np.array(dataY)

    def train(self, data: pd.DataFrame) -> None:
        """Train LSTM model with the provided data."""
        try:
            # Prepare data for LSTM
            if 'close_price' not in data.columns:
                raise ValueError("Data must contain 'close_price' column")
            
            price_data = data['close_price'].dropna().values.reshape(-1, 1)
            
            if len(price_data) < self.look_back + 20:
                raise ValueError(f"Insufficient data for training LSTM model. Need at least {self.look_back + 20} data points")
            
            logger.info(f"Training LSTM model with {len(price_data)} data points")
            
            # Scale the data
            scaled_data = self.scaler.fit_transform(price_data)
            self.training_data = scaled_data
            
            # Split into train and validation sets
            train_size = int(len(scaled_data) * 0.80)
            train_data = scaled_data[0:train_size, :]
            
            # Create training dataset
            X_train, y_train = self.create_dataset(train_data, self.look_back)
            X_train = np.reshape(X_train, (X_train.shape[0], X_train.shape[1], 1))
            
            # Build LSTM model
            self.model = Sequential([
                LSTM(50, return_sequences=True, input_shape=(self.look_back, 1)),
                Dropout(0.2),
                LSTM(50, return_sequences=False),
                Dropout(0.2),
                Dense(25),
                Dense(1)
            ])
            
            self.model.compile(optimizer='adam', loss='mean_squared_error')
            
            # Early stopping
            early_stopping = EarlyStopping(monitor='loss', patience=10, restore_best_weights=True)
            
            # Train the model
            history = self.model.fit(
                X_train, y_train, 
                epochs=self.epochs, 
                batch_size=self.batch_size, 
                verbose=0,
                callbacks=[early_stopping]
            )
            
            self.is_trained = True
            logger.info("LSTM model training completed")
            logger.info(f"Final loss: {history.history['loss'][-1]:.6f}")
            
        except Exception as e:
            logger.error(f"Error training LSTM model: {e}")
            raise

    def predict(self, horizon: int, data: pd.DataFrame = None) -> pd.DataFrame:
        """Make predictions using LSTM model."""
        if not self.is_trained:
            raise ValueError("Model must be trained before making predictions")
        
        try:
            # Get the last 'look_back' values from training data
            last_data_point = self.training_data[-self.look_back:]
            
            predictions = []
            current_batch = last_data_point.reshape(1, self.look_back, 1)

            for i in range(horizon):
                predicted_value = self.model.predict(current_batch, verbose=0)[0]
                predictions.append(predicted_value[0])
                
                # Update the batch for next prediction
                current_batch = np.append(current_batch[:, 1:, :], [[predicted_value]], axis=1)

            # Inverse transform predictions
            predictions_array = np.array(predictions).reshape(-1, 1)
            predictions_scaled = self.scaler.inverse_transform(predictions_array)
            
            # Create date range
            last_date = pd.Timestamp.now()  # This should ideally come from the data
            dates = pd.date_range(start=last_date + pd.Timedelta(days=1), periods=horizon, freq='D')

            predictions_df = pd.DataFrame({
                "date": dates,
                "predicted_price": predictions_scaled.flatten(),
                "confidence_interval_lower": np.nan,  # LSTM doesn't provide confidence intervals directly
                "confidence_interval_upper": np.nan
            })
            
            logger.info(f"Generated {len(predictions_df)} LSTM predictions")
            return predictions_df
            
        except Exception as e:
            logger.error(f"Error making LSTM predictions: {e}")
            raise

    def save_model(self, filepath: str) -> None:
        """Save LSTM model to file."""
        # Save the Keras model
        self.model.save(filepath)
        
        # Save additional data
        model_data = {
            'scaler': self.scaler,
            'look_back': self.look_back,
            'training_data': self.training_data
        }
        
        with open(filepath.replace('.h5', '_data.pkl'), 'wb') as f:
            pickle.dump(model_data, f)
        
        logger.info(f"LSTM model saved to {filepath}")

    def load_model(self, filepath: str) -> None:
        """Load LSTM model from file."""
        # Load the Keras model
        self.model = tf.keras.models.load_model(filepath)
        
        # Load additional data
        with open(filepath.replace('.h5', '_data.pkl'), 'rb') as f:
            model_data = pickle.load(f)
        
        self.scaler = model_data['scaler']
        self.look_back = model_data['look_back']
        self.training_data = model_data['training_data']
        self.is_trained = True
        
        logger.info(f"LSTM model loaded from {filepath}")


if __name__ == "__main__":
    # Example Usage
    # Generate some dummy data
    dates = pd.date_range(start='2023-01-01', periods=365, freq='D')
    prices = np.sin(np.linspace(0, 100, 365)) * 10 + 100 + np.random.randn(365) * 2
    dummy_data = pd.DataFrame({"close_price": prices}, index=dates)
    dummy_data.index.name = 'date'

    print("\nTesting Prophet Model...")
    prophet_model = ProphetModel()
    prophet_model.train(dummy_data)
    prophet_forecast = prophet_model.predict(horizon=7)
    print(prophet_forecast.head())

    print("\nTesting ARIMA Model...")
    arima_model = ARIMAModel()
    arima_model.train(dummy_data)
    arima_forecast = arima_model.predict(horizon=7)
    print(arima_forecast.head())

    print("\nTesting LSTM Model...")
    lstm_model = LSTMModel()
    lstm_model.train(dummy_data)
    lstm_forecast = lstm_model.predict(horizon=7)
    print(lstm_forecast.head())

    # Example Evaluation
    # Assuming you have actual future data (y_true) and model predictions (y_pred)
    # For demonstration, let's use a slice of dummy_data as y_true and forecast as y_pred
    # This is not a proper evaluation, just for showing the function call
    y_true_eval = dummy_data['close_price'].iloc[-7:]
    y_pred_eval_prophet = prophet_forecast['predicted_price'].values

    if len(y_true_eval) == len(y_pred_eval_prophet):
        metrics = prophet_model.evaluate(y_true_eval, y_pred_eval_prophet)
        print("\nProphet Evaluation (Dummy):", metrics)
    else:
        print("Cannot evaluate: Mismatch in true and predicted data lengths.")


