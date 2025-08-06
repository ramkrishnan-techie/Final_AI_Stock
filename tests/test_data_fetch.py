"""
Test Suite for Data Fetching Module

Tests all data fetching functionality including:
- Multi-source data fetching with fallback
- Data source integration (Kite, NSE, Yahoo, Screener)
- Error handling and retry logic
- Data validation and quality checks
"""

import pytest
import asyncio
from unittest.mock import MagicMock, AsyncMock, patch
from datetime import datetime, timedelta
import sys
from pathlib import Path

# Add modules to path
sys.path.insert(0, str(Path(__file__).parent.parent / "modules"))


class TestDataFetcher:
    """Test cases for main DataFetcher class"""
    
    @pytest.fixture
    def data_fetcher(self, sample_config):
        """Create DataFetcher instance for testing"""
        from modules.data_fetch import DataFetcher
        return DataFetcher()
    
    @pytest.mark.asyncio
    async def test_get_stock_data_success(self, data_fetcher, sample_stock_data):
        """Test successful stock data fetching"""
        
        # Mock primary data source
        with patch.object(data_fetcher, 'kite_client') as mock_kite:
            mock_kite.get_stock_data.return_value = sample_stock_data
            
            result = await data_fetcher.get_stock_data('RELIANCE', days=30)
            
            # Assertions
            assert result is not None
            assert len(result) > 0
            assert 'Close' in result.columns
            mock_kite.get_stock_data.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_get_stock_data_fallback(self, data_fetcher, sample_stock_data):
        """Test data fetching with fallback to secondary sources"""
        
        # Mock primary source failure, secondary success
        with patch.object(data_fetcher, 'kite_client') as mock_kite, \
             patch.object(data_fetcher, 'nse_client') as mock_nse:
            
            mock_kite.get_stock_data.side_effect = Exception("Kite API error")
            mock_nse.get_stock_data.return_value = sample_stock_data
            
            result = await data_fetcher.get_stock_data('RELIANCE', days=30)
            
            # Assertions
            assert result is not None
            mock_kite.get_stock_data.assert_called_once()
            mock_nse.get_stock_data.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_get_earnings_data(self, data_fetcher, sample_earnings_data):
        """Test earnings data fetching"""
        
        with patch.object(data_fetcher, 'screener_client') as mock_screener:
            mock_screener.get_earnings_data.return_value = sample_earnings_data
            
            result = await data_fetcher.get_earnings_data('RELIANCE')
            
            # Assertions
            assert result is not None
            assert 'quarters' in result
            assert len(result['quarters']) > 0
            mock_screener.get_earnings_data.assert_called_once_with('RELIANCE')
    
    @pytest.mark.asyncio
    async def test_get_institutional_data(self, data_fetcher):
        """Test institutional holdings data fetching"""
        
        mock_institutional_data = {
            'holdings': [
                {'institution': 'LIC', 'holding_percentage': 15.2},
                {'institution': 'SBI MF', 'holding_percentage': 8.5}
            ],
            'total_institutional_holding': 45.6
        }
        
        with patch.object(data_fetcher, 'screener_client') as mock_screener:
            mock_screener.get_institutional_data.return_value = mock_institutional_data
            
            result = await data_fetcher.get_institutional_data('RELIANCE')
            
            # Assertions
            assert result is not None
            assert 'holdings' in result
            assert 'total_institutional_holding' in result
    
    def test_validate_data_quality(self, data_fetcher, sample_stock_data):
        """Test data quality validation"""
        
        # Test with good data
        quality_score = data_fetcher.validate_data_quality(sample_stock_data)
        assert 0 <= quality_score <= 100
        assert quality_score > 50  # Should be decent quality
        
        # Test with missing data
        bad_data = sample_stock_data.copy()
        bad_data.loc[10:20, 'Close'] = None
        
        quality_score_bad = data_fetcher.validate_data_quality(bad_data)
        assert quality_score_bad < quality_score  # Should be lower quality


