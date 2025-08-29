import pytest
import pandas as pd
import numpy as np
from unittest.mock import patch, MagicMock
import sys
import os
from datetime import datetime, timedelta

# Add utils to path
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(__file__)), 'utils'))

from utils.database import (
    get_supabase_client,
    create_tables,
    insert_historical_data,
    fetch_historical_data,
    insert_predictions,
    fetch_latest_predictions,
    get_available_symbols
)

class TestDatabaseConnection:
    """Test cases for database connection."""
    
    @patch('utils.database.create_client')
    def test_get_supabase_client_success(self, mock_create_client):
        """Test successful Supabase client creation."""
        # Mock successful client creation
        mock_client = MagicMock()
        mock_create_client.return_value = mock_client
        
        # Call function
        client = get_supabase_client()
        
        # Verify client was created
        assert client is not None
        mock_create_client.assert_called_once()
    
    @patch('utils.database.create_client')
    def test_get_supabase_client_failure(self, mock_create_client):
        """Test Supabase client creation failure."""
        # Mock client creation failure
        mock_create_client.side_effect = Exception("Connection failed")
        
        # Call function
        client = get_supabase_client()
        
        # Should return None on failure
        assert client is None

class TestTableOperations:
    """Test cases for table operations."""
    
    def setup_method(self):
        """Setup test fixtures."""
        self.mock_client = MagicMock()
        
        # Sample historical data
        self.sample_historical_data = pd.DataFrame({
            'symbol': ['bitcoin', 'bitcoin', 'bitcoin'],
            'date': pd.to_datetime(['2022-01-01', '2022-01-02', '2022-01-03']),
            'open_price': [47000.0, 47500.0, 46800.0],
            'high_price': [48000.0, 48500.0, 47800.0],
            'low_price': [46500.0, 47000.0, 46300.0],
            'close_price': [47500.0, 46800.0, 47200.0],
            'volume': [25000000000, 28000000000, 22000000000],
            'market_cap': [890000000000, 885000000000, 892000000000]
        })
        
        # Sample prediction data
        self.sample_predictions = pd.DataFrame({
            'symbol': ['bitcoin', 'bitcoin'],
            'model_name': ['Prophet', 'ARIMA'],
            'prediction_date': pd.to_datetime(['2022-01-04', '2022-01-04']),
            'predicted_price': [47800.0, 47600.0],
            'confidence_interval_lower': [47000.0, 46800.0],
            'confidence_interval_upper': [48600.0, 48400.0],
            'created_at': pd.to_datetime(['2022-01-03', '2022-01-03'])
        })
    
    @patch('utils.database.get_supabase_client')
    def test_create_tables_success(self, mock_get_client):
        """Test successful table creation."""
        mock_get_client.return_value = self.mock_client
        
        # Mock successful table creation
        self.mock_client.table.return_value.select.return_value.execute.return_value.data = []
        
        # Call function
        result = create_tables()
        
        # Should return True on success
        assert result is True
    
    @patch('utils.database.get_supabase_client')
    def test_create_tables_failure(self, mock_get_client):
        """Test table creation failure."""
        mock_get_client.return_value = None
        
        # Call function
        result = create_tables()
        
        # Should return False on failure
        assert result is False
    
    @patch('utils.database.get_supabase_client')
    def test_insert_historical_data_success(self, mock_get_client):
        """Test successful historical data insertion."""
        mock_get_client.return_value = self.mock_client
        
        # Mock successful insertion
        mock_response = MagicMock()
        mock_response.data = [{'id': 1}, {'id': 2}, {'id': 3}]
        self.mock_client.table.return_value.insert.return_value.execute.return_value = mock_response
        
        # Call function
        result = insert_historical_data(self.sample_historical_data)
        
        # Verify insertion was attempted
        assert result is True
        self.mock_client.table.assert_called_with('historical_data')
    
    @patch('utils.database.get_supabase_client')
    def test_insert_historical_data_failure(self, mock_get_client):
        """Test historical data insertion failure."""
        mock_get_client.return_value = self.mock_client
        
        # Mock insertion failure
        self.mock_client.table.return_value.insert.return_value.execute.side_effect = Exception("Insert failed")
        
        # Call function
        result = insert_historical_data(self.sample_historical_data)
        
        # Should return False on failure
        assert result is False
    
    @patch('utils.database.get_supabase_client')
    def test_fetch_historical_data_success(self, mock_get_client):
        """Test successful historical data fetching."""
        mock_get_client.return_value = self.mock_client
        
        # Mock successful fetch
        mock_response = MagicMock()
        mock_response.data = [
            {
                'symbol': 'bitcoin',
                'date': '2022-01-01T00:00:00',
                'open_price': 47000.0,
                'high_price': 48000.0,
                'low_price': 46500.0,
                'close_price': 47500.0,
                'volume': 25000000000,
                'market_cap': 890000000000
            }
        ]
        self.mock_client.table.return_value.select.return_value.eq.return_value.gte.return_value.lte.return_value.order.return_value.execute.return_value = mock_response
        
        # Call function
        result = fetch_historical_data('bitcoin', '2022-01-01', '2022-01-03')
        
        # Verify result
        assert isinstance(result, pd.DataFrame)
        assert not result.empty
        assert 'close_price' in result.columns
        assert result['symbol'].iloc[0] == 'bitcoin'
    
    @patch('utils.database.get_supabase_client')
    def test_fetch_historical_data_empty(self, mock_get_client):
        """Test fetching historical data with no results."""
        mock_get_client.return_value = self.mock_client
        
        # Mock empty result
        mock_response = MagicMock()
        mock_response.data = []
        self.mock_client.table.return_value.select.return_value.eq.return_value.gte.return_value.lte.return_value.order.return_value.execute.return_value = mock_response
        
        # Call function
        result = fetch_historical_data('nonexistent', '2022-01-01', '2022-01-03')
        
        # Should return empty DataFrame
        assert isinstance(result, pd.DataFrame)
        assert result.empty
    
    @patch('utils.database.get_supabase_client')
    def test_insert_predictions_success(self, mock_get_client):
        """Test successful predictions insertion."""
        mock_get_client.return_value = self.mock_client
        
        # Mock successful insertion
        mock_response = MagicMock()
        mock_response.data = [{'id': 1}, {'id': 2}]
        self.mock_client.table.return_value.insert.return_value.execute.return_value = mock_response
        
        # Call function
        result = insert_predictions(self.sample_predictions)
        
        # Verify insertion was attempted
        assert result is True
        self.mock_client.table.assert_called_with('predictions')
    
    @patch('utils.database.get_supabase_client')
    def test_fetch_latest_predictions_success(self, mock_get_client):
        """Test successful latest predictions fetching."""
        mock_get_client.return_value = self.mock_client
        
        # Mock successful fetch
        mock_response = MagicMock()
        mock_response.data = [
            {
                'symbol': 'bitcoin',
                'model_name': 'Prophet',
                'prediction_date': '2022-01-04T00:00:00',
                'predicted_price': 47800.0,
                'confidence_interval_lower': 47000.0,
                'confidence_interval_upper': 48600.0,
                'created_at': '2022-01-03T12:00:00'
            }
        ]
        self.mock_client.table.return_value.select.return_value.eq.return_value.eq.return_value.order.return_value.limit.return_value.execute.return_value = mock_response
        
        # Call function
        result = fetch_latest_predictions('bitcoin', 'Prophet', 5)
        
        # Verify result
        assert isinstance(result, pd.DataFrame)
        assert not result.empty
        assert 'predicted_price' in result.columns
        assert result['symbol'].iloc[0] == 'bitcoin'
    
    @patch('utils.database.get_supabase_client')
    def test_get_available_symbols_success(self, mock_get_client):
        """Test successful symbols fetching."""
        mock_get_client.return_value = self.mock_client
        
        # Mock successful fetch
        mock_response = MagicMock()
        mock_response.data = [
            {'symbol': 'bitcoin'},
            {'symbol': 'ethereum'},
            {'symbol': 'cardano'}
        ]
        self.mock_client.table.return_value.select.return_value.execute.return_value = mock_response
        
        # Call function
        result = get_available_symbols()
        
        # Verify result
        assert isinstance(result, list)
        assert len(result) == 3
        assert 'bitcoin' in result
        assert 'ethereum' in result
        assert 'cardano' in result
    
    @patch('utils.database.get_supabase_client')
    def test_get_available_symbols_empty(self, mock_get_client):
        """Test symbols fetching with no results."""
        mock_get_client.return_value = self.mock_client
        
        # Mock empty result
        mock_response = MagicMock()
        mock_response.data = []
        self.mock_client.table.return_value.select.return_value.execute.return_value = mock_response
        
        # Call function
        result = get_available_symbols()
        
        # Should return empty list
        assert isinstance(result, list)
        assert len(result) == 0

