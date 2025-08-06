"""
Test Suite for Trading Engine Module

Tests trading engine functionality including:
- Position sizing calculations
- Risk management and stop loss logic
- Pyramiding and portfolio management
- Trade recommendation generation
"""

import pytest
from unittest.mock import MagicMock, patch
from datetime import datetime
import sys
from pathlib import Path

# Add modules to path
sys.path.insert(0, str(Path(__file__).parent.parent / "modules"))


class TestTradingEngine:
    """Test cases for main TradingEngine class"""
    
    @pytest.fixture
    def trading_engine(self, sample_config):
        """Create TradingEngine instance for testing"""
        from modules.trade_engine import TradingEngine
        return TradingEngine()
    
    def test_calculate_position_size_fixed_risk(self, trading_engine):
        """Test position size calculation with fixed risk amount"""
        
        # Test parameters
        entry_price = 2500.0
        stop_loss = 2312.5
        capital = 1000000
        risk_percentage = 0.02  # 2%
        
        # Calculate position size
        position_size = trading_engine.calculate_position_size(
            entry_price=entry_price,
            stop_loss=stop_loss,
            capital=capital,
            risk_percentage=risk_percentage
        )
        
        # Assertions
        risk_per_share = entry_price - stop_loss  # 187.5
        expected_position_size = int((capital * risk_percentage) / risk_per_share)
        
        assert position_size == expected_position_size
        assert position_size > 0
    
    def test_calculate_position_size_volatility_adjusted(self, trading_engine):
        """Test position size calculation with volatility adjustment"""
        
        # Mock historical data with high volatility
        mock_data = MagicMock()
        mock_data.std.return_value = 5.2  # High volatility
        
        with patch.object(trading_engine.data_fetcher, 'get_stock_data', 
                         return_value=mock_data):
            
            position_size = trading_engine.calculate_position_size_volatility_adjusted(
                symbol='RELIANCE',
                entry_price=2500.0,
                stop_loss=2312.5,
                capital=1000000,
                base_risk_percentage=0.02
            )
            
            # High volatility should reduce position size
            assert position_size > 0
            # Exact assertion would depend on volatility adjustment formula
    
    def test_generate_trade_recommendation(self, trading_engine, sample_canslim_analysis):
        """Test trade recommendation generation"""
        
        entry_price = 2500.0
        
        # Generate recommendation
        recommendation = trading_engine.generate_trade_recommendation(
            canslim_analysis=sample_canslim_analysis,
            entry_price=entry_price
        )
        
        # Assertions
        assert recommendation is not None
        assert recommendation.symbol == sample_canslim_analysis.symbol
        assert recommendation.entry_price == entry_price
        assert recommendation.stop_loss > 0
        assert recommendation.position_size > 0
        assert recommendation.risk_amount > 0
        
        # Stop loss should be below entry price for long position
        assert recommendation.stop_loss < entry_price
    
    def test_calculate_stop_loss_atr_based(self, trading_engine):
        """Test ATR-based stop loss calculation"""
        
        # Mock stock data with ATR calculation
        mock_data = MagicMock()
        mock_data.tail.return_value.iloc = [MagicMock()]
        mock_data.tail.return_value.iloc[-1] = {'ATR': 125.0}  # Mock ATR value
        
        with patch.object(trading_engine.data_fetcher, 'get_stock_data', 
                         return_value=mock_data):
            
            entry_price = 2500.0
            stop_loss = trading_engine.calculate_atr_stop_loss(
                symbol='RELIANCE',
                entry_price=entry_price,
                atr_multiplier=2.0
            )
            
            # Stop loss should be entry_price - (ATR * multiplier)
            expected_stop_loss = entry_price - (125.0 * 2.0)
            assert abs(stop_loss - expected_stop_loss) < 1.0
    
    def test_check_pyramiding_opportunity(self, trading_engine, sample_canslim_analysis):
        """Test pyramiding opportunity detection"""
        
        # Mock existing position
        existing_position = MagicMock()
        existing_position.symbol = 'RELIANCE'
        existing_position.entry_price = 2400.0
        existing_position.current_price = 2600.0  # 8.33% profit
        existing_position.position_size = 40
        
        trading_engine.portfolio.positions = [existing_position]
        
        # Check pyramiding opportunity
        can_pyramid = trading_engine.check_pyramiding_opportunity(
            symbol='RELIANCE',
            current_price=2700.0,
            canslim_analysis=sample_canslim_analysis
        )
        
        # Should allow pyramiding if stock is performing well
        assert isinstance(can_pyramid, bool)
    
    def test_calculate_pyramid_size(self, trading_engine):
        """Test pyramid position size calculation"""
        
        # Mock existing position
        existing_position = MagicMock()
        existing_position.position_size = 40
        existing_position.entry_price = 2400.0
        
        # Calculate pyramid size (should be smaller than original)
        pyramid_size = trading_engine.calculate_pyramid_size(
            existing_position=existing_position,
            new_entry_price=2700.0,
            capital=1000000
        )
        
        # Pyramid should be smaller than original position
        assert pyramid_size < existing_position.position_size
        assert pyramid_size > 0


