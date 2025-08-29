import pytest
import pandas as pd
import numpy as np
from unittest.mock import patch, MagicMock
import sys
import os
from datetime import datetime, timedelta

# Add utils to path
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(__file__)), 'utils'))

from utils.models import ProphetModel, ARIMAModel, LSTMModel, calculate_metrics

class TestModelBase:
    """Base test class with common fixtures."""
    
    def setup_method(self):
        """Setup test fixtures."""
        # Create sample time series data
        dates = pd.date_range(start='2022-01-01', periods=100, freq='D')
        
        # Generate realistic price data with trend and noise
        trend = np.linspace(45000, 50000, 100)
        noise = np.random.normal(0, 1000, 100)
        prices = trend + noise
        
        self.sample_data = pd.DataFrame({
            'date': dates,
            'close_price': prices,
            'open_price': prices * 0.99,
            'high_price': prices * 1.02,
            'low_price': prices * 0.98,
            'volume': np.random.randint(1000000, 10000000, 100)
        })
        
        # Ensure positive prices
        self.sample_data['close_price'] = np.abs(self.sample_data['close_price'])
        
        self.train_size = 80
        self.test_size = 20
        self.prediction_days = 7

class TestProphetModel(TestModelBase):
    """Test cases for Prophet model."""
    
    def test_prophet_model_initialization(self):
        """Test Prophet model initialization."""
        model = ProphetModel()
        
        assert model.model is None
        assert model.model_type == "Prophet"
        assert model.changepoint_prior_scale == 0.05
        assert model.seasonality_mode == 'additive'
    
    def test_prophet_model_fit(self):
        """Test Prophet model training."""
        model = ProphetModel()
        
        # Prepare data for Prophet (requires 'ds' and 'y' columns)
        prophet_data = self.sample_data[['date', 'close_price']].copy()
        prophet_data.columns = ['ds', 'y']
        
        # Train model
        model.fit(prophet_data)
        
        # Verify model was trained
        assert model.model is not None
        assert hasattr(model.model, 'predict')
    
    def test_prophet_model_predict(self):
        """Test Prophet model prediction."""
        model = ProphetModel()
        
        # Prepare and train
        prophet_data = self.sample_data[['date', 'close_price']].copy()
        prophet_data.columns = ['ds', 'y']
        model.fit(prophet_data)
        
        # Make predictions
        predictions = model.predict(self.prediction_days)
        
        # Verify predictions
        assert isinstance(predictions, pd.DataFrame)
        assert len(predictions) == self.prediction_days
        assert 'predicted_price' in predictions.columns
        assert 'confidence_interval_lower' in predictions.columns
        assert 'confidence_interval_upper' in predictions.columns
        assert predictions['predicted_price'].notna().all()

class TestARIMAModel(TestModelBase):
    """Test cases for ARIMA model."""
    
    def test_arima_model_initialization(self):
        """Test ARIMA model initialization."""
        model = ARIMAModel()
        
        assert model.model is None
        assert model.model_type == "ARIMA"
        assert model.order == (5, 1, 0)
    
    def test_arima_model_fit(self):
        """Test ARIMA model training."""
        model = ARIMAModel()
        
        # Train model
        model.fit(self.sample_data)
        
        # Verify model was trained
        assert model.model is not None
        assert hasattr(model.model, 'forecast')
    
    def test_arima_model_predict(self):
        """Test ARIMA model prediction."""
        model = ARIMAModel()
        
        # Train and predict
        model.fit(self.sample_data)
        predictions = model.predict(self.prediction_days)
        
        # Verify predictions
        assert isinstance(predictions, pd.DataFrame)
        assert len(predictions) == self.prediction_days
        assert 'predicted_price' in predictions.columns
        assert predictions['predicted_price'].notna().all()

class TestLSTMModel(TestModelBase):
    """Test cases for LSTM model."""
    
    def test_lstm_model_initialization(self):
        """Test LSTM model initialization."""
        model = LSTMModel()
        
        assert model.model is None
        assert model.model_type == "LSTM"
        assert model.look_back == 60
        assert model.epochs == 50
        assert model.batch_size == 32

class TestMetricsCalculation:
    """Test cases for metrics calculation functions."""
    
    def setup_method(self):
        """Setup test data for metrics."""
        self.y_true = np.array([100, 105, 98, 102, 110])
        self.y_pred = np.array([98, 107, 96, 104, 108])
    
    def test_calculate_metrics_function(self):
        """Test calculate_metrics function."""
        metrics = calculate_metrics(self.y_true, self.y_pred)
        
        # Verify all metrics are calculated
        assert isinstance(metrics, dict)
        assert 'mae' in metrics
        assert 'rmse' in metrics
        assert 'mape' in metrics
        assert 'directional_accuracy' in metrics
        
        # Verify metric values are reasonable
        assert metrics['mae'] >= 0
        assert metrics['rmse'] >= 0
        assert 0 <= metrics['mape'] <= 100
        assert 0 <= metrics['directional_accuracy'] <= 100

if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v"])