class TestKiteDataClient:
    """Test cases for Kite API client"""
    
    @pytest.fixture
    def kite_client(self):
        """Create KiteDataClient instance for testing"""
        with patch('modules.data_fetch.KiteConnect'):
            from modules.data_fetch import KiteDataClient
            return KiteDataClient()
    
    @pytest.mark.asyncio
    async def test_get_stock_data(self, kite_client, sample_stock_data):
        """Test Kite stock data fetching"""
        
        # Mock Kite API response
        mock_response = [
            {
                'date': '2023-01-01',
                'open': 100.0,
                'high': 102.0,
                'low': 98.0,
                'close': 101.0,
                'volume': 1000000
            }
        ]
        
        with patch.object(kite_client.kite, 'historical_data', return_value=mock_response):
            result = await kite_client.get_stock_data('RELIANCE', days=30)
            
            # Assertions
            assert result is not None
            assert len(result) > 0
            assert 'close' in result.columns
    
    @pytest.mark.asyncio
    async def test_authentication_check(self, kite_client):
        """Test Kite authentication status checking"""
        
        with patch.object(kite_client.kite, 'profile', return_value={'user_id': 'test_user'}):
            is_authenticated = await kite_client.check_authentication()
            assert is_authenticated is True
        
        with patch.object(kite_client.kite, 'profile', side_effect=Exception("Not authenticated")):
            is_authenticated = await kite_client.check_authentication()
            assert is_authenticated is False
    
    @pytest.mark.asyncio
    async def test_refresh_token(self, kite_client):
        """Test token refresh functionality"""
        
        with patch.object(kite_client, '_refresh_access_token') as mock_refresh:
            mock_refresh.return_value = True
            
            result = await kite_client.refresh_token()
            assert result is True
            mock_refresh.assert_called_once()


class TestNSEDataClient:
    """Test cases for NSE API client"""
    
    @pytest.fixture
    def nse_client(self):
        """Create NSEDataClient instance for testing"""
        from modules.data_fetch import NSEDataClient
        return NSEDataClient()
    
    @pytest.mark.asyncio
    async def test_get_stock_data(self, nse_client):
        """Test NSE stock data fetching"""
        
        mock_response = {
            'data': [
                {
                    'CH_TIMESTAMP': '2023-01-01',
                    'CH_OPENING_PRICE': 100.0,
                    'CH_TRADE_HIGH_PRICE': 102.0,
                    'CH_TRADE_LOW_PRICE': 98.0,
                    'CH_CLOSING_PRICE': 101.0,
                    'CH_TOT_TRADED_QTY': 1000000
                }
            ]
        }
        
        with patch('aiohttp.ClientSession.get') as mock_get:
            mock_response_obj = AsyncMock()
            mock_response_obj.json.return_value = mock_response
            mock_get.return_value.__aenter__.return_value = mock_response_obj
            
            result = await nse_client.get_stock_data('RELIANCE', days=30)
            
            # Assertions
            assert result is not None
            assert len(result) > 0
    
    @pytest.mark.asyncio
    async def test_rate_limiting(self, nse_client):
        """Test NSE API rate limiting"""
        
        # Mock multiple rapid requests
        with patch('asyncio.sleep') as mock_sleep:
            with patch.object(nse_client, '_make_nse_request') as mock_request:
                mock_request.return_value = {'data': []}
                
                # Make multiple requests rapidly
                tasks = [nse_client.get_stock_data('RELIANCE') for _ in range(5)]
                await asyncio.gather(*tasks)
                
                # Should have introduced delays for rate limiting
                assert mock_sleep.call_count > 0


class TestYahooFinanceClient:
    """Test cases for Yahoo Finance client"""
    
    @pytest.fixture
    def yahoo_client(self):
        """Create YahooFinanceClient instance for testing"""
        from modules.data_fetch import YahooFinanceClient
        return YahooFinanceClient()
    
    @pytest.mark.asyncio
    async def test_get_stock_data(self, yahoo_client, sample_stock_data):
        """Test Yahoo Finance stock data fetching"""
        
        with patch('yfinance.download', return_value=sample_stock_data):
            result = await yahoo_client.get_stock_data('RELIANCE.NS', days=30)
            
            # Assertions
            assert result is not None
            assert len(result) > 0
            assert 'Close' in result.columns
    
    def test_symbol_conversion(self, yahoo_client):
        """Test NSE to Yahoo symbol conversion"""
        
        # Test NSE to Yahoo conversion
        yahoo_symbol = yahoo_client.convert_nse_symbol('RELIANCE')
        assert yahoo_symbol == 'RELIANCE.NS'
        
        yahoo_symbol = yahoo_client.convert_nse_symbol('TCS')
        assert yahoo_symbol == 'TCS.NS'


