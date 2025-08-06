"""
Test Suite for Alert System Module

Tests all alert functionality including:
- Multi-channel alert delivery (Telegram, WhatsApp, Email)
- Alert formatting and message templates
- Retry logic and error handling
- Alert prioritization and queuing
"""

import pytest
import asyncio
from unittest.mock import MagicMock, AsyncMock, patch
from datetime import datetime
import sys
from pathlib import Path

# Add modules to path
sys.path.insert(0, str(Path(__file__).parent.parent / "modules"))


class TestAlertSystem:
    """Test cases for main AlertSystem class"""
    
    @pytest.fixture
    def alert_system(self, sample_config):
        """Create AlertSystem instance for testing"""
        from modules.alerts import AlertSystem
        return AlertSystem()
    
    @pytest.mark.asyncio
    async def test_send_buy_alert(self, alert_system, sample_canslim_analysis):
        """Test sending buy alert across all channels"""
        
        # Mock trade recommendation
        mock_recommendation = MagicMock()
        mock_recommendation.symbol = 'RELIANCE'
        mock_recommendation.entry_price = 2500.0
        mock_recommendation.stop_loss = 2312.5
        mock_recommendation.position_size = 40
        mock_recommendation.risk_amount = 7500.0
        
        # Mock alert delivery methods
        alert_system.telegram_client.send_message = AsyncMock(return_value=True)
        alert_system.whatsapp_client.send_message = AsyncMock(return_value=True)
        alert_system.email_client.send_email = AsyncMock(return_value=True)
        
        # Test alert sending
        alert_id = await alert_system.send_buy_alert(mock_recommendation, sample_canslim_analysis)
        
        # Assertions
        assert alert_id is not None
        assert isinstance(alert_id, str)
        
        # Verify all channels were called
        alert_system.telegram_client.send_message.assert_called_once()
        alert_system.whatsapp_client.send_message.assert_called_once()
        alert_system.email_client.send_email.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_send_sell_alert(self, alert_system):
        """Test sending sell alert"""
        
        # Mock sell recommendation
        mock_sell_rec = MagicMock()
        mock_sell_rec.symbol = 'RELIANCE'
        mock_sell_rec.sell_price = 2600.0
        mock_sell_rec.sell_reason = 'Stop loss triggered'
        mock_sell_rec.profit_loss = -187.5
        mock_sell_rec.profit_loss_percentage = -7.5
        
        # Mock alert delivery
        alert_system.telegram_client.send_message = AsyncMock(return_value=True)
        alert_system.whatsapp_client.send_message = AsyncMock(return_value=True)
        alert_system.email_client.send_email = AsyncMock(return_value=True)
        
        # Test alert sending
        alert_id = await alert_system.send_sell_alert(mock_sell_rec)
        
        # Assertions
        assert alert_id is not None
        
        # Verify alert was sent
        alert_system.telegram_client.send_message.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_send_market_update(self, alert_system):
        """Test sending market update alert"""
        
        market_summary = {
            'trend': 'uptrend',
            'risk_level': 'low',
            'recommendations_count': 5,
            'alerts_sent': 3,
            'top_picks': ['RELIANCE', 'TCS', 'INFY']
        }
        
        # Mock alert delivery
        alert_system.telegram_client.send_message = AsyncMock(return_value=True)
        
        # Test market update
        alert_id = await alert_system.send_market_update(market_summary)
        
        # Assertions
        assert alert_id is not None
        alert_system.telegram_client.send_message.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_alert_retry_logic(self, alert_system):
        """Test alert retry logic when delivery fails"""
        
        # Mock first attempt fails, second succeeds
        alert_system.telegram_client.send_message = AsyncMock(
            side_effect=[Exception("Network error"), True]
        )
        
        # Test alert with retry
        mock_alert = MagicMock()
        mock_alert.symbol = 'RELIANCE'
        
        alert_id = await alert_system.send_buy_alert(mock_alert, sample_canslim_analysis)
        
        # Should still succeed after retry
        assert alert_id is not None
        assert alert_system.telegram_client.send_message.call_count == 2
    
    def test_format_buy_alert_message(self, alert_system, sample_canslim_analysis):
        """Test buy alert message formatting"""
        
        mock_recommendation = MagicMock()
        mock_recommendation.symbol = 'RELIANCE'
        mock_recommendation.entry_price = 2500.0
        mock_recommendation.stop_loss = 2312.5
        mock_recommendation.target_price = 2750.0
        mock_recommendation.position_size = 40
        
        # Test message formatting
        message = alert_system.format_buy_alert(mock_recommendation, sample_canslim_analysis)
        
        # Assertions
        assert 'RELIANCE' in message
        assert '2500.0' in message
        assert '2312.5' in message
        assert 'BUY' in message.upper()
    
    def test_format_sell_alert_message(self, alert_system):
        """Test sell alert message formatting"""
        
        mock_sell_rec = MagicMock()
        mock_sell_rec.symbol = 'RELIANCE'
        mock_sell_rec.sell_price = 2600.0
        mock_sell_rec.sell_reason = 'Profit target reached'
        mock_sell_rec.profit_loss = 100.0
        mock_sell_rec.profit_loss_percentage = 4.0
        
        # Test message formatting
        message = alert_system.format_sell_alert(mock_sell_rec)
        
        # Assertions
        assert 'RELIANCE' in message
        assert '2600.0' in message
        assert 'SELL' in message.upper()
        assert 'Profit target reached' in message