class TestPositionManager:
    """Test cases for position management"""
    
    @pytest.fixture
    def position_manager(self):
        """Create PositionManager instance for testing"""
        from modules.trade_engine import PositionManager
        return PositionManager()
    
    def test_add_position(self, position_manager):
        """Test adding new position to portfolio"""
        
        from modules.trade_engine import Position
        
        position = Position(
            symbol='RELIANCE',
            entry_price=2500.0,
            position_size=40,
            stop_loss=2312.5,
            entry_date=datetime.now()
        )
        
        # Add position
        position_manager.add_position(position)
        
        # Assertions
        assert len(position_manager.positions) == 1
        assert position_manager.positions[0].symbol == 'RELIANCE'
    
    def test_update_position_price(self, position_manager):
        """Test updating position with current market price"""
        
        from modules.trade_engine import Position
        
        # Add position
        position = Position(
            symbol='RELIANCE',
            entry_price=2500.0,
            position_size=40,
            stop_loss=2312.5,
            entry_date=datetime.now()
        )
        position_manager.add_position(position)
        
        # Update price
        position_manager.update_position_price('RELIANCE', 2600.0)
        
        # Assertions
        updated_position = position_manager.get_position('RELIANCE')
        assert updated_position.current_price == 2600.0
        assert updated_position.unrealized_pnl > 0  # Should be profitable
    
    def test_check_stop_loss_triggers(self, position_manager):
        """Test stop loss trigger detection"""
        
        from modules.trade_engine import Position
        
        # Add position with stop loss
        position = Position(
            symbol='RELIANCE',
            entry_price=2500.0,
            position_size=40,
            stop_loss=2312.5,
            entry_date=datetime.now()
        )
        position_manager.add_position(position)
        
        # Update price below stop loss
        position_manager.update_position_price('RELIANCE', 2300.0)
        
        # Check triggers
        triggered_positions = position_manager.check_stop_loss_triggers()
        
        # Assertions
        assert len(triggered_positions) == 1
        assert triggered_positions[0].symbol == 'RELIANCE'
    
    def test_calculate_portfolio_risk(self, position_manager):
        """Test portfolio risk calculation"""
        
        from modules.trade_engine import Position
        
        # Add multiple positions
        positions = [
            Position('RELIANCE', 2500.0, 40, 2312.5, datetime.now()),
            Position('TCS', 3500.0, 28, 3237.5, datetime.now()),
            Position('INFY', 1500.0, 66, 1387.5, datetime.now())
        ]
        
        for position in positions:
            position_manager.add_position(position)
        
        # Calculate total risk
        total_risk = position_manager.calculate_portfolio_risk()
        
        # Assertions
        assert total_risk > 0
        # Total risk should be sum of individual position risks
        expected_risk = sum(pos.position_size * (pos.entry_price - pos.stop_loss) 
                          for pos in positions)
        assert abs(total_risk - expected_risk) < 1.0