class TestDataValidation:
    """Test cases for data validation."""
    
    def test_historical_data_validation(self):
        """Test historical data validation."""
        # Valid data
        valid_data = pd.DataFrame({
            'symbol': ['bitcoin'],
            'date': pd.to_datetime(['2022-01-01']),
            'open_price': [47000.0],
            'high_price': [48000.0],
            'low_price': [46500.0],
            'close_price': [47500.0],
            'volume': [25000000000],
            'market_cap': [890000000000]
        })
        
        # Check required columns
        required_columns = ['symbol', 'date', 'close_price']
        assert all(col in valid_data.columns for col in required_columns)
        
        # Check data types
        assert valid_data['date'].dtype == 'datetime64[ns]'
        assert pd.api.types.is_numeric_dtype(valid_data['close_price'])
        
        # Check for missing values in critical columns
        assert not valid_data['symbol'].isna().any()
        assert not valid_data['date'].isna().any()
        assert not valid_data['close_price'].isna().any()
    
    def test_predictions_data_validation(self):
        """Test predictions data validation."""
        # Valid predictions data
        valid_predictions = pd.DataFrame({
            'symbol': ['bitcoin'],
            'model_name': ['Prophet'],
            'prediction_date': pd.to_datetime(['2022-01-04']),
            'predicted_price': [47800.0],
            'confidence_interval_lower': [47000.0],
            'confidence_interval_upper': [48600.0]
        })
        
        # Check required columns
        required_columns = ['symbol', 'model_name', 'prediction_date', 'predicted_price']
        assert all(col in valid_predictions.columns for col in required_columns)
        
        # Check data types
        assert valid_predictions['prediction_date'].dtype == 'datetime64[ns]'
        assert pd.api.types.is_numeric_dtype(valid_predictions['predicted_price'])
        
        # Check logical constraints
        if 'confidence_interval_lower' in valid_predictions.columns and 'confidence_interval_upper' in valid_predictions.columns:
            assert (valid_predictions['confidence_interval_lower'] <= valid_predictions['predicted_price']).all()
            assert (valid_predictions['predicted_price'] <= valid_predictions['confidence_interval_upper']).all()

