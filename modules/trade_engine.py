"""
CANSLIM Jarvis 10x System - Trading Engine Module

Implements position sizing, stop loss management, pyramiding, and sell rules
based on CANSLIM methodology and risk management principles.

Features:
- Dynamic position sizing based on risk per trade
- Automatic stop loss calculation and adjustment
- Pyramiding logic for adding to winning positions
- Sell signal generation (profit targets, stop losses, trend reversal)
- Portfolio-level risk management

Author: CANSLIM Jarvis 10x System
Version: 1.0.0
"""

import pandas as pd
import numpy as np
import logging
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum

# Local imports (to be implemented)
from .utils import ConfigManager, RiskCalculator
from .canslim import CANSLIMAnalysis, TradeSignal


class PositionType(Enum):
    """Types of position actions"""
    NEW_POSITION = "new_position"
    PYRAMID_ADD = "pyramid_add"
    PARTIAL_SELL = "partial_sell"
    FULL_SELL = "full_sell"
    STOP_LOSS = "stop_loss"


class SellReason(Enum):
    """Reasons for selling positions"""
    STOP_LOSS = "stop_loss"
    PROFIT_TARGET = "profit_target"
    TIME_BASED = "time_based"
    TREND_REVERSAL = "trend_reversal"
    RELATIVE_STRENGTH = "relative_strength"
    VOLUME_DRY_UP = "volume_dry_up"
    CANSLIM_DETERIORATION = "canslim_deterioration"


@dataclass
class Position:
    """Represents a trading position"""
    symbol: str
    company_name: str
    entry_date: datetime
    entry_price: float
    quantity: int
    current_price: float
    stop_loss: float
    pyramid_levels: List[float]
    max_position_size: int
    
    # Performance metrics
    unrealized_pnl: float
    unrealized_pnl_pct: float
    days_held: int
    max_profit: float
    max_drawdown: float
    
    # Risk metrics
    position_value: float
    risk_amount: float
    risk_percentage: float
    
    # CANSLIM tracking
    last_canslim_score: float
    canslim_trend: str  # "improving", "stable", "deteriorating"


@dataclass
class TradeRecommendation:
    """Trading recommendation with detailed parameters"""
    symbol: str
    action: PositionType
    signal_strength: TradeSignal
    
    # Trade parameters
    recommended_price: float
    quantity: int
    stop_loss: float
    profit_target: Optional[float]
    
    # Risk metrics
    risk_amount: float
    risk_percentage: float
    reward_risk_ratio: float
    
    # Timing and conditions
    valid_until: datetime
    market_conditions: Dict[str, Any]
    
    # Reasoning
    reason: str
    canslim_analysis: CANSLIMAnalysis
    confidence_score: float


