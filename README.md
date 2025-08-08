# TradeGen - Stock and Options Data Generator

A Python tool for accessing stock and options pricing data using yfinance and generating data matching specific criteria.

## Features

- **Stock Data Access**: Fetch historical stock pricing data with customizable periods and intervals
- **Options Data Access**: Retrieve options chains with calls and puts data
- **Data Filtering**: Filter stocks and options based on various criteria
- **Watchlist Generation**: Create custom watchlists based on your trading criteria

## Installation

1. Install required dependencies:
```bash
pip install -r requirements.txt
```

## Usage

### Basic Usage

```python
from tradegen import TradeGen

# Initialize TradeGen
tg = TradeGen()

# Get stock data
stock_data = tg.get_stock_data("AAPL", period="1y", interval="1d")

# Get options data
options_data = tg.get_options_data("AAPL")

# Get stock information
stock_info = tg.get_stock_info("AAPL")
```

### Filtering Stocks by Criteria

```python
# Define criteria
criteria = {
    "min_price": 50,
    "max_price": 200,
    "min_volume": 1000000,
    "min_market_cap": 1000000000,
    "sector": "Technology"
}

# Filter stocks
symbols = ["AAPL", "MSFT", "GOOGL", "AMZN", "TSLA"]
matching_stocks = tg.filter_stocks_by_criteria(symbols, criteria)
```

### Filtering Options by Criteria

```python
# Define options criteria
options_criteria = {
    "min_volume": 100,
    "min_open_interest": 50,
    "max_strike_distance": 10,
    "in_the_money": True
}

# Filter options
filtered_options = tg.filter_options_by_criteria("AAPL", options_criteria, "calls")
```

### Generate Watchlist

```python
# Generate a watchlist based on criteria
watchlist = tg.generate_watchlist(symbols, criteria)
print(watchlist)
```

## Available Criteria

### Stock Filtering Criteria
- `min_price`: Minimum stock price
- `max_price`: Maximum stock price
- `min_volume`: Minimum trading volume
- `max_volume`: Maximum trading volume
- `min_market_cap`: Minimum market capitalization
- `sector`: Specific sector (e.g., "Technology", "Healthcare")

### Options Filtering Criteria
- `min_volume`: Minimum options volume
- `min_open_interest`: Minimum open interest
- `max_strike_distance`: Maximum distance from current stock price
- `in_the_money`: Boolean for ITM/OTM options

## Example

Run the example script:
```bash
python tradegen.py
```

This will demonstrate:
1. Fetching stock data for AAPL
2. Getting options data
3. Filtering stocks by criteria
4. Generating a watchlist

## Requirements

- Python 3.7+
- yfinance
- pandas
- numpy
- matplotlib
- seaborn

## License

MIT License
