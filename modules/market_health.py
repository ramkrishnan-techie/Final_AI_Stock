"""
CANSLIM Jarvis 10x System - Market Health and Direction Module

Analyzes overall market direction and health using CANSLIM market direction rules.
Implements distribution day counting, follow-through day detection, and market stage analysis.

Features:
- Market trend detection (uptrend, correction, bear market)
- Distribution day tracking and analysis
- Follow-through day identification
- Market stage classification
- Risk level assessment
- Institutional flow analysis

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
from .utils import ConfigManager, MarketCalculations
from .canslim import CANSLIMScore, CANSLIMRating


class MarketTrend(Enum):
    """Market trend classifications"""
    CONFIRMED_UPTREND = "confirmed_uptrend"
    UPTREND_UNDER_PRESSURE = "uptrend_under_pressure"
    MARKET_CORRECTION = "market_correction"
    BEAR_MARKET = "bear_market"
    RALLY_ATTEMPT = "rally_attempt"


class MarketStage(Enum):
    """Market cycle stages"""
    EARLY_STAGE = "early_stage"
    MIDDLE_STAGE = "middle_stage"
    LATE_STAGE = "late_stage"
    DISTRIBUTION_STAGE = "distribution_stage"


class RiskLevel(Enum):
    """Risk level for new purchases"""
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    VERY_HIGH = "very_high"


@dataclass
class DistributionDay:
    """Individual distribution day record"""
    date: datetime
    index_name: str
    price_decline: float  # Percentage decline
    volume_increase: float  # Volume vs 50-day average
    significance: float  # 0-100 score


@dataclass
class FollowThroughDay:
    """Individual follow-through day record"""
    date: datetime
    index_name: str
    price_gain: float  # Percentage gain
    volume_increase: float  # Volume vs 50-day average
    day_of_rally: int  # Day number in rally attempt
    significance: float  # 0-100 score


@dataclass
class MarketDirectionAnalysis:
    """Complete market direction analysis"""
    analysis_date: datetime
    
    # Trend analysis
    current_trend: MarketTrend
    trend_strength: float  # 0-100
    trend_duration: int  # Days in current trend
    
    # Market stage
    market_stage: MarketStage
    stage_characteristics: List[str]
    
    # Risk assessment
    risk_level: RiskLevel
    recommended_exposure: float  # 0-100%
    max_new_purchases: int
    
    # Distribution/Follow-through analysis
    distribution_days: List[DistributionDay]
    follow_through_days: List[FollowThroughDay]
    distribution_count: int
    
    # Supporting indicators
    market_breadth: Dict[str, float]
    institutional_flows: Dict[str, float]
    sector_rotation: Dict[str, Any]
    
    # CANSLIM score for market direction
    market_direction_score: CANSLIMScore
    
    # Actionable guidance
    trading_guidance: List[str]
    key_levels_to_watch: Dict[str, float]
    warning_signs: List[str]


class MarketDirectionAnalyzer:
    """
    Analyzes market direction using pure CANSLIM methodology.
    
    Implements William O'Neil's market direction rules:
    - Distribution day counting and analysis
    - Follow-through day identification
    - Market stage classification
    - Risk level assessment for new purchases
    """
    
    def __init__(self):
        """Initialize market direction analyzer"""
        self.config = ConfigManager()
        self.calc_utils = MarketCalculations()
        self.logger = logging.getLogger(__name__)
        
        # Load market analysis parameters
        self.market_params = self._load_market_parameters()
        
        # Cache for market data
        self.market_data_cache = {}
        self.analysis_cache = None
        self.cache_date = None
    
    def _load_market_parameters(self) -> Dict[str, Any]:
        """Load market analysis parameters from configuration"""
        return {
            # Distribution day criteria
            'distribution_day_min_decline': 0.002,  # 0.2% minimum decline
            'distribution_day_volume_threshold': 1.1,  # 10% above average
            'distribution_day_expiry_days': 25,  # Days after which distribution days expire
            'max_distribution_days': 5,  # Maximum before downtrend confirmed
            
            # Follow-through day criteria
            'follow_through_min_gain': 0.015,  # 1.5% minimum gain
            'follow_through_volume_threshold': 1.2,  # 20% above average
            'follow_through_min_day': 4,  # Minimum day 4 of rally attempt
            'follow_through_max_day': 10,  # Maximum day 10 of rally attempt
            
            # Market stage criteria
            'early_stage_duration': 30,  # Days
            'middle_stage_duration': 90,  # Days
            'late_stage_duration': 150,  # Days
            
            # Risk thresholds
            'high_risk_distribution_count': 4,
            'moderate_risk_distribution_count': 2,
            'low_risk_distribution_count': 1,
            
            # Index weights for analysis
            'index_weights': {
                'NIFTY50': 0.6,
                'NIFTY500': 0.3,
                'NIFTYMIDCAP100': 0.1
            }
        }
    
    async def analyze_market_direction(self, 
                                     index_data: Optional[Dict[str, pd.DataFrame]] = None) -> MarketDirectionAnalysis:
        """
        Perform comprehensive market direction analysis.
        
        Args:
            index_data: Optional dict of index DataFrames (NIFTY50, NIFTY500, etc.)
                       If None, will fetch current data
                       
        Returns:
            Complete market direction analysis
        """
        analysis_date = datetime.now()
        
        # Check if we have fresh analysis (within last hour)
        if (self.cache_date and 
            self.analysis_cache and 
            (analysis_date - self.cache_date).total_seconds() < 3600):
            return self.analysis_cache
        
        try:
            # Fetch market data if not provided
            if index_data is None:
                index_data = await self._fetch_current_market_data()
            
            # Analyze distribution days
            distribution_days = await self._analyze_distribution_days(index_data)
            distribution_count = len([d for d in distribution_days 
                                    if (analysis_date - d.date).days <= self.market_params['distribution_day_expiry_days']])
            
            # Analyze follow-through days
            follow_through_days = await self._analyze_follow_through_days(index_data)
            
            # Determine current trend
            current_trend = self._determine_market_trend(distribution_count, follow_through_days, index_data)
            
            # Calculate trend strength
            trend_strength = self._calculate_trend_strength(current_trend, distribution_count, index_data)
            
            # Determine market stage
            market_stage = self._determine_market_stage(current_trend, index_data)
            
            # Assess risk level
            risk_level = self._assess_risk_level(distribution_count, current_trend, market_stage)
            
            # Calculate recommended exposure
            recommended_exposure = self._calculate_recommended_exposure(risk_level, current_trend)
            
            # Analyze market breadth
            market_breadth = await self._analyze_market_breadth(index_data)
            
            # Analyze institutional flows
            institutional_flows = await self._analyze_institutional_flows()
            
            # Analyze sector rotation
            sector_rotation = await self._analyze_sector_rotation()
            
            # Create market direction CANSLIM score
            market_direction_score = self._create_market_direction_score(
                current_trend, distribution_count, trend_strength
            )
            
            # Generate trading guidance
            trading_guidance = self._generate_trading_guidance(
                current_trend, risk_level, distribution_count
            )
            
            # Identify key levels to watch
            key_levels = self._identify_key_levels(index_data)
            
            # Identify warning signs
            warning_signs = self._identify_warning_signs(
                distribution_count, current_trend, market_breadth
            )
            
            # Create analysis result
            analysis = MarketDirectionAnalysis(
                analysis_date=analysis_date,
                current_trend=current_trend,
                trend_strength=trend_strength,
                trend_duration=self._calculate_trend_duration(current_trend, index_data),
                market_stage=market_stage,
                stage_characteristics=self._get_stage_characteristics(market_stage),
                risk_level=risk_level,
                recommended_exposure=recommended_exposure,
                max_new_purchases=self._calculate_max_new_purchases(risk_level),
                distribution_days=distribution_days,
                follow_through_days=follow_through_days,
                distribution_count=distribution_count,
                market_breadth=market_breadth,
                institutional_flows=institutional_flows,
                sector_rotation=sector_rotation,
                market_direction_score=market_direction_score,
                trading_guidance=trading_guidance,
                key_levels_to_watch=key_levels,
                warning_signs=warning_signs
            )
            
            # Update cache
            self.analysis_cache = analysis
            self.cache_date = analysis_date
            
            return analysis
            
        except Exception as e:
            self.logger.error(f"Error analyzing market direction: {e}")
            return self._create_default_analysis()
    
    async def _fetch_current_market_data(self) -> Dict[str, pd.DataFrame]:
        """Fetch current market data for major indices"""
        # TODO: Implement market data fetching
        # Fetch NIFTY50, NIFTY500, NIFTYMIDCAP100 data
        # Return last 50 days of OHLCV data for each index
        
        return {
            'NIFTY50': pd.DataFrame(),  # Placeholder
            'NIFTY500': pd.DataFrame(),
            'NIFTYMIDCAP100': pd.DataFrame()
        }
    
    async def _analyze_distribution_days(self, index_data: Dict[str, pd.DataFrame]) -> List[DistributionDay]:
        """Identify and analyze distribution days across indices"""
        distribution_days = []
        cutoff_date = datetime.now() - timedelta(days=50)  # Last 50 days
        
        for index_name, data in index_data.items():
            if data.empty:
                continue
            
            # Calculate daily returns and volume ratios
            data = data.copy()
            data['returns'] = data['close'].pct_change()
            data['volume_ma50'] = data['volume'].rolling(50).mean()
            data['volume_ratio'] = data['volume'] / data['volume_ma50']
            
            # Identify distribution days
            distribution_criteria = (
                (data['returns'] <= -self.market_params['distribution_day_min_decline']) &
                (data['volume_ratio'] >= self.market_params['distribution_day_volume_threshold'])
            )
            
            distribution_dates = data[distribution_criteria].index
            
            for date in distribution_dates:
                if pd.to_datetime(date).date() >= cutoff_date.date():
                    row = data.loc[date]
                    
                    # Calculate significance score
                    significance = self._calculate_distribution_significance(
                        abs(row['returns']), row['volume_ratio']
                    )
                    
                    distribution_day = DistributionDay(
                        date=pd.to_datetime(date),
                        index_name=index_name,
                        price_decline=abs(row['returns']) * 100,
                        volume_increase=(row['volume_ratio'] - 1) * 100,
                        significance=significance
                    )
                    
                    distribution_days.append(distribution_day)
        
        # Sort by date and significance
        distribution_days.sort(key=lambda x: (x.date, x.significance), reverse=True)
        
        return distribution_days
    
    async def _analyze_follow_through_days(self, index_data: Dict[str, pd.DataFrame]) -> List[FollowThroughDay]:
        """Identify and analyze follow-through days"""
        follow_through_days = []
        cutoff_date = datetime.now() - timedelta(days=30)  # Last 30 days
        
        for index_name, data in index_data.items():
            if data.empty:
                continue
            
            # Find rally attempts and follow-through days
            rally_attempts = self._identify_rally_attempts(data)
            
            for rally_start, rally_data in rally_attempts:
                follow_through = self._find_follow_through_in_rally(rally_data, rally_start)
                
                if follow_through and follow_through['date'] >= cutoff_date:
                    ft_day = FollowThroughDay(
                        date=follow_through['date'],
                        index_name=index_name,
                        price_gain=follow_through['gain'],
                        volume_increase=follow_through['volume_increase'],
                        day_of_rally=follow_through['day_of_rally'],
                        significance=follow_through['significance']
                    )
                    
                    follow_through_days.append(ft_day)
        
        return follow_through_days
    
    def _determine_market_trend(self, distribution_count: int, 
                               follow_through_days: List[FollowThroughDay],
                               index_data: Dict[str, pd.DataFrame]) -> MarketTrend:
        """Determine current market trend based on CANSLIM rules"""
        
        # Recent follow-through day (within last 10 days)
        recent_ft = any(
            (datetime.now() - ft.date).days <= 10 
            for ft in follow_through_days
        )
        
        # Check if indices are above key moving averages
        above_ma = self._check_moving_average_support(index_data)
        
        # Trend determination logic
        if distribution_count >= self.market_params['max_distribution_days']:
            if recent_ft:
                return MarketTrend.RALLY_ATTEMPT
            else:
                return MarketTrend.MARKET_CORRECTION
        
        elif distribution_count >= self.market_params['high_risk_distribution_count']:
            return MarketTrend.UPTREND_UNDER_PRESSURE
        
        elif recent_ft and above_ma:
            return MarketTrend.CONFIRMED_UPTREND
        
        elif distribution_count <= self.market_params['low_risk_distribution_count'] and above_ma:
            return MarketTrend.CONFIRMED_UPTREND
        
        else:
            return MarketTrend.UPTREND_UNDER_PRESSURE
    
    def _calculate_trend_strength(self, trend: MarketTrend, distribution_count: int,
                                 index_data: Dict[str, pd.DataFrame]) -> float:
        """Calculate trend strength score (0-100)"""
        base_score = {
            MarketTrend.CONFIRMED_UPTREND: 90,
            MarketTrend.UPTREND_UNDER_PRESSURE: 60,
            MarketTrend.RALLY_ATTEMPT: 40,
            MarketTrend.MARKET_CORRECTION: 20,
            MarketTrend.BEAR_MARKET: 10
        }
        
        score = base_score.get(trend, 50)
        
        # Adjust based on distribution days
        score -= distribution_count * 10
        
        # Adjust based on price momentum
        momentum_score = self._calculate_price_momentum(index_data)
        score = (score * 0.7) + (momentum_score * 0.3)
        
        return max(0, min(100, score))
    
    def _determine_market_stage(self, trend: MarketTrend, 
                               index_data: Dict[str, pd.DataFrame]) -> MarketStage:
        """Determine current market cycle stage"""
        # TODO: Implement market stage determination
        # Analyze trend duration, price patterns, breadth indicators
        
        return MarketStage.MIDDLE_STAGE  # Placeholder
    
    def _assess_risk_level(self, distribution_count: int, trend: MarketTrend,
                          stage: MarketStage) -> RiskLevel:
        """Assess risk level for new stock purchases"""
        
        if trend in [MarketTrend.BEAR_MARKET, MarketTrend.MARKET_CORRECTION]:
            return RiskLevel.VERY_HIGH
        
        elif distribution_count >= self.market_params['high_risk_distribution_count']:
            return RiskLevel.HIGH
        
        elif distribution_count >= self.market_params['moderate_risk_distribution_count']:
            return RiskLevel.MODERATE
        
        elif trend == MarketTrend.CONFIRMED_UPTREND:
            return RiskLevel.LOW
        
        else:
            return RiskLevel.MODERATE
    
    def _calculate_recommended_exposure(self, risk_level: RiskLevel, trend: MarketTrend) -> float:
        """Calculate recommended portfolio exposure percentage"""
        
        base_exposure = {
            RiskLevel.LOW: 85,
            RiskLevel.MODERATE: 60,
            RiskLevel.HIGH: 30,
            RiskLevel.VERY_HIGH: 10
        }
        
        exposure = base_exposure.get(risk_level, 50)
        
        # Adjust based on trend
        if trend == MarketTrend.CONFIRMED_UPTREND:
            exposure = min(100, exposure + 15)
        elif trend in [MarketTrend.MARKET_CORRECTION, MarketTrend.BEAR_MARKET]:
            exposure = max(0, exposure - 20)
        
        return exposure
    
    async def _analyze_market_breadth(self, index_data: Dict[str, pd.DataFrame]) -> Dict[str, float]:
        """Analyze market breadth indicators"""
        # TODO: Implement breadth analysis
        # - Advance/decline ratios
        # - New highs/new lows
        # - Sector participation
        
        return {
            'advance_decline_ratio': 1.2,
            'new_highs_new_lows': 2.5,
            'sector_participation': 70.0
        }
    
    async def _analyze_institutional_flows(self) -> Dict[str, float]:
        """Analyze FII/DII flow patterns"""
        # TODO: Implement institutional flow analysis
        # Fetch and analyze FII/DII data
        
        return {
            'fii_flow_10d': 1250.0,  # Crores
            'dii_flow_10d': -900.0,
            'net_flow_10d': 350.0
        }
    
    async def _analyze_sector_rotation(self) -> Dict[str, Any]:
        """Analyze sector rotation patterns"""
        # TODO: Implement sector rotation analysis
        # Identify leading and lagging sectors
        
        return {
            'leading_sectors': ['IT', 'Pharma', 'Banking'],
            'lagging_sectors': ['Auto', 'Metals'],
            'rotation_strength': 75.0
        }
    
    def _create_market_direction_score(self, trend: MarketTrend, distribution_count: int,
                                     trend_strength: float) -> CANSLIMScore:
        """Create CANSLIM score for market direction component"""
        
        # Calculate score based on trend and distribution days
        if trend == MarketTrend.CONFIRMED_UPTREND and distribution_count <= 2:
            score = 85 + (trend_strength * 0.15)
            rating = CANSLIMRating.EXCELLENT
            reason = "Confirmed uptrend with minimal distribution"
        elif trend == MarketTrend.UPTREND_UNDER_PRESSURE:
            score = 60 - (distribution_count * 5)
            rating = CANSLIMRating.AVERAGE
            reason = f"Uptrend under pressure, {distribution_count} distribution days"
        elif trend == MarketTrend.RALLY_ATTEMPT:
            score = 45
            rating = CANSLIMRating.POOR
            reason = "Rally attempt after correction"
        else:
            score = 25
            rating = CANSLIMRating.FAIL
            reason = "Market in correction or bear phase"
        
        return CANSLIMScore(
            component="Market Direction",
            score=max(0, min(100, score)),
            rating=rating,
            reason=reason,
            data_points={
                'trend': trend.value,
                'distribution_count': distribution_count,
                'trend_strength': trend_strength
            }
        )
    
    def _generate_trading_guidance(self, trend: MarketTrend, risk_level: RiskLevel,
                                 distribution_count: int) -> List[str]:
        """Generate actionable trading guidance"""
        guidance = []
        
        if trend == MarketTrend.CONFIRMED_UPTREND:
            guidance.append("Green light for new purchases")
            guidance.append("Focus on leading stocks breaking out of bases")
            guidance.append("Can pyramid into winning positions")
        
        elif trend == MarketTrend.UPTREND_UNDER_PRESSURE:
            guidance.append("Reduce new purchases")
            guidance.append("Take profits on stocks up 20-25%")
            guidance.append("Avoid lagging stocks")
        
        elif trend == MarketTrend.MARKET_CORRECTION:
            guidance.append("Stop all new purchases")
            guidance.append("Cut losses quickly on all positions")
            guidance.append("Build watch list for next uptrend")
        
        # Add risk-specific guidance
        if risk_level == RiskLevel.VERY_HIGH:
            guidance.append("Consider defensive posture")
            guidance.append("Raise cash levels significantly")
        
        return guidance
    
    def _identify_key_levels(self, index_data: Dict[str, pd.DataFrame]) -> Dict[str, float]:
        """Identify key support/resistance levels to watch"""
        # TODO: Implement key level identification
        # Support/resistance levels, moving averages, etc.
        
        return {
            'NIFTY50_support': 18000,
            'NIFTY50_resistance': 19000,
            'NIFTY50_50ma': 18200
        }
    
    def _identify_warning_signs(self, distribution_count: int, trend: MarketTrend,
                               breadth: Dict[str, float]) -> List[str]:
        """Identify market warning signs"""
        warnings = []
        
        if distribution_count >= 4:
            warnings.append("High distribution day count")
        
        if breadth.get('advance_decline_ratio', 1.0) < 0.8:
            warnings.append("Poor market breadth")
        
        if trend == MarketTrend.UPTREND_UNDER_PRESSURE:
            warnings.append("Market showing signs of distribution")
        
        return warnings
    
    def _calculate_distribution_significance(self, decline: float, volume_ratio: float) -> float:
        """Calculate significance score for distribution day"""
        # Base score from price decline
        price_score = min(50, decline * 1000)  # 5% decline = 50 points
        
        # Volume score
        volume_score = min(50, (volume_ratio - 1) * 100)  # 50% above average = 50 points
        
        return price_score + volume_score
    
    def _identify_rally_attempts(self, data: pd.DataFrame) -> List[Tuple[datetime, pd.DataFrame]]:
        """Identify rally attempts in price data"""
        # TODO: Implement rally attempt identification
        # Look for bottoming patterns and initial recovery
        
        return []
    
    def _find_follow_through_in_rally(self, rally_data: pd.DataFrame, 
                                    rally_start: datetime) -> Optional[Dict[str, Any]]:
        """Find follow-through day within a rally attempt"""
        # TODO: Implement follow-through day detection
        # Check for strong gain on heavy volume on day 4-10
        
        return None
    
    def _check_moving_average_support(self, index_data: Dict[str, pd.DataFrame]) -> bool:
        """Check if indices are above key moving averages"""
        # TODO: Implement moving average analysis
        # Check 21-day, 50-day moving averages
        
        return True  # Placeholder
    
    def _calculate_price_momentum(self, index_data: Dict[str, pd.DataFrame]) -> float:
        """Calculate price momentum score"""
        # TODO: Implement momentum calculation
        # Use rate of change, RSI, price position in recent range
        
        return 70.0  # Placeholder
    
    def _get_stage_characteristics(self, stage: MarketStage) -> List[str]:
        """Get characteristics of current market stage"""
        characteristics = {
            MarketStage.EARLY_STAGE: [
                "Recent follow-through day",
                "Low distribution day count", 
                "Strong leadership emerging"
            ],
            MarketStage.MIDDLE_STAGE: [
                "Sustained uptrend",
                "Broad market participation",
                "Regular breakouts"
            ],
            MarketStage.LATE_STAGE: [
                "Extended gains",
                "Increasing distribution",
                "Leadership rotation"
            ],
            MarketStage.DISTRIBUTION_STAGE: [
                "High distribution day count",
                "Institutional selling",
                "Deteriorating breadth"
            ]
        }
        
        return characteristics.get(stage, [])
    
    def _calculate_max_new_purchases(self, risk_level: RiskLevel) -> int:
        """Calculate maximum new purchases allowed"""
        limits = {
            RiskLevel.LOW: 5,
            RiskLevel.MODERATE: 3,
            RiskLevel.HIGH: 1,
            RiskLevel.VERY_HIGH: 0
        }
        
        return limits.get(risk_level, 2)
    
    def _calculate_trend_duration(self, trend: MarketTrend, 
                                 index_data: Dict[str, pd.DataFrame]) -> int:
        """Calculate how long current trend has been in place"""
        # TODO: Implement trend duration calculation
        # Analyze when current trend started
        
        return 15  # Placeholder days
    
    def _create_default_analysis(self) -> MarketDirectionAnalysis:
        """Create default analysis when calculation fails"""
        return MarketDirectionAnalysis(
            analysis_date=datetime.now(),
            current_trend=MarketTrend.UPTREND_UNDER_PRESSURE,
            trend_strength=50.0,
            trend_duration=0,
            market_stage=MarketStage.MIDDLE_STAGE,
            stage_characteristics=[],
            risk_level=RiskLevel.MODERATE,
            recommended_exposure=50.0,
            max_new_purchases=2,
            distribution_days=[],
            follow_through_days=[],
            distribution_count=0,
            market_breadth={},
            institutional_flows={},
            sector_rotation={},
            market_direction_score=CANSLIMScore(
                component="Market Direction",
                score=50.0,
                rating=CANSLIMRating.AVERAGE,
                reason="Default analysis - data unavailable",
                data_points={}
            ),
            trading_guidance=["Exercise caution until market analysis available"],
            key_levels_to_watch={},
            warning_signs=["Market analysis unavailable"]
        )


# Export main classes
__all__ = [
    'MarketDirectionAnalyzer',
    'MarketDirectionAnalysis',
    'DistributionDay',
    'FollowThroughDay',
    'MarketTrend',
    'MarketStage',
    'RiskLevel'
]
