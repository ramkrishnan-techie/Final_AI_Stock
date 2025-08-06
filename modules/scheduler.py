"""
CANSLIM Jarvis 10x System - Task Scheduler Module

Manages automated scheduling of daily scans, market analysis, and alert delivery.
Implements reliable task execution with error handling and retry logic.

Features:
- Daily pre-market CANSLIM scans at 8:45 AM IST
- End-of-day market analysis and portfolio review
- Token refresh and system maintenance tasks
- Flexible scheduling with timezone support
- Error handling and retry mechanisms
- Task monitoring and performance tracking

Author: CANSLIM Jarvis 10x System
Version: 1.0.0
"""

import asyncio
import logging
import schedule
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime, timedelta, time
from dataclasses import dataclass, field
from enum import Enum
import pytz

# Local imports (to be implemented)
from .utils import ConfigManager, NotificationManager
from .canslim import CANSLIMScreener
from .trade_engine import TradingEngine
from .alerts import AlertSystem
from .market_health import MarketDirectionAnalyzer
from .ai_analyst import AIAnalyst


class TaskStatus(Enum):
    """Task execution status"""
    SCHEDULED = "scheduled"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    RETRYING = "retrying"
    CANCELLED = "cancelled"


class TaskPriority(Enum):
    """Task priority levels"""
    CRITICAL = "critical"
    HIGH = "high"
    NORMAL = "normal"
    LOW = "low"


@dataclass
class ScheduledTask:
    """Represents a scheduled task"""
    task_id: str
    name: str
    description: str
    function: Callable
    schedule_pattern: str  # Cron-like pattern
    priority: TaskPriority
    timezone: str = "Asia/Kolkata"
    
    # Execution tracking
    status: TaskStatus = TaskStatus.SCHEDULED
    last_run: Optional[datetime] = None
    next_run: Optional[datetime] = None
    run_count: int = 0
    success_count: int = 0
    failure_count: int = 0
    
    # Error handling
    max_retries: int = 3
    retry_delay: int = 300  # 5 minutes
    current_retries: int = 0
    last_error: Optional[str] = None
    
    # Performance tracking
    avg_execution_time: float = 0.0
    last_execution_time: float = 0.0
    
    # Dependencies and constraints
    dependencies: List[str] = field(default_factory=list)
    enabled: bool = True
    
    # Configuration
    timeout: int = 3600  # 1 hour default timeout
    alert_on_failure: bool = True


