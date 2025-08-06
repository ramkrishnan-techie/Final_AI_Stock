# CANSLIM Jarvis 10x System - Project Structure

## Overview
Complete project scaffolding for a professional-grade CANSLIM stock analysis system based on William O'Neil's methodology. This system provides automated stock screening, analysis, and alert generation for the Indian stock market.

## Project Structure

```
jarvis_canslim_10x/
├── config/
│   ├── config.yaml              # System configuration with CANSLIM parameters
│   └── credentials.env          # API keys and credentials (template)
├── data/                        # Data storage directory
├── db/                         # Database files
├── logs/                       # System logs
├── modules/                    # Core system modules
│   ├── data_fetch.py           # Multi-source data fetching with fallback
│   ├── data_clean.py           # Data cleaning and normalization
│   ├── canslim.py              # Core CANSLIM analysis engine
│   ├── trade_engine.py         # Position sizing and risk management
│   ├── ai_analyst.py           # AI-powered analysis (GPT-4, Perplexity)
│   ├── alerts.py               # Multi-channel alert system
│   ├── market_health.py        # Market direction analysis
│   ├── sector_analysis.py      # Sector leadership analysis
│   ├── scheduler.py            # Task scheduling and automation
│   └── utils.py                # Utility functions and helpers
├── tests/                      # Test suite
│   ├── conftest.py             # Test configuration and fixtures
│   ├── test_canslim.py         # CANSLIM analysis tests
│   ├── test_data_fetch.py      # Data fetching tests
│   ├── test_alerts.py          # Alert system tests
│   └── test_trade_engine.py    # Trading engine tests
├── talib-build/                # TA-Lib build files
├── requirements.txt            # Python dependencies
├── main.py                     # Main orchestrator script
└── ta_lib-0.6.4-cp313-cp313-win_amd64.whl  # TA-Lib wheel file
```

## System Components

### 1. Configuration Management (`config/`)
- **config.yaml**: Central system configuration with CANSLIM parameters, trading settings, and data source hierarchy
- **credentials.env**: Secure storage for API keys (Kite, OpenAI, Telegram, etc.)

### 2. Core Analysis Engine (`modules/`)

#### Data Layer
- **data_fetch.py**: Multi-source data fetching with fallback hierarchy (Kite → NSE → Yahoo → Screener)
- **data_clean.py**: Data cleaning, validation, and normalization across sources

#### CANSLIM Analysis
- **canslim.py**: Implementation of William O'Neil's CANSLIM methodology
  - C: Current quarterly earnings per share
  - A: Annual earnings increases
  - N: New products, new management, new highs
  - S: Supply and demand
  - L: Leader or laggard
  - I: Institutional sponsorship
  - M: Market direction

#### Trading & Risk Management
- **trade_engine.py**: Position sizing, stop loss management, pyramiding logic
- **market_health.py**: Market direction analysis using distribution days
- **sector_analysis.py**: Sector leadership and rotation analysis

#### AI & Alerts
- **ai_analyst.py**: AI-powered analysis using GPT-4 and Perplexity APIs
- **alerts.py**: Multi-channel alert delivery (Telegram, WhatsApp, Email)

#### Automation
- **scheduler.py**: Daily scans at 8:45 AM IST, EOD analysis, maintenance tasks
- **utils.py**: Core utilities, configuration management, caching, calculations

### 3. Main Application (`main.py`)
Orchestrator script with three modes:
- **Scan Mode**: Single CANSLIM scan with alerts
- **Daemon Mode**: Continuous operation with scheduled tasks
- **Test Mode**: System validation and health checks

### 4. Test Suite (`tests/`)
Comprehensive test coverage for all system components:
- Unit tests for individual modules
- Integration tests for data flows
- Mock objects for external APIs
- Test fixtures and sample data

## Key Features

### CANSLIM Analysis Engine
- Complete implementation of all 7 CANSLIM factors
- Composite scoring and trade signal generation
- Stock screening and filtering capabilities
- Real-time analysis updates