class TestRiskManager:
    """Test cases for risk management"""
    
    @pytest.fixture
    def risk_manager(self, sample_config):
        """Create RiskManager instance for testing"""
        from modules.trade_engine import RiskManager
        return RiskManager()
    
    def test_validate_new_position_risk(self, risk_manager):
        """Test risk validation for new positions"""
        
        # Mock existing portfolio risk
        risk_manager.position_manager.calculate_portfolio_risk = MagicMock(return_value=50000)
        
        # Test new position within risk limits
        new_position_risk = 15000
        is_valid = risk_manager.validate_new_position_risk(
            new_position_risk=new_position_risk,
            max_portfolio_risk=100000
        )
        
        assert is_valid is True
        
        # Test new position exceeding risk limits
        new_position_risk = 60000  # Would exceed limit
        is_valid = risk_manager.validate_new_position_risk(
            new_position_risk=new_position_risk,
            max_portfolio_risk=100000
        )
        
        assert is_valid is False
    
    def test_check_position_correlation(self, risk_manager):
        """Test position correlation checking"""
        
        # Mock existing positions in same sector
        mock_positions = [
            MagicMock(symbol='RELIANCE', sector='Energy'),
            MagicMock(symbol='ONGC', sector='Energy')
        ]
        risk_manager.position_manager.positions = mock_positions
        
        # Check correlation for new energy sector stock
        correlation_risk = risk_manager.check_sector_concentration(
            new_symbol='IOC',
            new_sector='Energy',
            max_sector_allocation=0.3
        )
        
        # Should flag high sector concentration
        assert isinstance(correlation_risk, (bool, float))
    
    def test_calculate_var(self, risk_manager):
        """Test Value at Risk calculation"""
        
        # Mock portfolio data
        mock_portfolio_value = 500000
        mock_volatility = 0.02  # 2% daily volatility
        confidence_level = 0.95
        
        var = risk_manager.calculate_var(
            portfolio_value=mock_portfolio_value,
            volatility=mock_volatility,
            confidence_level=confidence_level,
            time_horizon=1
        )
        
        # VaR should be positive and reasonable
        assert var > 0
        assert var < mock_portfolio_value * 0.1  # Should be less than 10% of portfolio


class TestSellConditions:
    """Test cases for sell condition checking"""
    
    @pytest.fixture
    def sell_analyzer(self):
        """Create SellConditionAnalyzer instance for testing"""
        from modules.trade_engine import SellConditionAnalyzer
        return SellAnalyzer()
    
    def test_check_profit_target(self, sell_analyzer):
        """Test profit target sell condition"""
        
        from modules.trade_engine import Position
        
        position = Position(
            symbol='RELIANCE',
            entry_price=2500.0,
            position_size=40,
            stop_loss=2312.5,
            entry_date=datetime.now()
        )
        position.current_price = 2750.0  # 10% profit
        
        # Check profit target (8% target)
        should_sell = sell_analyzer.check_profit_target(position, target_percentage=0.08)
        
        assert should_sell is True
    
    def test_check_distribution_days(self, sell_analyzer):
        """Test distribution day sell condition"""
        
        from modules.trade_engine import Position
        
        position = Position(
            symbol='RELIANCE',
            entry_price=2500.0,
            position_size=40,
            stop_loss=2312.5,
            entry_date=datetime.now()
        )
        
        # Mock market data with high distribution days
        mock_market_data = {
            'distribution_days': 5,  # High distribution
            'trend': 'sideways'
        }
        
        should_sell = sell_analyzer.check_market_distribution(
            position, mock_market_data, max_distribution_days=4
        )
        
        assert should_sell is True
    
    def test_check_volume_dryup(self, sell_analyzer):
        """Test volume dry-up sell condition"""
        
        from modules.trade_engine import Position
        
        position = Position(
            symbol='RELIANCE',
            entry_price=2500.0,
            position_size=40,
            stop_loss=2312.5,
            entry_date=datetime.now()
        )
        
        # Mock volume data showing declining volume
        mock_volume_data = [1000000, 900000, 800000, 700000, 600000]  # Declining
        
        should_sell = sell_analyzer.check_volume_dryup(
            position, mock_volume_data, decline_threshold=0.4
        )
        
        # 40% volume decline should trigger sell
        assert should_sell is True


# TODO: Add tests for advanced order types (trailing stops, etc.)
# TODO: Add tests for tax-efficient selling (FIFO, LIFO)
# TODO: Add tests for multi-timeframe analysis
# TODO: Add tests for sector rotation strategies
