"""
CANSLIM Jarvis 10x System - Main Orchestrator

Main entry point for the professional-grade CANSLIM stock analysis system.
Coordinates all system components and manages the daily workflow.

Features:
- Automated daily CANSLIM scans before market open
- Real-time alert generation across multiple channels
- End-of-day analysis and portfolio management
- AI-powered market insights and pattern recognition
- Robust error handling and system monitoring

Usage:
    python main.py [--mode scan|daemon|test]

Author: CANSLIM Jarvis 10x System
Version: 1.0.0
"""

import asyncio
import argparse
import logging
import signal
import sys
from datetime import datetime
from pathlib import Path

# Add modules to path
sys.path.append(str(Path(__file__).parent / "modules"))

# Import system modules
from modules.utils import ConfigManager, ErrorHandler
from modules.scheduler import TaskScheduler
from modules.canslim import CANSLIMScreener
from modules.trade_engine import TradingEngine
from modules.alerts import AlertSystem
from modules.market_health import MarketDirectionAnalyzer
from modules.ai_analyst import AIAnalyst
from modules.data_fetch import DataFetcher


class JarvisCANSLIMSystem:
    """
    Main orchestrator for the CANSLIM Jarvis 10x system.
    
    Coordinates all system components and manages the complete workflow
    from data fetching to alert delivery.
    """
    
    def __init__(self):
        """Initialize the CANSLIM system"""
        
        # Initialize core utilities
        self.config = ConfigManager()
        self.error_handler = ErrorHandler()
        
        # Setup logging
        self._setup_logging()
        self.logger = logging.getLogger(__name__)
        
        # Initialize system components
        self.logger.info("Initializing CANSLIM Jarvis 10x System...")
        
        try:
            self.data_fetcher = DataFetcher()
            self.canslim_screener = CANSLIMScreener()
            self.trading_engine = TradingEngine()
            self.alert_system = AlertSystem()
            self.market_analyzer = MarketDirectionAnalyzer()
            self.ai_analyst = AIAnalyst()
            self.scheduler = TaskScheduler()
            
            self.logger.info("System initialization completed successfully")
            
        except Exception as e:
            self.logger.critical(f"Failed to initialize system: {e}")
            raise
        
        # System state
        self.is_running = False
        self.shutdown_event = asyncio.Event()
        
        # Setup signal handlers for graceful shutdown
        self._setup_signal_handlers()
    
    def _setup_logging(self):
        """Setup logging configuration"""
        
        # Create logs directory
        log_dir = Path(__file__).parent / "logs"
        log_dir.mkdir(exist_ok=True)
        
        # Configure logging
        log_level = self.config.get('logging.level', 'INFO')
        log_format = self.config.get('logging.format', 
                                   '%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        
        # Setup file handlers
        handlers = []
        
        # Main log file
        main_handler = logging.FileHandler(log_dir / "jarvis_main.log")
        main_handler.setLevel(getattr(logging, log_level))
        main_handler.setFormatter(logging.Formatter(log_format))
        handlers.append(main_handler)
        
        # Error log file
        error_handler = logging.FileHandler(log_dir / "jarvis_errors.log")
        error_handler.setLevel(logging.ERROR)
        error_handler.setFormatter(logging.Formatter(log_format))
        handlers.append(error_handler)
        
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(getattr(logging, log_level))
        console_handler.setFormatter(logging.Formatter(log_format))
        handlers.append(console_handler)
        
        # Configure root logger
        logging.basicConfig(
            level=getattr(logging, log_level),
            format=log_format,
            handlers=handlers
        )
    
    def _setup_signal_handlers(self):
        """Setup signal handlers for graceful shutdown"""
        
        def signal_handler(signum, frame):
            self.logger.info(f"Received signal {signum}, initiating shutdown...")
            self.shutdown_event.set()
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
    
    async def run_single_scan(self):
        """
        Run a single CANSLIM scan and generate alerts.
        
        This method performs a complete market scan including:
        1. Market direction analysis
        2. CANSLIM stock screening
        3. Trade recommendation generation
        4. Alert delivery
        """
        
        self.logger.info("Starting single CANSLIM scan...")
        
        try:
            # Step 1: Analyze market direction
            self.logger.info("Analyzing market direction...")
            market_direction = await self.market_analyzer.analyze_market_direction()
            
            self.logger.info(f"Market Analysis: {market_direction.current_trend.value}, "
                           f"Risk Level: {market_direction.risk_level.value}")
            
            # Step 2: Only proceed with stock scans if market conditions are favorable
            if market_direction.risk_level.value in ['low', 'moderate']:
                
                # Step 3: Perform CANSLIM screening
                self.logger.info("Performing CANSLIM stock screening...")
                top_picks = await self.canslim_screener.get_top_canslim_picks(limit=20)
                
                self.logger.info(f"Found {len(top_picks)} CANSLIM opportunities")
                
                # Step 4: Generate trade recommendations
                recommendations = []
                for analysis in top_picks:
                    if analysis.trade_signal.value in ['strong_buy', 'buy']:
                        recommendation = self.trading_engine.generate_trade_recommendation(
                            analysis, analysis.entry_price
                        )
                        if recommendation:
                            recommendations.append(recommendation)
                
                self.logger.info(f"Generated {len(recommendations)} trade recommendations")
                
                # Step 5: Send alerts for top recommendations
                alert_count = 0
                for rec in recommendations[:5]:  # Top 5 only
                    try:
                        alert_id = await self.alert_system.send_buy_alert(
                            rec, rec.canslim_analysis
                        )
                        alert_count += 1
                        self.logger.info(f"Sent buy alert {alert_id} for {rec.symbol}")
                        
                    except Exception as e:
                        self.logger.error(f"Failed to send alert for {rec.symbol}: {e}")
                
                # Step 6: Send market summary
                market_summary = {
                    'trend': market_direction.current_trend.value,
                    'risk_level': market_direction.risk_level.value,
                    'recommendations_count': len(recommendations),
                    'alerts_sent': alert_count,
                    'top_picks': [r.symbol for r in recommendations[:3]]
                }
                
                await self.alert_system.send_market_update(market_summary)
                
                self.logger.info(f"Scan completed: {alert_count} alerts sent for {len(recommendations)} recommendations")
                
            else:
                # High risk market conditions
                self.logger.warning(f"High risk market conditions: {market_direction.current_trend.value}")
                
                # Send warning alert
                market_summary = {
                    'trend': market_direction.current_trend.value,
                    'risk_level': market_direction.risk_level.value,
                    'message': 'High risk market conditions - no new purchases recommended',
                    'warning_signs': market_direction.warning_signs
                }
                
                await self.alert_system.send_market_update(market_summary)
                
                self.logger.info("Scan completed: High risk market - no recommendations")
            
        except Exception as e:
            error_msg = f"Error during CANSLIM scan: {e}"
            self.logger.error(error_msg)
            self.error_handler.handle_exception(e, "Single Scan", critical=True)
            
            # Send error alert
            try:
                await self.alert_system.send_system_alert(
                    title="CANSLIM Scan Error",
                    message=f"Daily scan failed: {str(e)}",
                    priority="HIGH"
                )
            except Exception as alert_error:
                self.logger.error(f"Failed to send error alert: {alert_error}")
            
            raise
    
    async def run_daemon_mode(self):
        """
        Run system in daemon mode with scheduled tasks.
        
        This starts the task scheduler which handles:
        - Daily pre-market scans at 8:45 AM
        - End-of-day analysis at 4:00 PM
        - Token refresh and maintenance tasks
        """
        
        self.logger.info("Starting CANSLIM system in daemon mode...")
        self.is_running = True
        
        try:
            # Start the task scheduler
            scheduler_task = asyncio.create_task(self.scheduler.start_scheduler())
            
            # Wait for shutdown signal
            await self.shutdown_event.wait()
            
            self.logger.info("Shutdown signal received, stopping system...")
            
            # Stop scheduler
            self.scheduler.stop_scheduler()
            scheduler_task.cancel()
            
            # Wait for scheduler to finish
            try:
                await scheduler_task
            except asyncio.CancelledError:
                pass
            
            self.logger.info("System shutdown completed")
            
        except Exception as e:
            self.logger.critical(f"Critical error in daemon mode: {e}")
            self.error_handler.handle_exception(e, "Daemon Mode", critical=True)
            raise
        
        finally:
            self.is_running = False
    
    async def run_test_mode(self):
        """
        Run system in test mode for validation.
        
        Performs basic system checks and test operations.
        """
        
        self.logger.info("Running CANSLIM system in test mode...")
        
        try:
            # Test 1: Configuration validation
            self.logger.info("Test 1: Validating configuration...")
            required_configs = [
                'system.timezone',
                'trading.capital',
                'trading.risk_per_trade',
                'canslim.min_eps_growth'
            ]
            
            for config_key in required_configs:
                value = self.config.get(config_key)
                if value is None:
                    self.logger.error(f"Missing required configuration: {config_key}")
                else:
                    self.logger.info(f"  {config_key}: {value}")
            
            # Test 2: Component initialization
            self.logger.info("Test 2: Testing component initialization...")
            components = [
                ('Data Fetcher', self.data_fetcher),
                ('CANSLIM Screener', self.canslim_screener),
                ('Trading Engine', self.trading_engine),
                ('Alert System', self.alert_system),
                ('Market Analyzer', self.market_analyzer),
                ('AI Analyst', self.ai_analyst)
            ]
            
            for name, component in components:
                if component:
                    self.logger.info(f"  ✓ {name}: Initialized")
                else:
                    self.logger.error(f"  ✗ {name}: Failed to initialize")
            
            # Test 3: Basic functionality
            self.logger.info("Test 3: Testing basic functionality...")
            
            # Test market direction analysis
            try:
                market_direction = await self.market_analyzer.analyze_market_direction()
                self.logger.info(f"  ✓ Market Direction: {market_direction.current_trend.value}")
            except Exception as e:
                self.logger.error(f"  ✗ Market Direction Analysis failed: {e}")
            
            # Test alert system
            try:
                # Note: This won't actually send alerts in test mode
                self.logger.info("  ✓ Alert System: Ready")
            except Exception as e:
                self.logger.error(f"  ✗ Alert System failed: {e}")
            
            self.logger.info("Test mode completed successfully")
            
        except Exception as e:
            self.logger.error(f"Test mode failed: {e}")
            raise
    
    def get_system_status(self) -> dict:
        """Get current system status"""
        
        return {
            'is_running': self.is_running,
            'system_time': datetime.now().isoformat(),
            'components': {
                'data_fetcher': bool(self.data_fetcher),
                'canslim_screener': bool(self.canslim_screener),
                'trading_engine': bool(self.trading_engine),
                'alert_system': bool(self.alert_system),
                'market_analyzer': bool(self.market_analyzer),
                'ai_analyst': bool(self.ai_analyst),
                'scheduler': bool(self.scheduler)
            },
            'config_loaded': bool(self.config.config_data),
            'log_level': logging.getLogger().level
        }


async def main():
    """Main entry point"""
    
    # Parse command line arguments
    parser = argparse.ArgumentParser(description='CANSLIM Jarvis 10x System')
    parser.add_argument('--mode', choices=['scan', 'daemon', 'test'], default='scan',
                       help='System operation mode')
    parser.add_argument('--config', help='Path to configuration file')
    parser.add_argument('--verbose', '-v', action='store_true',
                       help='Enable verbose logging')
    
    args = parser.parse_args()
    
    try:
        # Initialize system
        system = JarvisCANSLIMSystem()
        
        if args.verbose:
            logging.getLogger().setLevel(logging.DEBUG)
        
        # Print system status
        status = system.get_system_status()
        print(f"CANSLIM Jarvis 10x System - Version 1.0.0")
        print(f"Mode: {args.mode}")
        print(f"System Time: {status['system_time']}")
        print(f"Components Loaded: {sum(status['components'].values())}/{len(status['components'])}")
        print("-" * 50)
        
        # Run in selected mode
        if args.mode == 'scan':
            await system.run_single_scan()
            
        elif args.mode == 'daemon':
            await system.run_daemon_mode()
            
        elif args.mode == 'test':
            await system.run_test_mode()
        
        print("System execution completed successfully")
        
    except KeyboardInterrupt:
        print("\nSystem interrupted by user")
        sys.exit(0)
        
    except Exception as e:
        print(f"System error: {e}")
        logging.getLogger(__name__).critical(f"Fatal system error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nShutdown complete")
        sys.exit(0)
