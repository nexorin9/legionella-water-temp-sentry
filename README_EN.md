# Legionella Water Temp Sentry - Legionnaires' Disease Water Temperature Early Warning System

## Project Overview

Legionella Water Temp Sentry — connects IoT temperature sensor data from water taps, establishes EWMA control charts within the Legionella繁殖 temperature range (20–45°C), and provides early warnings to logistics and infection control departments when water systems experience abnormal temperature rises, preventing Legionnaires' disease outbreaks.

## Core Modules

- **Python Data Adapter Layer**: IoT simulation / real MQTT/Modbus data source connection
- **SPC/EWMA Analysis Engine**: Exponentially Weighted Moving Average control chart for temperature drift detection
- **Alert Rule Engine**: Multi-level alerts (Info/Warning/Critical)
- **CLI Interface**: Command-line analysis tool
- **HTML Visualization Dashboard**: Temperature time series + EWMA control chart + alert timeline

## Tech Stack

- Python 3.11+
- pandas / numpy (data processing)
- matplotlib (visualization)
- rich (colored terminal output)
- fastapi / uvicorn (optional API service)

## Installation

```bash
# Clone the project
git clone <repository-url>
cd legionella-water-temp-sentry

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

## Usage

### CLI Analysis

```bash
# Basic analysis
python -m src.cli --input data/sample_readings.csv --lambda 0.2 --l-limit 2.5

# Output JSON format
python -m src.cli --input data/sample_readings.csv --lambda 0.2 --l-limit 2.5 --output-format json

# Export Excel report
python -m src.cli --input data/sample_readings.csv --lambda 0.2 --l-limit 2.5 --export-excel
```

### Parameter Reference

| Parameter | Description | Default |
|------|------|--------|
| `--input` | Input CSV file path | Required |
| `--lambda` | EWMA smoothing coefficient | 0.2 |
| `--l-limit` | Control limit coefficient | 2.5 |
| `--output-format` | Output format (text/json) | text |
| `--severity-filter` | Alert severity filter | all |
| `--sensor-filter` | Sensor ID filter | all |

### Generate Sample Data

```bash
python -m src.data_simulator
```

## Project Structure

```
legionella-water-temp-sentry/
├── README.md
├── requirements.txt
├── .gitignore
├── buymeacoffee.png
├── src/
│   ├── __init__.py
│   ├── data_simulator.py    # IoT data simulation
│   ├── ewma_engine.py       # EWMA control chart engine
│   ├── alert_engine.py      # Alert rule engine
│   ├── cli.py               # CLI main program
│   └── html_reporter.py     # HTML report generation
├── data/                    # Data directory
├── tests/                   # Test directory
└── docs/                    # Documentation directory
```

## EWMA Control Chart Reference

EWMA (Exponentially Weighted Moving Average) control charts are suitable for detecting continuous small drifts, particularly for Legionella temperature monitoring scenarios:

- **Target Value**: Cold water system 20°C, hot water system 50°C
- **Control Limits**: UCL/LCL calculated based on historical data
- **Lambda**: Smoothing coefficient; smaller values are more sensitive to historical data (recommended: 0.2)

## Alert Levels

| Level | Temperature Range | Description |
|------|----------|------|
| Info | < 20°C | Low temperature alert (freeze prevention) |
| Warning | 20-45°C | Legionella breeding range |
| Critical | > 45°C | High temperature alert (scalding risk) |

## Development

```bash
# Run tests
pytest tests/ -v

# Code formatting
ruff format .
ruff check .

# Generate coverage report
pytest --cov=src --cov-report=html
```

## License

MIT License