class TestScreenerClient:
    """Test cases for Screener.in client"""
    
    @pytest.fixture
    def screener_client(self):
        """Create ScreenerClient instance for testing"""
        from modules.data_fetch import ScreenerClient
        return ScreenerClient()
    
    @pytest.mark.asyncio
    async def test_get_earnings_data(self, screener_client, sample_earnings_data):
        """Test Screener earnings data fetching"""
        
        mock_html = """
        <table>
            <tr><td>Q1-2024</td><td>15.5</td><td>2500000</td></tr>
            <tr><td>Q4-2023</td><td>14.2</td><td>2300000</td></tr>
        </table>
        """
        
        with patch('aiohttp.ClientSession.get') as mock_get:
            mock_response = AsyncMock()
            mock_response.text.return_value = mock_html
            mock_get.return_value.__aenter__.return_value = mock_response
            
            with patch.object(screener_client, '_parse_earnings_html', 
                            return_value=sample_earnings_data):
                result = await screener_client.get_earnings_data('RELIANCE')
                
                # Assertions
                assert result is not None
                assert 'quarters' in result
    
    @pytest.mark.asyncio
    async def test_get_institutional_data(self, screener_client):
        """Test Screener institutional data fetching"""
        
        mock_institutional_data = {
            'holdings': [
                {'institution': 'LIC', 'holding_percentage': 15.2}
            ],
            'total_institutional_holding': 45.6
        }
        
        with patch.object(screener_client, '_fetch_institutional_data', 
                         return_value=mock_institutional_data):
            result = await screener_client.get_institutional_data('RELIANCE')
            
            # Assertions
            assert result is not None
            assert 'holdings' in result


class TestDataSourceFallback:
    """Test data source fallback mechanisms"""
    
    @pytest.mark.asyncio
    async def test_complete_fallback_chain(self, sample_stock_data):
        """Test complete fallback chain when all sources fail except last"""
        
        from modules.data_fetch import DataFetcher
        
        with patch('modules.data_fetch.KiteDataClient') as MockKite, \
             patch('modules.data_fetch.NSEDataClient') as MockNSE, \
             patch('modules.data_fetch.YahooFinanceClient') as MockYahoo:
            
            # Setup mocks
            mock_kite = MockKite.return_value
            mock_nse = MockNSE.return_value
            mock_yahoo = MockYahoo.return_value
            
            # Kite and NSE fail, Yahoo succeeds
            mock_kite.get_stock_data.side_effect = Exception("Kite failed")
            mock_nse.get_stock_data.side_effect = Exception("NSE failed")
            mock_yahoo.get_stock_data.return_value = sample_stock_data
            
            fetcher = DataFetcher()
            result = await fetcher.get_stock_data('RELIANCE')
            
            # Assertions
            assert result is not None
            mock_kite.get_stock_data.assert_called_once()
            mock_nse.get_stock_data.assert_called_once()
            mock_yahoo.get_stock_data.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_all_sources_fail(self):
        """Test behavior when all data sources fail"""
        
        from modules.data_fetch import DataFetcher
        
        with patch('modules.data_fetch.KiteDataClient') as MockKite, \
             patch('modules.data_fetch.NSEDataClient') as MockNSE, \
             patch('modules.data_fetch.YahooFinanceClient') as MockYahoo:
            
            # All sources fail
            MockKite.return_value.get_stock_data.side_effect = Exception("Kite failed")
            MockNSE.return_value.get_stock_data.side_effect = Exception("NSE failed")
            MockYahoo.return_value.get_stock_data.side_effect = Exception("Yahoo failed")
            
            fetcher = DataFetcher()
            
            # Should raise exception when all sources fail
            with pytest.raises(Exception):
                await fetcher.get_stock_data('RELIANCE')


# TODO: Add tests for caching mechanisms
# TODO: Add tests for data normalization across sources
# TODO: Add tests for real-time data streaming
# TODO: Add performance tests for concurrent data fetching
