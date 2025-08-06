"""
Test Suite for CANSLIM Core Module

Tests the core CANSLIM analysis functionality including:
- Individual CANSLIM component analysis (C, A, N, S, L, I, M)
- Composite scoring and trade signal generation
- Stock screening and filtering
"""

import pytest
import asyncio
from unittest.mock import MagicMock, AsyncMock, patch
from datetime import datetime, timedelta
import sys
from pathlib import Path

# Add modules to path
sys.path.insert(0, str(Path(__file__).parent.parent / "modules"))


class TestCANSLIMAnalyzer:
    """Test cases for CANSLIM analyzer"""
    
    @pytest.fixture
    def canslim_analyzer(self, sample_config, mock_data_fetcher):
        """Create CANSLIM analyzer instance for testing"""
        with patch('modules.canslim.DataFetcher', return_value=mock_data_fetcher):
            from modules.canslim import CANSLIMAnalyzer
            return CANSLIMAnalyzer()
    
    @pytest.mark.asyncio
    async def test_current_earnings_analysis(self, canslim_analyzer, sample_earnings_data):
        """Test current earnings (C) analysis"""
        
        # Setup mock data
        canslim_analyzer.data_fetcher.get_earnings_data.return_value = sample_earnings_data
        
        # Test analysis
        score = await canslim_analyzer.analyze_current_earnings('RELIANCE')
        
        # Assertions
        assert isinstance(score, (int, float))
        assert 0 <= score <= 100
        canslim_analyzer.data_fetcher.get_earnings_data.assert_called_once_with('RELIANCE')
    
    @pytest.mark.asyncio
    async def test_annual_earnings_analysis(self, canslim_analyzer, sample_earnings_data):
        """Test annual earnings (A) analysis"""
        
        # Setup mock data
        canslim_analyzer.data_fetcher.get_earnings_data.return_value = sample_earnings_data
        
        # Test analysis
        score = await canslim_analyzer.analyze_annual_earnings('RELIANCE')
        
        # Assertions
        assert isinstance(score, (int, float))
        assert 0 <= score <= 100
    
    @pytest.mark.asyncio
    async def test_new_products_analysis(self, canslim_analyzer):
        """Test new products/management (N) analysis"""
        
        # Setup mock data
        mock_news_data = {
            'news_items': [
                {'title': 'Company launches new product line', 'sentiment': 0.8},
                {'title': 'New CEO appointed', 'sentiment': 0.6},
                {'title': 'Expansion into new markets', 'sentiment': 0.7}
            ]
        }
        canslim_analyzer.data_fetcher.get_news_data.return_value = mock_news_data
        
        # Test analysis
        score = await canslim_analyzer.analyze_new_products('RELIANCE')
        
        # Assertions
        assert isinstance(score, (int, float))
        assert 0 <= score <= 100
    
    @pytest.mark.asyncio
    async def test_supply_demand_analysis(self, canslim_analyzer, sample_stock_data):
        """Test supply and demand (S) analysis"""
        
        # Setup mock data
        canslim_analyzer.data_fetcher.get_stock_data.return_value = sample_stock_data
        
        # Test analysis
        score = await canslim_analyzer.analyze_supply_demand('RELIANCE')
        
        # Assertions
        assert isinstance(score, (int, float))
        assert 0 <= score <= 100
    
    @pytest.mark.asyncio
    async def test_leader_laggard_analysis(self, canslim_analyzer, sample_stock_data):
        """Test leader or laggard (L) analysis"""
        
        # Setup mock data
        canslim_analyzer.data_fetcher.get_stock_data.return_value = sample_stock_data
        canslim_analyzer.data_fetcher.get_sector_data.return_value = {
            'sector_performance': 15.2,
            'relative_strength': 85
        }
        
        # Test analysis
        score = await canslim_analyzer.analyze_leader_laggard('RELIANCE')
        
        # Assertions
        assert isinstance(score, (int, float))
        assert 0 <= score <= 100
    
    @pytest.mark.asyncio
    async def test_institutional_sponsorship_analysis(self, canslim_analyzer):
        """Test institutional sponsorship (I) analysis"""
        
        # Setup mock data
        mock_institutional_data = {
            'holdings': [
                {'institution': 'LIC', 'holding_percentage': 15.2},
                {'institution': 'SBI Mutual Fund', 'holding_percentage': 8.5},
                {'institution': 'HDFC Mutual Fund', 'holding_percentage': 6.3}
            ],
            'total_institutional_holding': 45.6,
            'recent_changes': 2.1
        }
        canslim_analyzer.data_fetcher.get_institutional_data.return_value = mock_institutional_data
        
        # Test analysis
        score = await canslim_analyzer.analyze_institutional_sponsorship('RELIANCE')
        
        # Assertions
        assert isinstance(score, (int, float))
        assert 0 <= score <= 100
    
    @pytest.mark.asyncio
    async def test_market_direction_analysis(self, canslim_analyzer):
        """Test market direction (M) analysis"""
        
        # Setup mock data
        mock_market_data = {
            'current_trend': 'uptrend',
            'distribution_days': 2,
            'follow_through_day': True,
            'risk_level': 'low'
        }
        canslim_analyzer.data_fetcher.get_market_data.return_value = mock_market_data
        
        # Test analysis
        score = await canslim_analyzer.analyze_market_direction()
        
        # Assertions
        assert isinstance(score, (int, float))
        assert 0 <= score <= 100
    
    @pytest.mark.asyncio
    async def test_complete_canslim_analysis(self, canslim_analyzer, sample_config):
        """Test complete CANSLIM analysis for a stock"""
        
        # Setup mock data for all components
        canslim_analyzer.analyze_current_earnings = AsyncMock(return_value=85)
        canslim_analyzer.analyze_annual_earnings = AsyncMock(return_value=90)
        canslim_analyzer.analyze_new_products = AsyncMock(return_value=75)
        canslim_analyzer.analyze_supply_demand = AsyncMock(return_value=80)
        canslim_analyzer.analyze_leader_laggard = AsyncMock(return_value=88)
        canslim_analyzer.analyze_institutional_sponsorship = AsyncMock(return_value=92)
        canslim_analyzer.analyze_market_direction = AsyncMock(return_value=85)
        
        # Test complete analysis
        analysis = await canslim_analyzer.analyze_stock('RELIANCE')
        
        # Assertions
        assert analysis.symbol == 'RELIANCE'
        assert isinstance(analysis.composite_score, float)
        assert 0 <= analysis.composite_score <= 100
        assert analysis.trade_signal is not None
        assert analysis.confidence_level > 0
        
        # Verify all component methods were called
        canslim_analyzer.analyze_current_earnings.assert_called_once_with('RELIANCE')
        canslim_analyzer.analyze_annual_earnings.assert_called_once_with('RELIANCE')
        canslim_analyzer.analyze_new_products.assert_called_once_with('RELIANCE')
        canslim_analyzer.analyze_supply_demand.assert_called_once_with('RELIANCE')
        canslim_analyzer.analyze_leader_laggard.assert_called_once_with('RELIANCE')
        canslim_analyzer.analyze_institutional_sponsorship.assert_called_once_with('RELIANCE')