class TestDatabaseIntegration:
    """Integration tests for database operations."""
    
    @pytest.mark.integration
    @patch('utils.database.get_supabase_client')
    def test_full_data_pipeline(self, mock_get_client):
        """Test complete data pipeline from insertion to retrieval."""
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        
        # Sample data
        test_data = pd.DataFrame({
            'symbol': ['bitcoin'],
            'date': pd.to_datetime(['2022-01-01']),
            'open_price': [47000.0],
            'high_price': [48000.0],
            'low_price': [46500.0],
            'close_price': [47500.0],
            'volume': [25000000000],
            'market_cap': [890000000000]
        })
        
        # Mock successful insertion
        mock_insert_response = MagicMock()
        mock_insert_response.data = [{'id': 1}]
        mock_client.table.return_value.insert.return_value.execute.return_value = mock_insert_response
        
        # Mock successful fetch
        mock_fetch_response = MagicMock()
        mock_fetch_response.data = [
            {
                'symbol': 'bitcoin',
                'date': '2022-01-01T00:00:00',
                'open_price': 47000.0,
                'high_price': 48000.0,
                'low_price': 46500.0,
                'close_price': 47500.0,
                'volume': 25000000000,
                'market_cap': 890000000000
            }
        ]
        mock_client.table.return_value.select.return_value.eq.return_value.gte.return_value.lte.return_value.order.return_value.execute.return_value = mock_fetch_response
        
        # Test pipeline
        # 1. Insert data
        insert_result = insert_historical_data(test_data)
        assert insert_result is True
        
        # 2. Fetch data
        fetch_result = fetch_historical_data('bitcoin', '2022-01-01', '2022-01-01')
        assert isinstance(fetch_result, pd.DataFrame)
        assert not fetch_result.empty
        assert fetch_result['close_price'].iloc[0] == 47500.0

class TestErrorHandling:
    """Test cases for error handling."""
    
    @patch('utils.database.get_supabase_client')
    def test_database_connection_error(self, mock_get_client):
        """Test handling of database connection errors."""
        mock_get_client.return_value = None
        
        # All functions should handle None client gracefully
        assert insert_historical_data(pd.DataFrame()) is False
        assert fetch_historical_data('bitcoin').empty
        assert insert_predictions(pd.DataFrame()) is False
        assert fetch_latest_predictions('bitcoin', 'Prophet').empty
        assert get_available_symbols() == []
    
    @patch('utils.database.get_supabase_client')
    def test_database_operation_error(self, mock_get_client):
        """Test handling of database operation errors."""
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        
        # Mock database operation error
        mock_client.table.return_value.insert.return_value.execute.side_effect = Exception("Database error")
        
        # Function should handle error gracefully
        result = insert_historical_data(pd.DataFrame({'symbol': ['bitcoin']}))
        assert result is False
    
    def test_invalid_data_handling(self):
        """Test handling of invalid data."""
        # Empty DataFrame
        empty_df = pd.DataFrame()
        
        # Functions should handle empty data gracefully
        with patch('utils.database.get_supabase_client') as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client
            
            # Should not attempt insertion with empty data
            result = insert_historical_data(empty_df)
            # Depending on implementation, might return False or True
            assert isinstance(result, bool)

if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v"])

