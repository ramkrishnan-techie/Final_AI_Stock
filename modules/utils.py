"""
CANSLIM Jarvis 10x System - Utility Functions Module

Core utility functions and helper classes used across the system.
Provides configuration management, calculations, and common functionality.

Features:
- Configuration management and validation
- Mathematical calculations for CANSLIM analysis
- Data validation and type checking
- Logging utilities and formatters
- Cache management
- Error handling utilities
- API client base classes

Author: CANSLIM Jarvis 10x System
Version: 1.0.0
"""

import os
import yaml
import json
import logging
import hashlib
import pickle
from typing import Dict, List, Optional, Any, Union
from datetime import datetime, timedelta
from pathlib import Path
import pandas as pd
import numpy as np
from dataclasses import dataclass


class ConfigManager:
    """
    Configuration manager for loading and accessing system settings.
    
    Loads configuration from YAML files and environment variables,
    providing a unified interface for all system configuration.
    """
    
    def __init__(self, config_path: str = None):
        """Initialize configuration manager"""
        if config_path is None:
            config_path = Path(__file__).parent.parent / "config" / "config.yaml"
        
        self.config_path = Path(config_path)
        self.config_data = {}
        self.env_vars = {}
        self.logger = logging.getLogger(__name__)
        
        # Load configuration
        self._load_config()
        self._load_environment_variables()
    
    def _load_config(self):
        """Load configuration from YAML file"""
        try:
            if self.config_path.exists():
                with open(self.config_path, 'r', encoding='utf-8') as file:
                    self.config_data = yaml.safe_load(file) or {}
                self.logger.info(f"Loaded configuration from {self.config_path}")
            else:
                self.logger.warning(f"Configuration file not found: {self.config_path}")
                self.config_data = {}
        except Exception as e:
            self.logger.error(f"Error loading configuration: {e}")
            self.config_data = {}
    
    def _load_environment_variables(self):
        """Load environment variables from .env file"""
        env_file = self.config_path.parent / "credentials.env"
        
        if env_file.exists():
            try:
                with open(env_file, 'r', encoding='utf-8') as file:
                    for line in file:
                        line = line.strip()
                        if line and not line.startswith('#') and '=' in line:
                            key, value = line.split('=', 1)
                            self.env_vars[key.strip()] = value.strip()
                
                self.logger.info(f"Loaded environment variables from {env_file}")
            except Exception as e:
                self.logger.error(f"Error loading environment variables: {e}")
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        Get configuration value by key using dot notation.
        
        Args:
            key: Configuration key (e.g., 'trading.risk_per_trade')
            default: Default value if key not found
            
        Returns:
            Configuration value or default
        """
        # Check environment variables first
        env_key = key.upper().replace('.', '_')
        if env_key in self.env_vars:
            return self._convert_env_value(self.env_vars[env_key])
        
        # Check OS environment variables
        if env_key in os.environ:
            return self._convert_env_value(os.environ[env_key])
        
        # Navigate through config data using dot notation
        keys = key.split('.')
        value = self.config_data
        
        try:
            for k in keys:
                if isinstance(value, dict) and k in value:
                    value = value[k]
                else:
                    return default
            return value
        except (KeyError, TypeError):
            return default
    
    def _convert_env_value(self, value: str) -> Any:
        """Convert environment variable string to appropriate type"""
        # Try to convert to number
        try:
            if '.' in value:
                return float(value)
            else:
                return int(value)
        except ValueError:
            pass
        
        # Try to convert to boolean
        if value.lower() in ('true', 'false'):
            return value.lower() == 'true'
        
        # Return as string
        return value
    
    def set(self, key: str, value: Any):
        """Set configuration value"""
        keys = key.split('.')
        config = self.config_data
        
        # Navigate to the parent dictionary
        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]
        
        # Set the value
        config[keys[-1]] = value
    
    def save_config(self):
        """Save current configuration to file"""
        try:
            with open(self.config_path, 'w', encoding='utf-8') as file:
                yaml.dump(self.config_data, file, default_flow_style=False, indent=2)
            self.logger.info(f"Configuration saved to {self.config_path}")
        except Exception as e:
            self.logger.error(f"Error saving configuration: {e}")
    
    def reload(self):
        """Reload configuration from file"""
        self._load_config()
        self._load_environment_variables()


class CacheManager:
    """
    Cache manager for storing and retrieving temporary data.
    
    Provides in-memory and file-based caching with TTL support.
    """
    
    def __init__(self, cache_dir: str = None):
        """Initialize cache manager"""
        if cache_dir is None:
            cache_dir = Path(__file__).parent.parent / "data" / "cached"
        
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        self.memory_cache = {}
        self.cache_metadata = {}
        self.logger = logging.getLogger(__name__)
    
    def get(self, key: str) -> Optional[Any]:
        """Get cached value by key"""
        # Check memory cache first
        if key in self.memory_cache:
            metadata = self.cache_metadata.get(key, {})
            
            # Check TTL
            if 'expires_at' in metadata:
                if datetime.now() > metadata['expires_at']:
                    self._remove_from_memory(key)
                    return None
            
            return self.memory_cache[key]
        
        # Check file cache
        return self._get_from_file(key)
    
    def set(self, key: str, value: Any, ttl_seconds: int = 3600, 
            store_in_file: bool = False):
        """Set cached value"""
        expires_at = datetime.now() + timedelta(seconds=ttl_seconds)
        
        # Store in memory
        self.memory_cache[key] = value
        self.cache_metadata[key] = {
            'created_at': datetime.now(),
            'expires_at': expires_at,
            'ttl_seconds': ttl_seconds
        }
        
        # Optionally store in file
        if store_in_file:
            self._set_in_file(key, value, expires_at)
    
    def _get_from_file(self, key: str) -> Optional[Any]:
        """Get value from file cache"""
        try:
            cache_file = self.cache_dir / f"{self._hash_key(key)}.pkl"
            
            if cache_file.exists():
                with open(cache_file, 'rb') as f:
                    cached_data = pickle.load(f)
                
                # Check TTL
                if datetime.now() > cached_data['expires_at']:
                    cache_file.unlink()  # Remove expired file
                    return None
                
                return cached_data['value']
                
        except Exception as e:
            self.logger.error(f"Error reading from file cache: {e}")
        
        return None
    
    def _set_in_file(self, key: str, value: Any, expires_at: datetime):
        """Set value in file cache"""
        try:
            cache_file = self.cache_dir / f"{self._hash_key(key)}.pkl"
            
            cached_data = {
                'key': key,
                'value': value,
                'created_at': datetime.now(),
                'expires_at': expires_at
            }
            
            with open(cache_file, 'wb') as f:
                pickle.dump(cached_data, f)
                
        except Exception as e:
            self.logger.error(f"Error writing to file cache: {e}")
    
    def _hash_key(self, key: str) -> str:
        """Generate hash for cache key"""
        return hashlib.md5(key.encode()).hexdigest()
    
    def _remove_from_memory(self, key: str):
        """Remove key from memory cache"""
        if key in self.memory_cache:
            del self.memory_cache[key]
        if key in self.cache_metadata:
            del self.cache_metadata[key]
    
    def clear(self):
        """Clear all cached data"""
        self.memory_cache.clear()
        self.cache_metadata.clear()
        
        # Clear file cache
        for cache_file in self.cache_dir.glob("*.pkl"):
            try:
                cache_file.unlink()
            except Exception as e:
                self.logger.error(f"Error removing cache file {cache_file}: {e}")
    
    def cleanup_expired(self):
        """Remove expired cache entries"""
        now = datetime.now()
        
        # Clean memory cache
        expired_keys = []
        for key, metadata in self.cache_metadata.items():
            if 'expires_at' in metadata and now > metadata['expires_at']:
                expired_keys.append(key)
        
        for key in expired_keys:
            self._remove_from_memory(key)
        
        # Clean file cache
        for cache_file in self.cache_dir.glob("*.pkl"):
            try:
                with open(cache_file, 'rb') as f:
                    cached_data = pickle.load(f)
                
                if now > cached_data['expires_at']:
                    cache_file.unlink()
                    
            except Exception as e:
                self.logger.error(f"Error checking cache file {cache_file}: {e}")


class CalculationUtils:
    """
    Utility functions for mathematical calculations used in CANSLIM analysis.
    """
    
    @staticmethod
    def calculate_percentage_change(old_value: float, new_value: float) -> float:
        """Calculate percentage change between two values"""
        if old_value == 0:
            return 0.0
        return (new_value - old_value) / abs(old_value) * 100
    
    @staticmethod
    def calculate_cagr(start_value: float, end_value: float, years: float) -> float:
        """Calculate Compound Annual Growth Rate"""
        if start_value <= 0 or end_value <= 0 or years <= 0:
            return 0.0
        return (pow(end_value / start_value, 1 / years) - 1) * 100
    
    @staticmethod
    def calculate_relative_strength(stock_returns: pd.Series, 
                                   market_returns: pd.Series) -> float:
        """Calculate relative strength vs market"""
        if len(stock_returns) == 0 or len(market_returns) == 0:
            return 50.0
        
        # Calculate rolling correlation and relative performance
        stock_perf = (1 + stock_returns).cumprod().iloc[-1] - 1
        market_perf = (1 + market_returns).cumprod().iloc[-1] - 1
        
        # Relative strength as percentile rank
        relative_perf = stock_perf - market_perf
        
        # Convert to 0-100 scale (simplified)
        rs_score = 50 + (relative_perf * 100)
        return max(0, min(100, rs_score))
    
    @staticmethod
    def calculate_moving_average(data: pd.Series, periods: int) -> pd.Series:
        """Calculate simple moving average"""
        return data.rolling(window=periods).mean()
    
    @staticmethod
    def calculate_volume_ratio(volume: pd.Series, periods: int = 50) -> pd.Series:
        """Calculate volume ratio vs moving average"""
        avg_volume = volume.rolling(window=periods).mean()
        return volume / avg_volume
    
    @staticmethod
    def is_near_52_week_high(current_price: float, high_52w: float, 
                            threshold: float = 0.15) -> bool:
        """Check if price is near 52-week high"""
        distance_from_high = (high_52w - current_price) / high_52w
        return distance_from_high <= threshold
    
    @staticmethod
    def calculate_position_size(capital: float, risk_per_trade: float,
                               entry_price: float, stop_loss: float) -> int:
        """Calculate position size based on risk management"""
        if entry_price <= stop_loss:
            return 0
        
        risk_amount = capital * risk_per_trade
        price_risk = entry_price - stop_loss
        
        return int(risk_amount / price_risk)


class ValidationUtils:
    """
    Utility functions for data validation and type checking.
    """
    
    @staticmethod
    def validate_stock_symbol(symbol: str) -> bool:
        """Validate stock symbol format"""
        if not isinstance(symbol, str):
            return False
        
        symbol = symbol.strip().upper()
        
        # Basic validation - should be 3-20 characters, alphanumeric with hyphens
        if len(symbol) < 3 or len(symbol) > 20:
            return False
        
        # Allow letters, numbers, and hyphens
        for char in symbol:
            if not (char.isalnum() or char in ['-', '&']):
                return False
        
        return True
    
    @staticmethod
    def validate_price_data(data: pd.DataFrame) -> Dict[str, Any]:
        """Validate price data DataFrame"""
        issues = []
        
        required_columns = ['open', 'high', 'low', 'close', 'volume']
        missing_columns = [col for col in required_columns if col not in data.columns]
        
        if missing_columns:
            issues.append(f"Missing columns: {missing_columns}")
        
        # Check for negative prices
        if 'close' in data.columns:
            negative_prices = (data['close'] <= 0).sum()
            if negative_prices > 0:
                issues.append(f"Found {negative_prices} records with non-positive prices")
        
        # Check price relationships
        if all(col in data.columns for col in ['open', 'high', 'low', 'close']):
            invalid_highs = (data['high'] < data[['open', 'low', 'close']].max(axis=1)).sum()
            invalid_lows = (data['low'] > data[['open', 'high', 'close']].min(axis=1)).sum()
            
            if invalid_highs > 0:
                issues.append(f"Found {invalid_highs} records with invalid high prices")
            if invalid_lows > 0:
                issues.append(f"Found {invalid_lows} records with invalid low prices")
        
        return {
            'is_valid': len(issues) == 0,
            'issues': issues,
            'record_count': len(data)
        }
    
    @staticmethod
    def validate_percentage(value: Any, min_val: float = -100, max_val: float = 1000) -> bool:
        """Validate percentage value"""
        try:
            pct = float(value)
            return min_val <= pct <= max_val
        except (TypeError, ValueError):
            return False
    
    @staticmethod
    def validate_date_range(start_date: datetime, end_date: datetime) -> bool:
        """Validate date range"""
        return isinstance(start_date, datetime) and isinstance(end_date, datetime) and start_date <= end_date


class ErrorHandler:
    """
    Centralized error handling and logging utilities.
    """
    
    def __init__(self):
        """Initialize error handler"""
        self.logger = logging.getLogger(__name__)
        self.error_counts = {}
    
    def handle_exception(self, exception: Exception, context: str = None, 
                        critical: bool = False) -> str:
        """Handle exception with appropriate logging and tracking"""
        
        error_type = type(exception).__name__
        error_message = str(exception)
        
        # Track error frequency
        error_key = f"{error_type}_{error_message[:50]}"
        self.error_counts[error_key] = self.error_counts.get(error_key, 0) + 1
        
        # Create detailed error info
        error_info = {
            'type': error_type,
            'message': error_message,
            'context': context,
            'timestamp': datetime.now(),
            'count': self.error_counts[error_key]
        }
        
        # Log with appropriate level
        if critical:
            self.logger.critical(f"Critical error in {context}: {error_type} - {error_message}")
        else:
            self.logger.error(f"Error in {context}: {error_type} - {error_message}")
        
        return json.dumps(error_info)
    
    def get_error_summary(self) -> Dict[str, Any]:
        """Get summary of error occurrences"""
        return {
            'total_errors': sum(self.error_counts.values()),
            'unique_errors': len(self.error_counts),
            'top_errors': sorted(
                [(k, v) for k, v in self.error_counts.items()],
                key=lambda x: x[1],
                reverse=True
            )[:10]
        }


class APIClient:
    """
    Base class for API clients with common functionality.
    """
    
    def __init__(self, base_url: str, api_key: str = None):
        """Initialize API client"""
        self.base_url = base_url.rstrip('/')
        self.api_key = api_key
        self.logger = logging.getLogger(__name__)
        self.session = None  # To be implemented with aiohttp
        
        # Rate limiting
        self.rate_limit_calls = 0
        self.rate_limit_window_start = datetime.now()
        self.rate_limit_per_minute = 60
    
    def check_rate_limit(self) -> bool:
        """Check if within rate limits"""
        now = datetime.now()
        
        # Reset counter if new minute
        if (now - self.rate_limit_window_start).total_seconds() >= 60:
            self.rate_limit_calls = 0
            self.rate_limit_window_start = now
        
        # Check if under limit
        if self.rate_limit_calls >= self.rate_limit_per_minute:
            return False
        
        self.rate_limit_calls += 1
        return True
    
    async def make_request(self, endpoint: str, method: str = 'GET', 
                          params: Dict = None, data: Dict = None) -> Dict[str, Any]:
        """Make HTTP request with error handling"""
        # TODO: Implement with aiohttp
        # Include rate limiting, retries, error handling
        pass


class MessageTemplates:
    """
    Template manager for alert messages and notifications.
    """
    
    def __init__(self):
        """Initialize message templates"""
        self.templates = self._load_default_templates()
    
    def _load_default_templates(self) -> Dict[str, str]:
        """Load default message templates"""
        return {
            'buy_alert': """🚀 CANSLIM Buy Alert