class TestCANSLIMScreener:
    """Test cases for CANSLIM screener"""
    
    @pytest.fixture
    def canslim_screener(self, sample_config, mock_data_fetcher):
        """Create CANSLIM screener instance for testing"""
        with patch('modules.canslim.DataFetcher', return_value=mock_data_fetcher):
            from modules.canslim import CANSLIMScreener
            return CANSLIMScreener()
    
    @pytest.mark.asyncio
    async def test_screen_stocks(self, canslim_screener):
        """Test stock screening functionality"""
        
        # Setup mock data
        mock_stock_list = ['RELIANCE', 'TCS', 'INFY', 'HDFC', 'SBIN']
        canslim_screener.data_fetcher.get_stock_universe.return_value = mock_stock_list
        
        # Mock analysis results
        mock_analysis = MagicMock()
        mock_analysis.composite_score = 85.0
        mock_analysis.trade_signal.value = 'buy'
        
        canslim_screener.canslim_analyzer.analyze_stock = AsyncMock(return_value=mock_analysis)
        
        # Test screening
        results = await canslim_screener.screen_stocks()
        
        # Assertions
        assert isinstance(results, list)
        assert len(results) > 0
        
        # Verify analyze_stock was called for each symbol
        assert canslim_screener.canslim_analyzer.analyze_stock.call_count == len(mock_stock_list)
    
    @pytest.mark.asyncio
    async def test_get_top_canslim_picks(self, canslim_screener):
        """Test getting top CANSLIM picks"""
        
        # Setup mock screening results
        mock_results = []
        for i, symbol in enumerate(['RELIANCE', 'TCS', 'INFY']):
            mock_analysis = MagicMock()
            mock_analysis.symbol = symbol
            mock_analysis.composite_score = 90 - (i * 5)  # Descending scores
            mock_analysis.trade_signal.value = 'buy'
            mock_results.append(mock_analysis)
        
        canslim_screener.screen_stocks = AsyncMock(return_value=mock_results)
        
        # Test getting top picks
        top_picks = await canslim_screener.get_top_canslim_picks(limit=2)
        
        # Assertions
        assert len(top_picks) == 2
        assert top_picks[0].symbol == 'RELIANCE'  # Highest score
        assert top_picks[1].symbol == 'TCS'       # Second highest
        assert top_picks[0].composite_score > top_picks[1].composite_score
    
    def test_filter_by_score(self, canslim_screener):
        """Test filtering stocks by composite score"""
        
        # Create mock analysis results
        mock_results = []
        scores = [95, 85, 75, 65, 55]
        for i, score in enumerate(scores):
            mock_analysis = MagicMock()
            mock_analysis.symbol = f'STOCK{i}'
            mock_analysis.composite_score = score
            mock_results.append(mock_analysis)
        
        # Test filtering
        filtered = canslim_screener.filter_by_score(mock_results, min_score=70)
        
        # Assertions
        assert len(filtered) == 3  # Scores 95, 85, 75
        assert all(result.composite_score >= 70 for result in filtered)
    
    def test_filter_by_trade_signal(self, canslim_screener):
        """Test filtering stocks by trade signal"""
        
        from modules.canslim import TradeSignal
        
        # Create mock analysis results
        mock_results = []
        signals = [TradeSignal.STRONG_BUY, TradeSignal.BUY, TradeSignal.HOLD, TradeSignal.SELL]
        
        for i, signal in enumerate(signals):
            mock_analysis = MagicMock()
            mock_analysis.symbol = f'STOCK{i}'
            mock_analysis.trade_signal = signal
            mock_results.append(mock_analysis)
        
        # Test filtering for buy signals
        buy_signals = [TradeSignal.STRONG_BUY, TradeSignal.BUY]
        filtered = canslim_screener.filter_by_trade_signal(mock_results, buy_signals)
        
        # Assertions
        assert len(filtered) == 2
        assert all(result.trade_signal in buy_signals for result in filtered)