### Multi-Source Data Integration
- Primary: Kite Connect API
- Fallback: NSE API, Yahoo Finance, Screener.in
- Automatic failover and data quality validation
- Support for historical and real-time data

### Risk Management
- Position sizing based on risk percentage (default 2%)
- Stop loss calculation (7.5% or ATR-based)
- Portfolio risk monitoring
- Sector concentration limits

### Alert System
- Multi-channel delivery (Telegram primary, WhatsApp, Email backup)
- Formatted messages with trade details
- Priority queuing and rate limiting
- Retry logic for failed deliveries

### AI Integration
- GPT-4 for market analysis and pattern recognition
- Perplexity for real-time news sentiment
- Automated narrative generation
- Chart pattern detection

### Automation & Scheduling
- Daily pre-market scans at 8:45 AM IST
- End-of-day portfolio analysis
- Token refresh and maintenance
- Health monitoring and alerting

## Configuration Highlights

### Trading Parameters
- Capital: ₹10,00,000 (configurable)
- Risk per trade: 2%
- Stop loss: 7.5%
- Max positions: 10

### CANSLIM Thresholds
- Min EPS growth: 25%
- Min sales growth: 25%
- Min ROE: 15%
- Price range: ₹20 - ₹5,000

### Data Sources Priority
1. Kite Connect (primary)
2. NSE API (fallback)
3. Yahoo Finance (fallback)
4. Screener.in (fallback)

## Usage

### Installation
```bash
# Install dependencies
pip install -r requirements.txt

# Configure credentials
cp config/credentials.env.template config/credentials.env
# Edit credentials.env with your API keys
```

### Running the System
```bash
# Single scan
python main.py --mode scan

# Daemon mode (continuous)
python main.py --mode daemon

# Test mode
python main.py --mode test
```

### Testing
```bash
# Run all tests
pytest tests/

# Run specific test module
pytest tests/test_canslim.py -v

# Run with coverage
pytest tests/ --cov=modules --cov-report=html
```

## Dependencies

### Core Analysis
- pandas, numpy, scipy (data analysis)
- TA-Lib (technical analysis)
- yfinance, nsepy (market data)

### Database & Caching
- SQLAlchemy, psycopg2 (PostgreSQL)
- redis (caching)

### API & Communication
- aiohttp, requests (HTTP clients)
- python-telegram-bot (Telegram)
- twilio (WhatsApp)
- sendgrid (Email)

### AI & ML
- openai (GPT-4)
- anthropic (Claude)
- scikit-learn (ML)

### Scheduling & Utilities
- schedule, apscheduler (task scheduling)
- pytz (timezone handling)
- pyyaml (configuration)

## Development Status

### ✅ Completed
- Complete project structure
- All module files with detailed class structures
- Configuration management system
- Comprehensive documentation
- Test suite framework
- Main orchestrator script
- Requirements specification

### 🚧 Next Steps (Implementation Phase)
1. Install dependencies: `pip install -r requirements.txt`
2. Configure API credentials in `config/credentials.env`
3. Implement core logic in each module (TODO comments provided)
4. Set up database schema
5. Test data source integrations
6. Configure alert channels
7. Run comprehensive testing
8. Deploy in production environment

## Architecture Notes

### Design Principles
- Modular architecture for easy maintenance
- Fallback mechanisms for reliability
- Comprehensive error handling
- Scalable and configurable design
- Professional logging and monitoring

### Security Considerations
- API keys stored in environment variables
- Secure credential management
- Rate limiting for API calls
- Input validation and sanitization

### Performance Optimization
- Async operations for concurrent data fetching
- Caching layer for frequently accessed data
- Efficient data structures for large datasets
- Background processing for alerts

This scaffold provides a solid foundation for implementing a professional-grade CANSLIM analysis system. Each module contains detailed method signatures, documentation, and TODO comments to guide the implementation process.