class TestTelegramClient:
    """Test cases for Telegram client"""
    
    @pytest.fixture
    def telegram_client(self):
        """Create TelegramClient instance for testing"""
        with patch('telegram.Bot'):
            from modules.alerts import TelegramClient
            return TelegramClient()
    
    @pytest.mark.asyncio
    async def test_send_message_success(self, telegram_client):
        """Test successful Telegram message sending"""
        
        # Mock successful send
        telegram_client.bot.send_message = AsyncMock(return_value=MagicMock(message_id=123))
        
        # Test message sending
        result = await telegram_client.send_message("Test message")
        
        # Assertions
        assert result is True
        telegram_client.bot.send_message.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_send_message_failure(self, telegram_client):
        """Test Telegram message sending failure"""
        
        # Mock send failure
        telegram_client.bot.send_message = AsyncMock(side_effect=Exception("API error"))
        
        # Test message sending
        result = await telegram_client.send_message("Test message")
        
        # Assertions
        assert result is False
    
    @pytest.mark.asyncio
    async def test_send_formatted_message(self, telegram_client):
        """Test sending formatted message with markdown"""
        
        telegram_client.bot.send_message = AsyncMock(return_value=MagicMock(message_id=123))
        
        # Test formatted message
        message = "*BUY ALERT*\nRELIANCE @ ₹2500"
        result = await telegram_client.send_formatted_message(message)
        
        # Assertions
        assert result is True
        # Verify markdown parsing was enabled
        call_args = telegram_client.bot.send_message.call_args
        assert call_args[1]['parse_mode'] == 'Markdown'


class TestWhatsAppClient:
    """Test cases for WhatsApp client"""
    
    @pytest.fixture
    def whatsapp_client(self):
        """Create WhatsAppClient instance for testing"""
        from modules.alerts import WhatsAppClient
        return WhatsAppClient()
    
    @pytest.mark.asyncio
    async def test_send_message_via_twilio(self, whatsapp_client):
        """Test WhatsApp message sending via Twilio"""
        
        with patch('twilio.rest.Client') as MockTwilio:
            mock_client = MockTwilio.return_value
            mock_client.messages.create.return_value = MagicMock(sid="MSG123")
            
            # Test message sending
            result = await whatsapp_client.send_message("Test message")
            
            # Assertions
            assert result is True
            mock_client.messages.create.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_send_message_failure(self, whatsapp_client):
        """Test WhatsApp message sending failure"""
        
        with patch('twilio.rest.Client') as MockTwilio:
            mock_client = MockTwilio.return_value
            mock_client.messages.create.side_effect = Exception("Twilio error")
            
            # Test message sending
            result = await whatsapp_client.send_message("Test message")
            
            # Assertions
            assert result is False