Stock: {symbol} (Score: {score}/100)
Entry: ₹{entry_price}
Stop Loss: ₹{stop_loss} (-{stop_loss_pct}%)
Quantity: {quantity:,}
Reason: {reason}""",
            
            'sell_alert': """⚠️ Sell Alert
Stock: {symbol}
Action: {action}
Price: ₹{price}
Reason: {reason}""",
            
            'market_update': """📊 Market Update
Status: {status}
Risk Level: {risk_level}
Recommended Exposure: {exposure}%
Key Points: {key_points}"""
        }
    
    def format_message(self, template_name: str, **kwargs) -> str:
        """Format message using template"""
        template = self.templates.get(template_name, "")
        try:
            return template.format(**kwargs)
        except KeyError as e:
            return f"Template error: Missing variable {e}"


# Additional utility classes for specific calculations
class MarketCalculations:
    """Market-specific calculation utilities"""
    
    @staticmethod
    def calculate_distribution_day_significance(decline: float, volume_ratio: float) -> float:
        """Calculate significance of distribution day"""
        price_score = min(50, decline * 1000)
        volume_score = min(50, (volume_ratio - 1) * 100)
        return price_score + volume_score


class SectorCalculations:
    """Sector analysis calculation utilities"""
    
    @staticmethod
    def calculate_sector_momentum(prices: pd.Series, periods: int = 20) -> float:
        """Calculate sector momentum"""
        if len(prices) < periods:
            return 0.0
        
        start_price = prices.iloc[-periods]
        end_price = prices.iloc[-1]
        
        return (end_price - start_price) / start_price * 100


class RiskCalculator:
    """Risk management calculation utilities"""
    
    @staticmethod
    def calculate_portfolio_var(positions: List[Dict], confidence: float = 0.95) -> float:
        """Calculate portfolio Value at Risk"""
        # TODO: Implement VaR calculation
        return 0.0
    
    @staticmethod
    def calculate_sharpe_ratio(returns: pd.Series, risk_free_rate: float = 0.06) -> float:
        """Calculate Sharpe ratio"""
        if returns.std() == 0:
            return 0.0
        
        excess_returns = returns.mean() - risk_free_rate / 252  # Daily risk-free rate
        return excess_returns / returns.std() * np.sqrt(252)  # Annualized


class NotificationManager:
    """Notification and logging utilities"""
    
    def __init__(self):
        """Initialize notification manager"""
        self.logger = logging.getLogger(__name__)
    
    async def send_notification(self, message: str, level: str = "INFO"):
        """Send notification (placeholder)"""
        # TODO: Implement notification sending
        self.logger.info(f"Notification ({level}): {message}")


# Export main classes
__all__ = [
    'ConfigManager',
    'CacheManager', 
    'CalculationUtils',
    'ValidationUtils',
    'ErrorHandler',
    'APIClient',
    'MessageTemplates',
    'MarketCalculations',
    'SectorCalculations',
    'RiskCalculator',
    'NotificationManager'
]