class TradingEngine:
    """
    Core trading engine implementing CANSLIM position management.
    
    Handles all aspects of trade execution logic:
    - Position sizing calculations
    - Stop loss management and trailing
    - Pyramiding decisions
    - Sell signal generation
    - Portfolio risk management
    """
    
    def __init__(self):
        """Initialize trading engine with configuration"""
        self.config = ConfigManager()
        self.risk_calc = RiskCalculator()
        self.logger = logging.getLogger(__name__)
        
        # Load trading parameters from config
        self.trading_params = self._load_trading_parameters()
        
        # Portfolio tracking
        self.positions: Dict[str, Position] = {}
        self.trade_history: List[TradeRecommendation] = []
        
        # Risk management
        self.total_capital = self.trading_params['capital']
        self.max_portfolio_risk = self.trading_params['max_portfolio_risk']
        self.max_positions = self.trading_params['max_positions']
    
    def _load_trading_parameters(self) -> Dict[str, Any]:
        """Load trading parameters from configuration"""
        return {
            'capital': self.config.get('trading.capital', 1000000),
            'risk_per_trade': self.config.get('trading.risk_per_trade', 0.02),
            'max_portfolio_risk': self.config.get('trading.max_portfolio_risk', 0.06),
            'max_positions': self.config.get('trading.max_positions', 20),
            'stop_loss_pct': self.config.get('trading.stop_loss_percentage', 0.075),
            'profit_target_pct': self.config.get('trading.profit_target', 0.25),
            'pyramid_trigger': self.config.get('trading.pyramid_trigger', 0.025),
            'pyramid_percentage': self.config.get('trading.pyramid_percentage', 0.25),
            'max_holding_period': self.config.get('trading.max_holding_period', 56),
            'trailing_stop_trigger': self.config.get('trading.trailing_stop_trigger', 0.15),
            'trailing_stop_distance': self.config.get('trading.trailing_stop_distance', 0.08)
        }
    
    def generate_trade_recommendation(self, canslim_analysis: CANSLIMAnalysis,
                                    current_price: float,
                                    existing_position: Optional[Position] = None) -> Optional[TradeRecommendation]:
        """
        Generate trade recommendation based on CANSLIM analysis.
        
        Args:
            canslim_analysis: Complete CANSLIM analysis result
            current_price: Current market price
            existing_position: Existing position if any
            
        Returns:
            Trade recommendation or None if no action recommended
        """
        try:
            symbol = canslim_analysis.symbol
            
            # Check if we already have a position
            if existing_position:
                return self._evaluate_existing_position(canslim_analysis, current_price, existing_position)
            else:
                return self._evaluate_new_position(canslim_analysis, current_price)
                
        except Exception as e:
            self.logger.error(f"Error generating trade recommendation for {canslim_analysis.symbol}: {e}")
            return None
    
    def _evaluate_new_position(self, canslim_analysis: CANSLIMAnalysis,
                              current_price: float) -> Optional[TradeRecommendation]:
        """Evaluate whether to open a new position"""
        
        # Check trade signal strength
        if canslim_analysis.trade_signal not in [TradeSignal.STRONG_BUY, TradeSignal.BUY]:
            return None
        
        # Check portfolio capacity
        if len(self.positions) >= self.max_positions:
            self.logger.warning("Portfolio at maximum position capacity")
            return None
        
        # Check overall portfolio risk
        current_portfolio_risk = self._calculate_portfolio_risk()
        if current_portfolio_risk >= self.max_portfolio_risk:
            self.logger.warning("Portfolio at maximum risk capacity")
            return None
        
        # Calculate position parameters
        entry_price = current_price
        stop_loss = self._calculate_stop_loss(entry_price, canslim_analysis)
        quantity = self._calculate_position_size(entry_price, stop_loss)
        
        if quantity <= 0:
            return None
        
        # Calculate risk metrics
        risk_amount = (entry_price - stop_loss) * quantity
        risk_percentage = risk_amount / self.total_capital
        
        # Calculate profit target and reward/risk ratio
        profit_target = entry_price * (1 + self.trading_params['profit_target_pct'])
        reward_risk_ratio = ((profit_target - entry_price) / (entry_price - stop_loss)) if entry_price > stop_loss else 0
        
        # Generate recommendation
        return TradeRecommendation(
            symbol=canslim_analysis.symbol,
            action=PositionType.NEW_POSITION,
            signal_strength=canslim_analysis.trade_signal,
            recommended_price=entry_price,
            quantity=quantity,
            stop_loss=stop_loss,
            profit_target=profit_target,
            risk_amount=risk_amount,
            risk_percentage=risk_percentage,
            reward_risk_ratio=reward_risk_ratio,
            valid_until=datetime.now() + timedelta(days=1),
            market_conditions=self._get_market_conditions(),
            reason=self._generate_buy_reason(canslim_analysis),
            canslim_analysis=canslim_analysis,
            confidence_score=canslim_analysis.confidence_level
        )
    
    def _evaluate_existing_position(self, canslim_analysis: CANSLIMAnalysis,
                                   current_price: float,
                                   position: Position) -> Optional[TradeRecommendation]:
        """Evaluate existing position for pyramid, hold, or sell"""
        
        # Update position with current price
        updated_position = self._update_position_metrics(position, current_price)
        
        # Check for sell conditions first
        sell_recommendation = self._check_sell_conditions(updated_position, canslim_analysis)
        if sell_recommendation:
            return sell_recommendation
        
        # Check for pyramid opportunities
        pyramid_recommendation = self._check_pyramid_conditions(updated_position, canslim_analysis, current_price)
        if pyramid_recommendation:
            return pyramid_recommendation
        
        # No action recommended (hold)
        return None
    
    def _calculate_position_size(self, entry_price: float, stop_loss: float) -> int:
        """
        Calculate position size based on risk per trade.
        
        Formula: position_size = (capital * risk_per_trade) / (entry_price - stop_loss)
        """
        if entry_price <= stop_loss:
            return 0
        
        risk_amount = self.total_capital * self.trading_params['risk_per_trade']
        price_risk = entry_price - stop_loss
        
        position_size = int(risk_amount / price_risk)
        
        # Ensure position doesn't exceed maximum position value
        max_position_value = self.total_capital * 0.1  # Max 10% in single position
        max_quantity = int(max_position_value / entry_price)
        
        return min(position_size, max_quantity)
    
    def _calculate_stop_loss(self, entry_price: float, canslim_analysis: CANSLIMAnalysis) -> float:
        """Calculate stop loss based on technical and percentage rules"""
        
        # Default percentage-based stop loss
        percentage_stop = entry_price * (1 - self.trading_params['stop_loss_pct'])
        
        # TODO: Implement technical stop loss calculation
        # - Support and resistance levels
        # - Moving average levels
        # - Volatility-based stops
        
        # For now, use percentage-based stop loss
        return round(percentage_stop, 2)
    
    def _check_sell_conditions(self, position: Position, canslim_analysis: CANSLIMAnalysis) -> Optional[TradeRecommendation]:
        """Check various sell conditions for existing position"""
        
        # 1. Stop loss triggered
        if position.current_price <= position.stop_loss:
            return self._create_sell_recommendation(
                position, PositionType.STOP_LOSS, SellReason.STOP_LOSS,
                "Stop loss triggered"
            )
        
        # 2. Profit target reached (if held < 8 weeks)
        if (position.unrealized_pnl_pct >= self.trading_params['profit_target_pct'] and 
            position.days_held < self.trading_params['max_holding_period']):
            return self._create_sell_recommendation(
                position, PositionType.FULL_SELL, SellReason.PROFIT_TARGET,
                f"Profit target of {self.trading_params['profit_target_pct']:.1%} reached in {position.days_held} days"
            )
        
        # 3. Maximum holding period exceeded
        if position.days_held >= self.trading_params['max_holding_period']:
            return self._create_sell_recommendation(
                position, PositionType.FULL_SELL, SellReason.TIME_BASED,
                f"Maximum holding period of {self.trading_params['max_holding_period']} days reached"
            )
        
        # 4. CANSLIM deterioration
        if (canslim_analysis.composite_score < 40 and 
            position.last_canslim_score > canslim_analysis.composite_score):
            return self._create_sell_recommendation(
                position, PositionType.FULL_SELL, SellReason.CANSLIM_DETERIORATION,
                f"CANSLIM score deteriorated from {position.last_canslim_score:.1f} to {canslim_analysis.composite_score:.1f}"
            )
        
        # 5. Market trend reversal (check market direction score)
        if canslim_analysis.market_direction.score < 30:
            return self._create_sell_recommendation(
                position, PositionType.FULL_SELL, SellReason.TREND_REVERSAL,
                "Major market trend reversal detected"
            )
        
        return None
    
    def _check_pyramid_conditions(self, position: Position, canslim_analysis: CANSLIMAnalysis,
                                 current_price: float) -> Optional[TradeRecommendation]:
        """Check conditions for adding to existing position (pyramiding)"""
        
        # Check if we have room for more shares
        if position.quantity >= position.max_position_size:
            return None
        
        # Check if current price is at pyramid level
        next_pyramid_level = None
        for level in position.pyramid_levels:
            if current_price >= level and position.entry_price < level:
                next_pyramid_level = level
                break
        
        if not next_pyramid_level:
            return None
        
        # Ensure CANSLIM score is still strong
        if canslim_analysis.composite_score < 70:
            return None
        
        # Calculate pyramid quantity (typically 20-25% of original position)
        pyramid_quantity = int(position.quantity * self.trading_params['pyramid_percentage'])
        
        if pyramid_quantity <= 0:
            return None
        
        # Calculate new stop loss for entire position
        new_stop_loss = self._calculate_pyramid_stop_loss(position, current_price, pyramid_quantity)
        
        return TradeRecommendation(
            symbol=position.symbol,
            action=PositionType.PYRAMID_ADD,
            signal_strength=TradeSignal.PYRAMID,
            recommended_price=current_price,
            quantity=pyramid_quantity,
            stop_loss=new_stop_loss,
            profit_target=None,
            risk_amount=(current_price - new_stop_loss) * pyramid_quantity,
            risk_percentage=((current_price - new_stop_loss) * pyramid_quantity) / self.total_capital,
            reward_risk_ratio=0,  # Calculate based on new position
            valid_until=datetime.now() + timedelta(hours=4),
            market_conditions=self._get_market_conditions(),
            reason=f"Pyramid opportunity at {current_price:.2f} (level: {next_pyramid_level:.2f})",
            canslim_analysis=canslim_analysis,
            confidence_score=canslim_analysis.confidence_level
        )
    
    def _calculate_pyramid_stop_loss(self, position: Position, pyramid_price: float, pyramid_quantity: int) -> float:
        """Calculate new stop loss for pyramided position"""
        
        # Calculate weighted average entry price
        total_quantity = position.quantity + pyramid_quantity
        total_cost = (position.entry_price * position.quantity) + (pyramid_price * pyramid_quantity)
        weighted_avg_entry = total_cost / total_quantity
        
        # New stop loss typically 3-5% below weighted average
        new_stop_loss = weighted_avg_entry * (1 - 0.04)  # 4% below weighted average
        
        # Ensure new stop loss is not below current stop loss
        return max(new_stop_loss, position.stop_loss)
    
    def _create_sell_recommendation(self, position: Position, action: PositionType,
                                   reason: SellReason, description: str) -> TradeRecommendation:
        """Create sell recommendation for existing position"""
        
        return TradeRecommendation(
            symbol=position.symbol,
            action=action,
            signal_strength=TradeSignal.SELL,
            recommended_price=position.current_price,
            quantity=position.quantity,
            stop_loss=0,  # Not applicable for sell
            profit_target=None,
            risk_amount=0,
            risk_percentage=0,
            reward_risk_ratio=0,
            valid_until=datetime.now() + timedelta(hours=1),
            market_conditions=self._get_market_conditions(),
            reason=f"{reason.value}: {description}",
            canslim_analysis=None,
            confidence_score=90.0  # High confidence on risk management sells
        )
    
    def _update_position_metrics(self, position: Position, current_price: float) -> Position:
        """Update position metrics with current price"""
        
        # Calculate P&L
        unrealized_pnl = (current_price - position.entry_price) * position.quantity
        unrealized_pnl_pct = (current_price - position.entry_price) / position.entry_price
        
        # Calculate days held
        days_held = (datetime.now() - position.entry_date).days
        
        # Update position metrics
        position.current_price = current_price
        position.unrealized_pnl = unrealized_pnl
        position.unrealized_pnl_pct = unrealized_pnl_pct
        position.days_held = days_held
        position.position_value = current_price * position.quantity
        
        # Update max profit/drawdown tracking
        if unrealized_pnl > position.max_profit:
            position.max_profit = unrealized_pnl
        
        drawdown_from_peak = position.max_profit - unrealized_pnl
        if drawdown_from_peak > position.max_drawdown:
            position.max_drawdown = drawdown_from_peak
        
        return position
    
    def _calculate_portfolio_risk(self) -> float:
        """Calculate current portfolio risk as percentage of capital"""
        total_risk = 0
        
        for position in self.positions.values():
            position_risk = (position.entry_price - position.stop_loss) * position.quantity
            total_risk += position_risk
        
        return total_risk / self.total_capital
    
    def _get_market_conditions(self) -> Dict[str, Any]:
        """Get current market conditions for context"""
        # TODO: Implement market condition assessment
        # - VIX level
        # - Market trend
        # - Sector rotation
        # - FII/DII flows
        
        return {
            'market_trend': 'uptrend',  # Placeholder
            'volatility': 'moderate',
            'sector_rotation': 'technology_leading'
        }
    
    def _generate_buy_reason(self, canslim_analysis: CANSLIMAnalysis) -> str:
        """Generate human-readable reason for buy recommendation"""
        
        strong_components = []
        for component_name, score in [
            ('C', canslim_analysis.current_earnings.score),
            ('A', canslim_analysis.annual_earnings.score),
            ('N', canslim_analysis.new_factor.score),
            ('S', canslim_analysis.supply_demand.score),
            ('L', canslim_analysis.leadership.score),
            ('I', canslim_analysis.institutional.score),
            ('M', canslim_analysis.market_direction.score)
        ]:
            if score >= 75:
                strong_components.append(component_name)
        
        reason = f"CANSLIM Score: {canslim_analysis.composite_score:.1f}/100. "
        reason += f"Strong in: {', '.join(strong_components)}. "
        reason += f"Signal: {canslim_analysis.trade_signal.value}."
        
        return reason
    
    def get_portfolio_summary(self) -> Dict[str, Any]:
        """Get comprehensive portfolio summary"""
        # TODO: Implement portfolio summary
        # - Total P&L
        # - Risk metrics
        # - Position breakdown
        # - Performance statistics
        
        total_value = sum(pos.position_value for pos in self.positions.values())
        total_pnl = sum(pos.unrealized_pnl for pos in self.positions.values())
        total_risk = self._calculate_portfolio_risk()
        
        return {
            'total_positions': len(self.positions),
            'total_portfolio_value': total_value,
            'total_unrealized_pnl': total_pnl,
            'portfolio_risk_percentage': total_risk * 100,
            'available_capacity': self.max_positions - len(self.positions),
            'capital_utilization': (total_value / self.total_capital) * 100
        }


class RiskManager:
    """Specialized risk management utilities"""
    
    def __init__(self):
        """Initialize risk manager"""
        self.logger = logging.getLogger(__name__)
    
    def validate_trade_risk(self, recommendation: TradeRecommendation, 
                           current_portfolio_risk: float) -> bool:
        """Validate if trade meets risk management criteria"""
        # TODO: Implement comprehensive risk validation
        # - Position size limits
        # - Correlation limits
        # - Sector concentration limits
        # - Overall portfolio risk limits
        
        return True
    
    def calculate_position_correlation(self, symbol: str, 
                                     existing_positions: Dict[str, Position]) -> float:
        """Calculate correlation with existing positions"""
        # TODO: Implement correlation calculation
        # Prevent over-concentration in correlated stocks
        
        return 0.0


# Export main classes
__all__ = [
    'TradingEngine',
    'RiskManager',
    'TradeRecommendation',
    'Position',
    'PositionType',
    'SellReason'
]