class TaskScheduler:
    """
    Main task scheduler for the CANSLIM Jarvis 10x system.
    
    Manages all automated tasks including daily scans, analysis,
    and maintenance operations with proper error handling and monitoring.
    """
    
    def __init__(self):
        """Initialize task scheduler"""
        self.config = ConfigManager()
        self.logger = logging.getLogger(__name__)
        self.notification_manager = NotificationManager()
        
        # Core system components
        self.canslim_screener = CANSLIMScreener()
        self.trading_engine = TradingEngine()
        self.alert_system = AlertSystem()
        self.market_analyzer = MarketDirectionAnalyzer()
        self.ai_analyst = AIAnalyst()
        
        # Task management
        self.tasks: Dict[str, ScheduledTask] = {}
        self.running_tasks: Dict[str, asyncio.Task] = {}
        self.task_history: List[Dict[str, Any]] = []
        
        # Scheduler state
        self.is_running = False
        self.timezone = pytz.timezone(self.config.get('system.timezone', 'Asia/Kolkata'))
        
        # Initialize scheduled tasks
        self._initialize_default_tasks()
    
    def _initialize_default_tasks(self):
        """Initialize default scheduled tasks"""
        
        # Daily CANSLIM scan before market open
        self.add_task(ScheduledTask(
            task_id="daily_canslim_scan",
            name="Daily CANSLIM Scan",
            description="Pre-market CANSLIM analysis and alert generation",
            function=self._execute_daily_scan,
            schedule_pattern="08:45",  # 8:45 AM IST
            priority=TaskPriority.CRITICAL,
            max_retries=2,
            timeout=1800,  # 30 minutes
            alert_on_failure=True
        ))
        
        # End-of-day analysis
        self.add_task(ScheduledTask(
            task_id="eod_analysis",
            name="End of Day Analysis",
            description="Market analysis, portfolio review, and reporting",
            function=self._execute_eod_analysis,
            schedule_pattern="16:00",  # 4:00 PM IST
            priority=TaskPriority.HIGH,
            max_retries=2,
            timeout=1200,  # 20 minutes
            alert_on_failure=True
        ))
        
        # Token refresh (daily at midnight)
        self.add_task(ScheduledTask(
            task_id="token_refresh",
            name="API Token Refresh",
            description="Refresh API tokens and credentials",
            function=self._execute_token_refresh,
            schedule_pattern="00:00",  # Midnight
            priority=TaskPriority.HIGH,
            max_retries=5,
            retry_delay=600,  # 10 minutes
            timeout=300,  # 5 minutes
            alert_on_failure=True
        ))
        
        # System health check (every 4 hours)
        self.add_task(ScheduledTask(
            task_id="health_check",
            name="System Health Check",
            description="Monitor system health and performance",
            function=self._execute_health_check,
            schedule_pattern="*/4 * * * *",  # Every 4 hours
            priority=TaskPriority.NORMAL,
            max_retries=1,
            timeout=180,  # 3 minutes
            alert_on_failure=False
        ))
        
        # Database cleanup (weekly)
        self.add_task(ScheduledTask(
            task_id="database_cleanup",
            name="Database Cleanup",
            description="Clean old data and optimize database",
            function=self._execute_database_cleanup,
            schedule_pattern="02:00 Sunday",  # 2 AM every Sunday
            priority=TaskPriority.LOW,
            max_retries=1,
            timeout=900,  # 15 minutes
            alert_on_failure=True
        ))
    
    def add_task(self, task: ScheduledTask):
        """Add a new scheduled task"""
        self.tasks[task.task_id] = task
        self._schedule_task(task)
        self.logger.info(f"Added scheduled task: {task.name}")
    
    def remove_task(self, task_id: str):
        """Remove a scheduled task"""
        if task_id in self.tasks:
            task = self.tasks[task_id]
            task.enabled = False
            
            # Cancel running task if any
            if task_id in self.running_tasks:
                self.running_tasks[task_id].cancel()
                del self.running_tasks[task_id]
            
            del self.tasks[task_id]
            self.logger.info(f"Removed scheduled task: {task.name}")
    
    def _schedule_task(self, task: ScheduledTask):
        """Schedule a task using the schedule library"""
        if not task.enabled:
            return
        
        try:
            # Parse schedule pattern and create schedule
            if ":" in task.schedule_pattern and len(task.schedule_pattern) == 5:
                # Daily time format (HH:MM)
                schedule.every().day.at(task.schedule_pattern).do(
                    self._run_task_wrapper, task.task_id
                ).tag(task.task_id)
                
                # Calculate next run time
                now = datetime.now(self.timezone)
                schedule_time = datetime.strptime(task.schedule_pattern, "%H:%M").time()
                next_run = datetime.combine(now.date(), schedule_time)
                
                if next_run <= now:
                    next_run += timedelta(days=1)
                
                task.next_run = next_run
                
            elif "Sunday" in task.schedule_pattern:
                # Weekly format
                time_part = task.schedule_pattern.split()[0]
                schedule.every().sunday.at(time_part).do(
                    self._run_task_wrapper, task.task_id
                ).tag(task.task_id)
                
            # TODO: Add more complex scheduling patterns as needed
            
            self.logger.info(f"Scheduled task {task.name} for {task.schedule_pattern}")
            
        except Exception as e:
            self.logger.error(f"Error scheduling task {task.name}: {e}")
    
    def _run_task_wrapper(self, task_id: str):
        """Wrapper to run async tasks in scheduler"""
        if not self.is_running:
            return
        
        task = self.tasks.get(task_id)
        if not task or not task.enabled:
            return
        
        # Create and store async task
        async_task = asyncio.create_task(self._execute_task(task))
        self.running_tasks[task_id] = async_task
    
    async def _execute_task(self, task: ScheduledTask):
        """Execute a scheduled task with error handling and monitoring"""
        start_time = datetime.now()
        execution_id = f"{task.task_id}_{int(start_time.timestamp())}"
        
        try:
            self.logger.info(f"Starting task: {task.name} (ID: {execution_id})")
            
            # Update task status
            task.status = TaskStatus.RUNNING
            task.last_run = start_time
            task.run_count += 1
            
            # Execute the task function with timeout
            await asyncio.wait_for(task.function(), timeout=task.timeout)
            
            # Task completed successfully
            end_time = datetime.now()
            execution_time = (end_time - start_time).total_seconds()
            
            task.status = TaskStatus.COMPLETED
            task.success_count += 1
            task.current_retries = 0
            task.last_execution_time = execution_time
            task.avg_execution_time = (
                (task.avg_execution_time * (task.success_count - 1) + execution_time) / 
                task.success_count
            )
            
            self.logger.info(f"Task completed: {task.name} (Time: {execution_time:.2f}s)")
            
            # Record successful execution
            self._record_task_execution(task, execution_id, True, execution_time)
            
        except asyncio.TimeoutError:
            await self._handle_task_failure(task, execution_id, "Task timeout")
            
        except Exception as e:
            await self._handle_task_failure(task, execution_id, str(e))
            
        finally:
            # Clean up running task reference
            if task.task_id in self.running_tasks:
                del self.running_tasks[task.task_id]
    
    async def _handle_task_failure(self, task: ScheduledTask, execution_id: str, error_message: str):
        """Handle task failure with retry logic"""
        
        task.status = TaskStatus.FAILED
        task.failure_count += 1
        task.last_error = error_message
        
        self.logger.error(f"Task failed: {task.name} - {error_message}")
        
        # Record failed execution
        execution_time = (datetime.now() - task.last_run).total_seconds()
        self._record_task_execution(task, execution_id, False, execution_time, error_message)
        
        # Check if we should retry
        if task.current_retries < task.max_retries:
            task.current_retries += 1
            task.status = TaskStatus.RETRYING
            
            self.logger.info(f"Retrying task {task.name} in {task.retry_delay} seconds "
                           f"(Attempt {task.current_retries}/{task.max_retries})")
            
            # Schedule retry
            await asyncio.sleep(task.retry_delay)
            await self._execute_task(task)
            
        else:
            # Max retries exceeded
            task.current_retries = 0
            
            if task.alert_on_failure:
                await self._send_failure_alert(task, error_message)
    
    def _record_task_execution(self, task: ScheduledTask, execution_id: str, 
                              success: bool, execution_time: float, error: str = None):
        """Record task execution in history"""
        
        execution_record = {
            'execution_id': execution_id,
            'task_id': task.task_id,
            'task_name': task.name,
            'start_time': task.last_run,
            'execution_time': execution_time,
            'success': success,
            'error': error,
            'retry_attempt': task.current_retries
        }
        
        self.task_history.append(execution_record)
        
        # Keep only last 1000 execution records
        if len(self.task_history) > 1000:
            self.task_history = self.task_history[-1000:]
    
    async def _send_failure_alert(self, task: ScheduledTask, error_message: str):
        """Send alert for task failure"""
        try:
            alert_message = f"""⚠️ Task Failure Alert

Task: {task.name}
Error: {error_message}
Retries Exhausted: {task.current_retries}/{task.max_retries}
Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

System requires attention."""

            await self.alert_system.send_system_alert(
                title="Task Execution Failure",
                message=alert_message,
                priority="HIGH"
            )
            
        except Exception as e:
            self.logger.error(f"Failed to send failure alert: {e}")
    
    async def start_scheduler(self):
        """Start the task scheduler"""
        self.is_running = True
        self.logger.info("Task scheduler started")
        
        # Main scheduler loop
        while self.is_running:
            try:
                # Run pending scheduled tasks
                schedule.run_pending()
                
                # Sleep for 1 minute before next check
                await asyncio.sleep(60)
                
            except Exception as e:
                self.logger.error(f"Error in scheduler loop: {e}")
                await asyncio.sleep(60)
    
    def stop_scheduler(self):
        """Stop the task scheduler"""
        self.is_running = False
        
        # Cancel all running tasks
        for task_id, async_task in self.running_tasks.items():
            async_task.cancel()
            self.logger.info(f"Cancelled running task: {task_id}")
        
        self.running_tasks.clear()
        schedule.clear()  # Clear all scheduled jobs
        
        self.logger.info("Task scheduler stopped")
    
    # Task Implementation Methods
    async def _execute_daily_scan(self):
        """Execute daily CANSLIM scan before market open"""
        self.logger.info("Starting daily CANSLIM scan...")
        
        try:
            # Get market direction first
            market_direction = await self.market_analyzer.analyze_market_direction()
            
            # Only proceed with scans if market conditions are favorable
            if market_direction.risk_level.value in ['low', 'moderate']:
                
                # Perform CANSLIM screening
                top_picks = await self.canslim_screener.get_top_canslim_picks(limit=20)
                
                # Generate trade recommendations
                recommendations = []
                for analysis in top_picks:
                    if analysis.trade_signal.value in ['strong_buy', 'buy']:
                        recommendation = self.trading_engine.generate_trade_recommendation(
                            analysis, analysis.entry_price
                        )
                        if recommendation:
                            recommendations.append(recommendation)
                
                # Send alerts for top recommendations
                for rec in recommendations[:5]:  # Top 5 only
                    await self.alert_system.send_buy_alert(rec, rec.canslim_analysis)
                
                # Send market update
                market_summary = {
                    'trend': market_direction.current_trend.value,
                    'risk_level': market_direction.risk_level.value,
                    'recommendations_count': len(recommendations),
                    'top_picks': [r.symbol for r in recommendations[:3]]
                }
                
                await self.alert_system.send_market_update(market_summary)
                
                self.logger.info(f"Daily scan completed: {len(recommendations)} recommendations generated")
                
            else:
                # High risk market - send warning
                await self.alert_system.send_market_update({
                    'trend': market_direction.current_trend.value,
                    'risk_level': market_direction.risk_level.value,
                    'message': 'High risk market conditions - no new purchases recommended'
                })
                
                self.logger.info("Daily scan completed: High risk market - no recommendations")
        
        except Exception as e:
            self.logger.error(f"Error in daily scan: {e}")
            raise
    
    async def _execute_eod_analysis(self):
        """Execute end-of-day analysis and reporting"""
        self.logger.info("Starting end-of-day analysis...")
        
        try:
            # Update market analysis
            market_analysis = await self.market_analyzer.analyze_market_direction()
            
            # Generate AI market summary
            market_summary = await self.ai_analyst.generate_market_summary(market_analysis)
            
            # Get portfolio summary
            portfolio_summary = self.trading_engine.get_portfolio_summary()
            
            # Send portfolio summary alert
            await self.alert_system.send_portfolio_summary(portfolio_summary)
            
            # TODO: Store analysis results in database
            # TODO: Generate performance reports
            # TODO: Update machine learning models
            
            self.logger.info("End-of-day analysis completed")
            
        except Exception as e:
            self.logger.error(f"Error in EOD analysis: {e}")
            raise
    
    async def _execute_token_refresh(self):
        """Refresh API tokens and credentials"""
        self.logger.info("Starting token refresh...")
        
        try:
            # TODO: Implement token refresh for each API
            # - Kite Connect token refresh
            # - Other API token validation
            # - Update credentials in secure storage
            
            self.logger.info("Token refresh completed")
            
        except Exception as e:
            self.logger.error(f"Error in token refresh: {e}")
            raise
    
    async def _execute_health_check(self):
        """Perform system health check"""
        self.logger.info("Starting system health check...")
        
        try:
            # Check system components
            health_status = {
                'database': await self._check_database_health(),
                'apis': await self._check_api_health(),
                'disk_space': await self._check_disk_space(),
                'memory_usage': await self._check_memory_usage()
            }
            
            # Log health status
            for component, status in health_status.items():
                if not status['healthy']:
                    self.logger.warning(f"Health check failed for {component}: {status['message']}")
            
            self.logger.info("System health check completed")
            
        except Exception as e:
            self.logger.error(f"Error in health check: {e}")
            raise
    
    async def _execute_database_cleanup(self):
        """Clean up old data and optimize database"""
        self.logger.info("Starting database cleanup...")
        
        try:
            # TODO: Implement database cleanup
            # - Remove old logs
            # - Clean expired cache entries
            # - Optimize database tables
            # - Archive old data
            
            self.logger.info("Database cleanup completed")
            
        except Exception as e:
            self.logger.error(f"Error in database cleanup: {e}")
            raise
    
    # Health Check Methods
    async def _check_database_health(self) -> Dict[str, Any]:
        """Check database connectivity and performance"""
        # TODO: Implement database health check
        return {'healthy': True, 'message': 'Database OK'}
    
    async def _check_api_health(self) -> Dict[str, Any]:
        """Check API connectivity and rate limits"""
        # TODO: Implement API health checks
        return {'healthy': True, 'message': 'APIs OK'}
    
    async def _check_disk_space(self) -> Dict[str, Any]:
        """Check available disk space"""
        # TODO: Implement disk space check
        return {'healthy': True, 'message': 'Disk space OK'}
    
    async def _check_memory_usage(self) -> Dict[str, Any]:
        """Check memory usage"""
        # TODO: Implement memory usage check
        return {'healthy': True, 'message': 'Memory OK'}
    
    # Monitoring and Statistics
    def get_scheduler_status(self) -> Dict[str, Any]:
        """Get scheduler status and statistics"""
        
        total_tasks = len(self.tasks)
        enabled_tasks = len([t for t in self.tasks.values() if t.enabled])
        running_tasks = len(self.running_tasks)
        
        # Calculate success rates
        total_runs = sum(t.run_count for t in self.tasks.values())
        total_successes = sum(t.success_count for t in self.tasks.values())
        success_rate = (total_successes / total_runs * 100) if total_runs > 0 else 0
        
        return {
            'is_running': self.is_running,
            'total_tasks': total_tasks,
            'enabled_tasks': enabled_tasks,
            'running_tasks': running_tasks,
            'total_executions': total_runs,
            'success_rate': round(success_rate, 2),
            'last_execution_times': {
                task_id: task.last_run.isoformat() if task.last_run else None
                for task_id, task in self.tasks.items()
            }
        }
    
    def get_task_statistics(self, task_id: str) -> Optional[Dict[str, Any]]:
        """Get detailed statistics for a specific task"""
        
        task = self.tasks.get(task_id)
        if not task:
            return None
        
        return {
            'task_id': task.task_id,
            'name': task.name,
            'status': task.status.value,
            'enabled': task.enabled,
            'run_count': task.run_count,
            'success_count': task.success_count,
            'failure_count': task.failure_count,
            'success_rate': (task.success_count / task.run_count * 100) if task.run_count > 0 else 0,
            'avg_execution_time': round(task.avg_execution_time, 2),
            'last_run': task.last_run.isoformat() if task.last_run else None,
            'next_run': task.next_run.isoformat() if task.next_run else None,
            'last_error': task.last_error
        }


# Export main classes
__all__ = [
    'TaskScheduler',
    'ScheduledTask',
    'TaskStatus',
    'TaskPriority'
]