class TestTradeSignalGeneration:
    """Test trade signal generation logic"""
    
    def test_signal_generation_strong_buy(self):
        """Test strong buy signal generation"""
        from modules.canslim import generate_trade_signal
        
        # High scores across all components
        scores = {
            'current_earnings': 95,
            'annual_earnings': 90,
            'new_products': 85,
            'supply_demand': 90,
            'leader_laggard': 95,
            'institutional': 88,
            'market_direction': 90
        }
        
        signal = generate_trade_signal(scores)
        
        # Should generate strong buy signal
        from modules.canslim import TradeSignal
        assert signal == TradeSignal.STRONG_BUY
    
    def test_signal_generation_sell(self):
        """Test sell signal generation"""
        from modules.canslim import generate_trade_signal
        
        # Low scores across components
        scores = {
            'current_earnings': 30,
            'annual_earnings': 25,
            'new_products': 35,
            'supply_demand': 20,
            'leader_laggard': 30,
            'institutional': 25,
            'market_direction': 30
        }
        
        signal = generate_trade_signal(scores)
        
        # Should generate sell signal
        from modules.canslim import TradeSignal
        assert signal == TradeSignal.SELL
    
    def test_signal_generation_hold(self):
        """Test hold signal generation"""
        from modules.canslim import generate_trade_signal
        
        # Mixed scores
        scores = {
            'current_earnings': 60,
            'annual_earnings': 55,
            'new_products': 65,
            'supply_demand': 50,
            'leader_laggard': 60,
            'institutional': 55,
            'market_direction': 60
        }
        
        signal = generate_trade_signal(scores)
        
        # Should generate hold signal
        from modules.canslim import TradeSignal
        assert signal == TradeSignal.HOLD


# TODO: Add integration tests
# TODO: Add performance tests for large stock universes
# TODO: Add tests for error handling and edge cases
# TODO: Add tests for different market conditions
