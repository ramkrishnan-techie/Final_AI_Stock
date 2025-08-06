"""
Test Configuration for CANSLIM Jarvis 10x System

This module provides test configuration and fixtures for the entire test suite.
"""

import pytest
import asyncio
import sys
from pathlib import Path
from unittest.mock import MagicMock, AsyncMock
from datetime import datetime, date
import pandas as pd

# Add modules to path for testing
sys.path.insert(0, str(Path(__file__).parent.parent / "modules"))

# Test data directory
TEST_DATA_DIR = Path(__file__).parent / "data"


@pytest.fixture
def sample_config():
    """Sample configuration for testing"""
    return {
        'system': {
            'timezone': 'Asia/Kolkata',
            'market_hours': {
                'start': '09:15',
                'end': '15:30'
            }
        },
        'trading': {
            'capital': 1000000,
            'risk_per_trade': 0.02,
            'max_positions': 10,
            'stop_loss': 7.5
        },
        'canslim': {
            'min_eps_growth': 25,
            'min_sales_growth': 25,
            'min_roe': 15,
            'min_price': 20,
            'max_price': 5000
        },
        'data_sources': {
            'primary': 'kite',
            'fallback': ['nse', 'yahoo', 'screener']
        }
    }


@pytest.fixture
def sample_stock_data():
    """Sample stock data for testing"""
    dates = pd.date_range('2023-01-01', periods=100, freq='D')
    
    return pd.DataFrame({
        'Date': dates,
        'Open': [100 + i * 0.5 for i in range(100)],
        'High': [102 + i * 0.5 for i in range(100)],
        'Low': [98 + i * 0.5 for i in range(100)],
        'Close': [101 + i * 0.5 for i in range(100)],
        'Volume': [1000000 + i * 10000 for i in range(100)]
    })


@pytest.fixture
def sample_earnings_data():
    """Sample earnings data for testing"""
    return {
        'symbol': 'RELIANCE',
        'quarters': [
            {'quarter': 'Q1-2024', 'eps': 15.5, 'revenue': 2500000},
            {'quarter': 'Q4-2023', 'eps': 14.2, 'revenue': 2300000},
            {'quarter': 'Q3-2023', 'eps': 13.8, 'revenue': 2200000},
            {'quarter': 'Q2-2023', 'eps': 12.5, 'revenue': 2100000},
        ]
    }


@pytest.fixture
def sample_canslim_analysis():
    """Sample CANSLIM analysis result for testing"""
    from modules.canslim import CANSLIMAnalysis, TradeSignal
    
    return CANSLIMAnalysis(
        symbol='RELIANCE',
        current_earnings_score=85,
        annual_earnings_score=90,
        new_products_score=75,
        supply_demand_score=80,
        leader_laggard_score=88,
        institutional_score=92,
        market_direction_score=85,
        composite_score=85.0,
        trade_signal=TradeSignal.BUY,
        entry_price=2500.0,
        stop_loss=2312.5,
        confidence_level=0.85,
        analysis_timestamp=datetime.now()
    )


@pytest.fixture
def mock_data_fetcher():
    """Mock data fetcher for testing"""
    from modules.data_fetch import DataFetcher
    
    fetcher = MagicMock(spec=DataFetcher)
    fetcher.get_stock_data = AsyncMock()
    fetcher.get_earnings_data = AsyncMock()
    fetcher.get_institutional_data = AsyncMock()
    fetcher.get_market_data = AsyncMock()
    
    return fetcher


@pytest.fixture
def mock_alert_system():
    """Mock alert system for testing"""
    from modules.alerts import AlertSystem
    
    alert_system = MagicMock(spec=AlertSystem)
    alert_system.send_buy_alert = AsyncMock(return_value="alert_123")
    alert_system.send_sell_alert = AsyncMock(return_value="alert_124")
    alert_system.send_market_update = AsyncMock(return_value="alert_125")
    alert_system.send_system_alert = AsyncMock(return_value="alert_126")
    
    return alert_system


@pytest.fixture
def mock_ai_analyst():
    """Mock AI analyst for testing"""
    from modules.ai_analyst import AIAnalyst
    
    analyst = MagicMock(spec=AIAnalyst)
    analyst.analyze_news_sentiment = AsyncMock()
    analyst.detect_chart_patterns = AsyncMock()
    analyst.analyze_sector_trends = AsyncMock()
    analyst.generate_analysis_narrative = AsyncMock()
    
    return analyst


@pytest.fixture
def event_loop():
    """Create an instance of the default event loop for the test session"""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


# Test constants
TEST_SYMBOLS = ['RELIANCE', 'TCS', 'INFY', 'HDFC', 'SBIN']
TEST_SECTORS = ['Energy', 'IT', 'Banking', 'Pharma', 'Auto']

# Mock market data for different scenarios
BULL_MARKET_DATA = {
    'trend': 'uptrend',
    'distribution_days': 2,
    'follow_through_day': True,
    'risk_level': 'low'
}

BEAR_MARKET_DATA = {
    'trend': 'downtrend',
    'distribution_days': 6,
    'follow_through_day': False,
    'risk_level': 'high'
}

SIDEWAYS_MARKET_DATA = {
    'trend': 'sideways',
    'distribution_days': 4,
    'follow_through_day': False,
    'risk_level': 'moderate'
}


def create_test_directory_structure():
    """Create test directory structure if it doesn't exist"""
    TEST_DATA_DIR.mkdir(exist_ok=True)
    (TEST_DATA_DIR / "stock_data").mkdir(exist_ok=True)
    (TEST_DATA_DIR / "earnings").mkdir(exist_ok=True)
    (TEST_DATA_DIR / "market_data").mkdir(exist_ok=True)


# Initialize test directory structure
create_test_directory_structure()