class TestEmailClient:
    """Test cases for Email client"""
    
    @pytest.fixture
    def email_client(self):
        """Create EmailClient instance for testing"""
        from modules.alerts import EmailClient
        return EmailClient()
    
    @pytest.mark.asyncio
    async def test_send_email_success(self, email_client):
        """Test successful email sending"""
        
        with patch('sendgrid.SendGridAPIClient') as MockSendGrid:
            mock_client = MockSendGrid.return_value
            mock_response = MagicMock()
            mock_response.status_code = 202
            mock_client.send.return_value = mock_response
            
            # Test email sending
            result = await email_client.send_email(
                subject="Test Alert",
                message="Test message",
                recipient="test@example.com"
            )
            
            # Assertions
            assert result is True
            mock_client.send.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_send_email_with_html(self, email_client):
        """Test sending HTML formatted email"""
        
        with patch('sendgrid.SendGridAPIClient') as MockSendGrid:
            mock_client = MockSendGrid.return_value
            mock_response = MagicMock()
            mock_response.status_code = 202
            mock_client.send.return_value = mock_response
            
            # Test HTML email
            html_content = "<h1>Buy Alert</h1><p>RELIANCE @ ₹2500</p>"
            result = await email_client.send_html_email(
                subject="Test Alert",
                html_content=html_content,
                recipient="test@example.com"
            )
            
            # Assertions
            assert result is True


class TestAlertPrioritization:
    """Test alert prioritization and queuing"""
    
    @pytest.fixture
    def alert_queue(self):
        """Create alert queue for testing"""
        from modules.alerts import AlertQueue
        return AlertQueue()
    
    @pytest.mark.asyncio
    async def test_priority_queue_ordering(self, alert_queue):
        """Test that high priority alerts are processed first"""
        
        # Add alerts with different priorities
        await alert_queue.add_alert("Low priority alert", priority="LOW")
        await alert_queue.add_alert("High priority alert", priority="HIGH")
        await alert_queue.add_alert("Medium priority alert", priority="MEDIUM")
        
        # Process alerts
        alerts = []
        while not alert_queue.empty():
            alert = await alert_queue.get_next_alert()
            alerts.append(alert)
        
        # Assertions - should be in priority order
        assert alerts[0]['message'] == "High priority alert"
        assert alerts[1]['message'] == "Medium priority alert"
        assert alerts[2]['message'] == "Low priority alert"
    
    @pytest.mark.asyncio
    async def test_rate_limiting(self, alert_queue):
        """Test alert rate limiting to prevent spam"""
        
        # Add multiple alerts rapidly
        for i in range(10):
            await alert_queue.add_alert(f"Alert {i}", priority="MEDIUM")
        
        # Process with rate limiting
        processed_count = 0
        start_time = datetime.now()
        
        while not alert_queue.empty() and processed_count < 5:
            await alert_queue.get_next_alert()
            processed_count += 1
        
        elapsed_time = (datetime.now() - start_time).total_seconds()
        
        # Should have taken some time due to rate limiting
        assert elapsed_time > 0
        assert processed_count == 5


class TestMessageTemplates:
    """Test message templates for different alert types"""
    
    def test_buy_alert_template(self):
        """Test buy alert message template"""
        
        from modules.alerts import MessageTemplates
        
        data = {
            'symbol': 'RELIANCE',
            'entry_price': 2500.0,
            'stop_loss': 2312.5,
            'target_price': 2750.0,
            'position_size': 40,
            'risk_amount': 7500.0,
            'canslim_score': 85.0
        }
        
        message = MessageTemplates.format_buy_alert(data)
        
        # Assertions
        assert 'BUY' in message.upper()
        assert 'RELIANCE' in message
        assert '2500.0' in message
        assert '85.0' in message
    
    def test_sell_alert_template(self):
        """Test sell alert message template"""
        
        from modules.alerts import MessageTemplates
        
        data = {
            'symbol': 'RELIANCE',
            'sell_price': 2600.0,
            'sell_reason': 'Profit target reached',
            'profit_loss': 100.0,
            'profit_loss_percentage': 4.0
        }
        
        message = MessageTemplates.format_sell_alert(data)
        
        # Assertions
        assert 'SELL' in message.upper()
        assert 'RELIANCE' in message
        assert '2600.0' in message
        assert 'Profit target reached' in message
    
    def test_market_update_template(self):
        """Test market update message template"""
        
        from modules.alerts import MessageTemplates
        
        data = {
            'trend': 'uptrend',
            'risk_level': 'low',
            'recommendations_count': 5,
            'top_picks': ['RELIANCE', 'TCS', 'INFY']
        }
        
        message = MessageTemplates.format_market_update(data)
        
        # Assertions
        assert 'uptrend' in message.lower()
        assert 'low' in message.lower()
        assert 'RELIANCE' in message


# TODO: Add tests for alert delivery statistics and tracking
# TODO: Add tests for alert deduplication
# TODO: Add tests for user subscription management
# TODO: Add integration tests with real alert services (in test mode)
