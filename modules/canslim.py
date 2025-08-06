"""
CANSLIM Jarvis 10x System - Core CANSLIM Analysis Module

Implements pure William O'Neil CANSLIM methodology for the Indian stock market.
No modifications to the original CANSLIM rules - strict adherence to proven framework.

CANSLIM Components:
C - Current Earnings: EPS growth > 25% YoY, trending up last 2 quarters
A - Annual Earnings: Annual EPS CAGR > 25% over last 3 years  
N - New: Price near 52-week high, new products/leadership/expansion
S - Supply/Demand: Breakout volume > 40% above 50-day average
L - Leader or Laggard: Relative Strength > 80, sector outperformance
I - Institutional Sponsorship: Increasing mutual fund holdings
M - Market Direction: Overall market trend confirmation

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
from .utils import ConfigManager, CalculationUtils
from .market_health import MarketDirectionAnalyzer


class CANSLIMRating(Enum):
    """CANSLIM component ratings"""
    EXCELLENT = "excellent"  # 90-100
    GOOD = "good"           # 75-89
    AVERAGE = "average"     # 50-74
    POOR = "poor"          # 25-49
    FAIL = "fail"          # 0-24


class TradeSignal(Enum):
    """Trade signal types"""
    STRONG_BUY = "strong_buy"
    BUY = "buy"
    PYRAMID = "pyramid"
    HOLD = "hold"
    SELL = "sell"
    STRONG_SELL = "strong_sell"


@dataclass
class CANSLIMScore:
    """Individual CANSLIM component score"""
    component: str
    score: float  # 0-100
    rating: CANSLIMRating
    reason: str
    data_points: Dict[str, Any]


@dataclass
class CANSLIMAnalysis:
    """Complete CANSLIM analysis result for a stock"""
    symbol: str
    company_name: str
    analysis_date: datetime
    
    # Individual component scores
    current_earnings: CANSLIMScore
    annual_earnings: CANSLIMScore
    new_factor: CANSLIMScore
    supply_demand: CANSLIMScore
    leadership: CANSLIMScore
    institutional: CANSLIMScore
    market_direction: CANSLIMScore
    
    # Overall metrics
    composite_score: float  # 0-100
    overall_rating: CANSLIMRating
    trade_signal: TradeSignal
    confidence_level: float  # 0-100
    
    # Trading parameters
    entry_price: float
    stop_loss: float
    position_size: int
    pyramid_levels: List[float]
    
    # AI-generated reasoning
    analysis_summary: str
    risk_factors: List[str]
    catalyst_factors: List[str]


class CANSLIMAnalyzer:
    """
    Core CANSLIM analysis engine implementing William O'Neil's methodology.
    
    Analyzes stocks against all 7 CANSLIM criteria and generates
    actionable buy/sell/pyramid signals with detailed reasoning.
    """
    
    def __init__(self):
        """Initialize CANSLIM analyzer with configuration"""
        self.config = ConfigManager()
        self.calc_utils = CalculationUtils()
        self.market_analyzer = MarketDirectionAnalyzer()
        self.logger = logging.getLogger(__name__)
        
        # Load CANSLIM thresholds from config
        self.thresholds = self._load_canslim_thresholds()
        
        # Cache for market direction (updated daily)
        self.market_direction_cache = None
        self.market_cache_date = None
    
    def _load_canslim_thresholds(self) -> Dict[str, Any]:
        """Load CANSLIM threshold values from configuration"""
        # TODO: Load from config.yaml
        return {
            "current_earnings": {
                "min_eps_growth": 0.25,  # 25%
                "quarters_trending": 2
            },
            "annual_earnings": {
                "min_cagr": 0.25,  # 25%
                "years_back": 3
            },
            "new_factor": {
                "high_threshold": 0.15  # Within 15% of 52-week high
            },
            "supply_demand": {
                "volume_threshold": 1.4,  # 40% above average
                "min_volume": 100000
            },
            "leadership": {
                "min_rs": 80,  # Relative Strength > 80
                "sector_outperformance": 0.05  # 5% outperformance
            },
            "institutional": {
                "min_holding": 0.05,  # 5% minimum
                "growth_threshold": 0.02  # 2% growth in holdings
            },
            "market_direction": {
                "max_distribution_days": 5
            }
        }
    
    async def analyze_stock(self, symbol: str, price_data: pd.DataFrame, 
                           fundamental_data: Dict[str, Any],
                           volume_data: pd.DataFrame,
                           institutional_data: Dict[str, Any] = None) -> CANSLIMAnalysis:
        """
        Perform complete CANSLIM analysis on a single stock.
        
        Args:
            symbol: Stock symbol
            price_data: Historical price/OHLC data
            fundamental_data: Fundamental metrics (EPS, growth rates, etc.)
            volume_data: Volume and trading data
            institutional_data: Institutional holdings data
            
        Returns:
            Complete CANSLIM analysis with scores and trade signals
        """
        analysis_date = datetime.now()
        
        try:
            # Analyze each CANSLIM component
            current_earnings = await self._analyze_current_earnings(symbol, fundamental_data)
            annual_earnings = await self._analyze_annual_earnings(symbol, fundamental_data)
            new_factor = await self._analyze_new_factor(symbol, price_data, fundamental_data)
            supply_demand = await self._analyze_supply_demand(symbol, price_data, volume_data)
            leadership = await self._analyze_leadership(symbol, price_data, fundamental_data)
            institutional = await self._analyze_institutional(symbol, institutional_data)
            market_direction = await self._get_market_direction()
            
            # Calculate composite score and overall rating
            composite_score = self._calculate_composite_score([
                current_earnings, annual_earnings, new_factor, supply_demand,
                leadership, institutional, market_direction
            ])
            
            overall_rating = self._determine_overall_rating(composite_score)
            trade_signal = self._determine_trade_signal(composite_score, [
                current_earnings, annual_earnings, new_factor, supply_demand,
                leadership, institutional, market_direction
            ])
            
            confidence_level = self._calculate_confidence_level(composite_score, market_direction)
            
            # Calculate trading parameters
            current_price = price_data['close'].iloc[-1] if not price_data.empty else 0
            entry_price, stop_loss, position_size = self._calculate_trading_parameters(
                current_price, composite_score
            )
            pyramid_levels = self._calculate_pyramid_levels(entry_price)
            
            # Generate AI analysis summary
            analysis_summary = await self._generate_analysis_summary(
                symbol, [current_earnings, annual_earnings, new_factor, supply_demand,
                        leadership, institutional, market_direction]
            )
            
            # Identify risk and catalyst factors
            risk_factors = self._identify_risk_factors([
                current_earnings, annual_earnings, new_factor, supply_demand,
                leadership, institutional, market_direction
            ])
            catalyst_factors = self._identify_catalyst_factors([
                current_earnings, annual_earnings, new_factor, supply_demand,
                leadership, institutional, market_direction
            ])
            
            return CANSLIMAnalysis(
                symbol=symbol,
                company_name=fundamental_data.get('company_name', symbol),
                analysis_date=analysis_date,
                current_earnings=current_earnings,
                annual_earnings=annual_earnings,
                new_factor=new_factor,
                supply_demand=supply_demand,
                leadership=leadership,
                institutional=institutional,
                market_direction=market_direction,
                composite_score=composite_score,
                overall_rating=overall_rating,
                trade_signal=trade_signal,
                confidence_level=confidence_level,
                entry_price=entry_price,
                stop_loss=stop_loss,
                position_size=position_size,
                pyramid_levels=pyramid_levels,
                analysis_summary=analysis_summary,
                risk_factors=risk_factors,
                catalyst_factors=catalyst_factors
            )
            
        except Exception as e:
            self.logger.error(f"Error analyzing {symbol}: {e}")
            # Return failed analysis
            return self._create_failed_analysis(symbol, str(e))
    
    async def _analyze_current_earnings(self, symbol: str, fundamental_data: Dict[str, Any]) -> CANSLIMScore:
        """
        Analyze C - Current Earnings component.
        
        Requirements:
        - EPS growth > 25% YoY
        - Last 2 quarters trending up
        """
        try:
            # Extract EPS data
            current_eps = fundamental_data.get('current_eps', 0)
            previous_eps = fundamental_data.get('previous_year_eps', 0)
            q1_eps = fundamental_data.get('q1_eps', 0)
            q2_eps = fundamental_data.get('q2_eps', 0)
            
            # Calculate EPS growth
            eps_growth = 0
            if previous_eps != 0:
                eps_growth = (current_eps - previous_eps) / abs(previous_eps)
            
            # Check quarterly trend
            quarterly_trend = q2_eps > q1_eps if q1_eps != 0 and q2_eps != 0 else False
            
            # Calculate score
            score = 0
            reason_parts = []
            
            # Score based on EPS growth
            min_growth = self.thresholds['current_earnings']['min_eps_growth']
            if eps_growth >= min_growth:
                growth_score = min(100, (eps_growth / min_growth) * 70)
                score += growth_score
                reason_parts.append(f"EPS growth {eps_growth:.1%} exceeds {min_growth:.1%}")
            else:
                reason_parts.append(f"EPS growth {eps_growth:.1%} below required {min_growth:.1%}")
            
            # Score based on quarterly trend
            if quarterly_trend:
                score += 30
                reason_parts.append("Quarterly EPS trending upward")
            else:
                reason_parts.append("Quarterly EPS not trending upward")
            
            # Determine rating
            rating = self._score_to_rating(score)
            reason = "; ".join(reason_parts)
            
            data_points = {
                'current_eps': current_eps,
                'previous_eps': previous_eps,
                'eps_growth': eps_growth,
                'q1_eps': q1_eps,
                'q2_eps': q2_eps,
                'quarterly_trend': quarterly_trend
            }
            
            return CANSLIMScore(
                component="Current Earnings",
                score=score,
                rating=rating,
                reason=reason,
                data_points=data_points
            )
            
        except Exception as e:
            self.logger.error(f"Error analyzing current earnings for {symbol}: {e}")
            return self._create_failed_component_score("Current Earnings", str(e))
    
    async def _analyze_annual_earnings(self, symbol: str, fundamental_data: Dict[str, Any]) -> CANSLIMScore:
        """
        Analyze A - Annual Earnings component.
        
        Requirements:
        - Annual EPS CAGR > 25% over last 3 years
        """
        # TODO: Implement annual earnings analysis
        # Extract 3-year EPS history
        # Calculate CAGR
        # Score based on CAGR vs threshold
        pass
    
    async def _analyze_new_factor(self, symbol: str, price_data: pd.DataFrame, 
                                 fundamental_data: Dict[str, Any]) -> CANSLIMScore:
        """
        Analyze N - New Factor component.
        
        Requirements:
        - Price within 15% of 52-week high
        - New products, leadership, or expansion
        """
        # TODO: Implement new factor analysis
        # Calculate distance from 52-week high
        # Check for corporate announcements/news
        # Score based on price action and news
        pass
    
    async def _analyze_supply_demand(self, symbol: str, price_data: pd.DataFrame,
                                   volume_data: pd.DataFrame) -> CANSLIMScore:
        """
        Analyze S - Supply/Demand component.
        
        Requirements:
        - Breakout volume > 40% above 50-day average
        - Preferably low float
        """
        # TODO: Implement supply/demand analysis
        # Calculate volume ratios
        # Identify breakout patterns
        # Score based on volume and price action
        pass
    
    async def _analyze_leadership(self, symbol: str, price_data: pd.DataFrame,
                                fundamental_data: Dict[str, Any]) -> CANSLIMScore:
        """
        Analyze L - Leader or Laggard component.
        
        Requirements:
        - Relative Strength > 80
        - Outperforming sector index
        """
        # TODO: Implement leadership analysis
        # Calculate relative strength vs market
        # Compare to sector performance
        # Score based on leadership metrics
        pass
    
    async def _analyze_institutional(self, symbol: str, 
                                   institutional_data: Dict[str, Any]) -> CANSLIMScore:
        """
        Analyze I - Institutional Sponsorship component.
        
        Requirements:
        - Mutual fund holdings increasing last 2 quarters
        - Minimum institutional ownership threshold
        """
        # TODO: Implement institutional analysis
        # Analyze holdings changes
        # Check for new institutional investors
        # Score based on institutional interest
        pass
    
    async def _get_market_direction(self) -> CANSLIMScore:
        """
        Get M - Market Direction component.
        
        Uses cached market analysis updated daily.
        """
        # Check if we need to update market direction
        today = datetime.now().date()
        if self.market_cache_date != today or self.market_direction_cache is None:
            self.market_direction_cache = await self.market_analyzer.analyze_market_direction()
            self.market_cache_date = today
        
        return self.market_direction_cache
    
    def _calculate_composite_score(self, component_scores: List[CANSLIMScore]) -> float:
        """Calculate weighted composite CANSLIM score"""
        # TODO: Implement weighted scoring
        # Different weights for different components
        # Market direction should have higher weight
        
        if not component_scores:
            return 0.0
        
        # Simple average for now (should be weighted)
        total_score = sum(score.score for score in component_scores)
        return total_score / len(component_scores)
    
    def _determine_overall_rating(self, composite_score: float) -> CANSLIMRating:
        """Determine overall CANSLIM rating from composite score"""
        return self._score_to_rating(composite_score)
    
    def _determine_trade_signal(self, composite_score: float, 
                               component_scores: List[CANSLIMScore]) -> TradeSignal:
        """Determine trade signal based on CANSLIM analysis"""
        # TODO: Implement sophisticated signal logic
        # Consider individual component strengths
        # Factor in market direction heavily
        # Check for specific buy/sell patterns
        
        if composite_score >= 85:
            return TradeSignal.STRONG_BUY
        elif composite_score >= 70:
            return TradeSignal.BUY
        elif composite_score >= 55:
            return TradeSignal.HOLD
        elif composite_score >= 40:
            return TradeSignal.SELL
        else:
            return TradeSignal.STRONG_SELL
    
    def _calculate_confidence_level(self, composite_score: float, 
                                   market_direction: CANSLIMScore) -> float:
        """Calculate confidence level for the analysis"""
        # TODO: Implement confidence calculation
        # Factor in data quality, market direction, component agreement
        
        base_confidence = composite_score
        
        # Boost confidence if market direction is positive
        if market_direction.score >= 70:
            base_confidence *= 1.1
        elif market_direction.score <= 30:
            base_confidence *= 0.8
        
        return min(100.0, base_confidence)
    
    def _calculate_trading_parameters(self, current_price: float, 
                                    composite_score: float) -> Tuple[float, float, int]:
        """Calculate entry price, stop loss, and position size"""
        # TODO: Implement position sizing algorithm
        # Use risk per trade from config
        # Calculate stop loss based on technical levels
        
        entry_price = current_price
        stop_loss = current_price * (1 - self.config.get('trading.stop_loss_percentage', 0.075))
        
        # Position sizing based on risk
        capital = self.config.get('trading.capital', 1000000)
        risk_per_trade = self.config.get('trading.risk_per_trade', 0.02)
        
        risk_amount = capital * risk_per_trade
        price_risk = entry_price - stop_loss
        
        position_size = int(risk_amount / price_risk) if price_risk > 0 else 0
        
        return entry_price, stop_loss, position_size
    
    def _calculate_pyramid_levels(self, entry_price: float) -> List[float]:
        """Calculate pyramiding levels for position additions"""
        # TODO: Implement pyramid level calculation
        # Typically 2-2.5% above each buy point
        
        pyramid_percentage = self.config.get('trading.pyramid_trigger', 0.025)
        
        levels = []
        for i in range(1, 4):  # Up to 3 pyramid levels
            level = entry_price * (1 + pyramid_percentage * i)
            levels.append(round(level, 2))
        
        return levels
    
    async def _generate_analysis_summary(self, symbol: str, 
                                       component_scores: List[CANSLIMScore]) -> str:
        """Generate AI-powered analysis summary"""
        # TODO: Integrate with AI analyst module
        # Create narrative explanation of CANSLIM analysis
        # Highlight key strengths and weaknesses
        
        return f"CANSLIM analysis for {symbol} - Placeholder summary"
    
    def _identify_risk_factors(self, component_scores: List[CANSLIMScore]) -> List[str]:
        """Identify key risk factors from component analysis"""
        # TODO: Implement risk factor identification
        # Look for weak components
        # Identify market/sector risks
        
        risks = []
        for score in component_scores:
            if score.rating in [CANSLIMRating.POOR, CANSLIMRating.FAIL]:
                risks.append(f"Weak {score.component}: {score.reason}")
        
        return risks
    
    def _identify_catalyst_factors(self, component_scores: List[CANSLIMScore]) -> List[str]:
        """Identify positive catalyst factors"""
        # TODO: Implement catalyst identification
        # Look for strong components
        # Identify growth drivers
        
        catalysts = []
        for score in component_scores:
            if score.rating in [CANSLIMRating.EXCELLENT, CANSLIMRating.GOOD]:
                catalysts.append(f"Strong {score.component}: {score.reason}")
        
        return catalysts
    
    def _score_to_rating(self, score: float) -> CANSLIMRating:
        """Convert numeric score to CANSLIM rating"""
        if score >= 90:
            return CANSLIMRating.EXCELLENT
        elif score >= 75:
            return CANSLIMRating.GOOD
        elif score >= 50:
            return CANSLIMRating.AVERAGE
        elif score >= 25:
            return CANSLIMRating.POOR
        else:
            return CANSLIMRating.FAIL
    
    def _create_failed_analysis(self, symbol: str, error_message: str) -> CANSLIMAnalysis:
        """Create failed analysis result for error cases"""
        # TODO: Create minimal analysis object for failed cases
        pass
    
    def _create_failed_component_score(self, component: str, error_message: str) -> CANSLIMScore:
        """Create failed component score for error cases"""
        return CANSLIMScore(
            component=component,
            score=0.0,
            rating=CANSLIMRating.FAIL,
            reason=f"Analysis failed: {error_message}",
            data_points={}
        )


class CANSLIMScreener:
    """High-level CANSLIM screening for multiple stocks"""
    
    def __init__(self):
        """Initialize screener"""
        self.analyzer = CANSLIMAnalyzer()
        self.logger = logging.getLogger(__name__)
    
    async def screen_market(self, stock_universe: List[str]) -> List[CANSLIMAnalysis]:
        """
        Screen entire market/stock universe for CANSLIM opportunities.
        
        Args:
            stock_universe: List of stock symbols to analyze
            
        Returns:
            List of CANSLIM analyses sorted by composite score
        """
        # TODO: Implement market-wide screening
        # Parallel processing for performance
        # Filter and rank results
        # Return top opportunities
        pass
    
    async def get_top_canslim_picks(self, limit: int = 20) -> List[CANSLIMAnalysis]:
        """Get top CANSLIM stock picks"""
        # TODO: Screen market and return top picks
        pass


# Export main classes
__all__ = [
    'CANSLIMAnalyzer',
    'CANSLIMScreener', 
    'CANSLIMAnalysis',
    'CANSLIMScore',
    'CANSLIMRating',
    'TradeSignal'
]
