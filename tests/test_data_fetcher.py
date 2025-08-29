import pytest
import pandas as pd
import numpy as np
from unittest.mock import patch, MagicMock
import sys
import os

# Add utils to path
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(__file__)), 'utils'))

from utils.data_fetcher import (
    fetch_coingecko_data, 
    fetch_exchangerate_data,
    DataFetcher,
    cache_data,
    retry_on_failure
)

class TestDataFetcher:
    """Test cases for data fetcher module."""
    
    def setup_method(self):
        """Setup test fixtures."""
        self.test_symbol = "bitcoin"
        self.test_days = 7
        
        # Sample data for mocking
        self.sample_coingecko_response = {
            "prices": [
                [1640995200000, 47000.0],  # 2022-01-01
                [1641081600000, 47500.0],  # 2022-01-02
                [1641168000000, 46800.0],  # 2022-01-03
            ],
            "market_caps": [
                [1640995200000, 890000000000],
                [1641081600000, 900000000000],
                [1641168000000, 885000000000],
            ],
            "total_volumes": [
                [1640995200000, 25000000000],
                [1641081600000, 28000000000],
                [1641168000000, 22000000000],
            ]
        }
        
        self.sample_exchangerate_response = {
            "result": "success",
            "base_code": "USD",
            "conversion_rates": {
                "BRL": 5.5,
                "EUR": 0.85,
                "GBP": 0.75
            }
        }
    
    @patch('utils.data_fetcher.requests.get')
    def test_fetch_coingecko_data_success(self, mock_get):
        """Test successful CoinGecko data fetch."""
        # Mock successful response
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = self.sample_coingecko_response
        mock_get.return_value = mock_response
        
        # Call function
        result = fetch_coingecko_data(self.test_symbol, self.test_days)
        
        # Assertions
        assert isinstance(result, pd.DataFrame)
        assert not result.empty
        assert len(result) == 3
        assert all(col in result.columns for col in ['date', 'close_price', 'market_cap', 'volume'])
        assert result['close_price'].iloc[0] == 47000.0
        
        # Verify API call
        mock_get.assert_called_once()
        call_args = mock_get.call_args
        assert self.test_symbol in call_args[0][0]
        assert f"days={self.test_days}" in call_args[0][0]
    
    @patch('utils.data_fetcher.requests.get')
    def test_fetch_coingecko_data_api_error(self, mock_get):
        """Test CoinGecko API error handling."""
        # Mock API error
        mock_response = MagicMock()
        mock_response.status_code = 429  # Rate limit
        mock_response.raise_for_status.side_effect = Exception("Rate limit exceeded")
        mock_get.return_value = mock_response
        
        # Call function
        result = fetch_coingecko_data(self.test_symbol, self.test_days)
        
        # Should return empty DataFrame on error
        assert isinstance(result, pd.DataFrame)
        assert result.empty
    
    @patch('utils.data_fetcher.requests.get')
    def test_fetch_exchangerate_data_success(self, mock_get):
        """Test successful ExchangeRate API fetch."""
        # Mock successful response
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = self.sample_exchangerate_response
        mock_get.return_value = mock_response
        
        # Call function
        result = fetch_exchangerate_data("USD")
        
        # Assertions
        assert isinstance(result, dict)
        assert result["result"] == "success"
        assert "conversion_rates" in result
        assert result["conversion_rates"]["BRL"] == 5.5
    
    @patch('utils.data_fetcher.requests.get')
    def test_fetch_exchangerate_data_error(self, mock_get):
        """Test ExchangeRate API error handling."""
        # Mock API error
        mock_get.side_effect = Exception("Network error")
        
        # Call function
        result = fetch_exchangerate_data("USD")
        
        # Should return empty dict on error
        assert isinstance(result, dict)
        assert result == {}
    
    def test_cache_data_decorator(self):
        """Test cache decorator functionality."""
        call_count = 0
        
        @cache_data(ttl=60)
        def test_function(x):
            nonlocal call_count
            call_count += 1
            return x * 2
        
        # First call
        result1 = test_function(5)
        assert result1 == 10
        assert call_count == 1
        
        # Second call with same argument (should use cache)
        result2 = test_function(5)
        assert result2 == 10
        assert call_count == 1  # Should not increment
        
        # Call with different argument
        result3 = test_function(10)
        assert result3 == 20
        assert call_count == 2
    
    def test_retry_decorator(self):
        """Test retry decorator functionality."""
        call_count = 0
        
        @retry_on_failure(max_retries=3, delay=0.1)
        def failing_function():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise Exception("Temporary failure")
            return "success"
        
        # Should succeed after 3 attempts
        result = failing_function()
        assert result == "success"
        assert call_count == 3
    
    def test_retry_decorator_max_retries(self):
        """Test retry decorator with max retries exceeded."""
        call_count = 0
        
        @retry_on_failure(max_retries=2, delay=0.1)
        def always_failing_function():
            nonlocal call_count
            call_count += 1
            raise Exception("Always fails")
        
        # Should raise exception after max retries
        with pytest.raises(Exception):
            always_failing_function()
        
        assert call_count == 3  # Initial call + 2 retries
    
    def test_data_fetcher_class(self):
        """Test DataFetcher class initialization."""
        fetcher = DataFetcher()
        
        # Check default configuration
        assert fetcher.coingecko_api_key is None
        assert fetcher.exchangerate_api_key is None
        assert fetcher.rate_limit_delay == 1.0
        assert fetcher.max_retries == 3
    
    @patch('utils.data_fetcher.fetch_coingecko_data')
    def test_data_fetcher_get_crypto_data(self, mock_fetch):
        """Test DataFetcher crypto data retrieval."""
        # Mock return value
        expected_df = pd.DataFrame({
            'date': pd.date_range('2022-01-01', periods=3),
            'close_price': [47000, 47500, 46800],
            'volume': [25000000000, 28000000000, 22000000000]
        })
        mock_fetch.return_value = expected_df
        
        fetcher = DataFetcher()
        result = fetcher.get_crypto_data(self.test_symbol, self.test_days)
        
        # Verify function was called correctly
        mock_fetch.assert_called_once_with(self.test_symbol, self.test_days, use_cache=True)
        
        # Verify result
        pd.testing.assert_frame_equal(result, expected_df)
    
    def test_data_validation(self):
        """Test data validation functions."""
        # Valid data
        valid_df = pd.DataFrame({
            'date': pd.date_range('2022-01-01', periods=3),
            'close_price': [47000, 47500, 46800],
            'volume': [25000000000, 28000000000, 22000000000]
        })
        
        # Test with valid data
        assert not valid_df.empty
        assert 'close_price' in valid_df.columns
        assert valid_df['close_price'].notna().all()
        
        # Invalid data (missing prices)
        invalid_df = pd.DataFrame({
            'date': pd.date_range('2022-01-01', periods=3),
            'close_price': [47000, np.nan, 46800],
            'volume': [25000000000, 28000000000, 22000000000]
        })
        
        # Test with invalid data
        assert not invalid_df['close_price'].notna().all()
    
    def test_data_preprocessing(self):
        """Test data preprocessing functions."""
        # Raw data with potential issues
        raw_data = pd.DataFrame({
            'date': ['2022-01-01', '2022-01-02', '2022-01-03'],
            'close_price': ['47000.0', '47500.0', '46800.0'],
            'volume': [25000000000, 28000000000, 22000000000]
        })
        
        # Convert date column
        raw_data['date'] = pd.to_datetime(raw_data['date'])
        
        # Convert price to numeric
        raw_data['close_price'] = pd.to_numeric(raw_data['close_price'])
        
        # Verify preprocessing
        assert raw_data['date'].dtype == 'datetime64[ns]'
        assert raw_data['close_price'].dtype in ['float64', 'int64']
        assert raw_data['close_price'].iloc[0] == 47000.0

class TestDataIntegration:
    """Integration tests for data fetching."""
    
    @pytest.mark.integration
    @patch('utils.data_fetcher.requests.get')
    def test_full_data_pipeline(self, mock_get):
        """Test complete data fetching pipeline."""
        # Mock CoinGecko response
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "prices": [[1640995200000, 47000.0]],
            "market_caps": [[1640995200000, 890000000000]],
            "total_volumes": [[1640995200000, 25000000000]]
        }
        mock_get.return_value = mock_response
        
        # Create fetcher and get data
        fetcher = DataFetcher()
        result = fetcher.get_crypto_data("bitcoin", 1)
        
        # Verify complete pipeline
        assert isinstance(result, pd.DataFrame)
        assert not result.empty
        assert 'date' in result.columns
        assert 'close_price' in result.columns
        assert result['close_price'].iloc[0] == 47000.0

if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v"])

