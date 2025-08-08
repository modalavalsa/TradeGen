"""
TradeGen - Stock and Options Data Generator
A tool to access stock and options pricing data using yfinance and generate data matching specific criteria.
"""

import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Union
import warnings
import requests
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from tqdm import tqdm
warnings.filterwarnings('ignore')


class TradeGen:
    """Main class for accessing and generating stock/options data."""
    
    def __init__(self, max_workers: int = 10):
        self.data_cache = {}
        self.max_workers = max_workers
        self.ticker_cache = {}
    
    def get_stock_data(self, symbol: str, period: str = "1y", interval: str = "1d") -> pd.DataFrame:
        """
        Fetch stock pricing data for a given symbol.
        
        Args:
            symbol: Stock ticker symbol (e.g., 'AAPL', 'MSFT')
            period: Data period (1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y, 10y, ytd, max)
            interval: Data interval (1m, 2m, 5m, 15m, 30m, 60m, 90m, 1h, 1d, 5d, 1wk, 1mo, 3mo)
        
        Returns:
            DataFrame with OHLCV data
        """
        try:
            ticker = yf.Ticker(symbol)
            data = ticker.history(period=period, interval=interval)
            
            if data.empty:
                print(f"No data found for symbol: {symbol}")
                return pd.DataFrame()
            
            # Cache the data
            cache_key = f"{symbol}_{period}_{interval}"
            self.data_cache[cache_key] = data
            
            return data
        except Exception as e:
            print(f"Error fetching data for {symbol}: {e}")
            return pd.DataFrame()
    
    def get_options_data(self, symbol: str, expiration_date: Optional[str] = None) -> Dict:
        """
        Fetch options data for a given symbol.
        
        Args:
            symbol: Stock ticker symbol
            expiration_date: Specific expiration date (YYYY-MM-DD format), if None uses nearest expiration
        
        Returns:
            Dictionary containing calls and puts DataFrames
        """
        try:
            ticker = yf.Ticker(symbol)
            
            # Get available expiration dates
            expirations = ticker.options
            if not expirations:
                print(f"No options data available for {symbol}")
                return {"calls": pd.DataFrame(), "puts": pd.DataFrame()}
            
            # Use specified date or nearest expiration
            if expiration_date and expiration_date in expirations:
                exp_date = expiration_date
            else:
                exp_date = expirations[0]  # Nearest expiration
                if expiration_date:
                    print(f"Expiration date {expiration_date} not found. Using {exp_date}")
            
            # Get options chain
            options_chain = ticker.option_chain(exp_date)
            
            return {
                "calls": options_chain.calls,
                "puts": options_chain.puts,
                "expiration": exp_date
            }
        except Exception as e:
            print(f"Error fetching options data for {symbol}: {e}")
            return {"calls": pd.DataFrame(), "puts": pd.DataFrame()}
    
    def get_stock_info(self, symbol: str) -> Dict:
        """Get detailed stock information."""
        try:
            ticker = yf.Ticker(symbol)
            return ticker.info
        except Exception as e:
            print(f"Error fetching info for {symbol}: {e}")
            return {}
    
    def calculate_iv_rank(self, symbol: str, period_days: int = 252) -> float:
        """
        Calculate IV Rank for a stock (simplified approximation).
        IV Rank = (Current IV - 52-week IV Low) / (52-week IV High - 52-week IV Low) * 100
        
        Args:
            symbol: Stock ticker symbol
            period_days: Period for IV calculation (default 252 trading days = 1 year)
        
        Returns:
            IV Rank as percentage (0-100)
        """
        try:
            # Get historical data for volatility calculation
            stock_data = self.get_stock_data(symbol, period="1y", interval="1d")
            if stock_data.empty or len(stock_data) < 30:
                return 0.0
            
            # Calculate daily returns
            stock_data['Returns'] = stock_data['Close'].pct_change()
            
            # Calculate rolling 30-day implied volatility (annualized)
            rolling_window = 30
            stock_data['IV'] = stock_data['Returns'].rolling(window=rolling_window).std() * (252 ** 0.5) * 100
            
            # Remove NaN values
            iv_data = stock_data['IV'].dropna()
            if len(iv_data) < 10:
                return 0.0
            
            current_iv = iv_data.iloc[-1]
            iv_min = iv_data.min()
            iv_max = iv_data.max()
            
            # Calculate IV Rank
            if iv_max == iv_min:
                return 50.0  # Default to middle if no range
            
            iv_rank = ((current_iv - iv_min) / (iv_max - iv_min)) * 100
            return max(0, min(100, iv_rank))  # Clamp between 0-100
            
        except Exception as e:
            print(f"Error calculating IV rank for {symbol}: {e}")
            return 0.0
    
    def get_average_options_volume(self, symbol: str) -> float:
        """
        Get average daily options volume for a stock.
        
        Args:
            symbol: Stock ticker symbol
        
        Returns:
            Average daily options volume
        """
        try:
            options_data = self.get_options_data(symbol)
            if not options_data or (options_data['calls'].empty and options_data['puts'].empty):
                return 0.0
            
            total_volume = 0
            
            # Sum volume from calls and puts
            if not options_data['calls'].empty:
                calls_volume = options_data['calls']['volume'].fillna(0).sum()
                total_volume += calls_volume
            
            if not options_data['puts'].empty:
                puts_volume = options_data['puts']['volume'].fillna(0).sum()
                total_volume += puts_volume
            
            return float(total_volume)
            
        except Exception as e:
            print(f"Error getting options volume for {symbol}: {e}")
            return 0.0
    
    def generate_stocks_by_trading_criteria(self, symbols: List[str]) -> List[Dict]:
        """
        Generate a list of stocks matching specific trading criteria:
        - Stock Price > $20
        - Average stock trade volume > 1M per day
        - Average options trade volume > 1000 per day
        - IV Rank > 50
        
        Args:
            symbols: List of stock symbols to analyze
        
        Returns:
            List of dictionaries containing matching stocks with their data
        """
        matching_stocks = []
        
        print(f"Analyzing {len(symbols)} stocks for trading criteria...")
        
        for i, symbol in enumerate(symbols, 1):
            try:
                print(f"Processing {symbol} ({i}/{len(symbols)})...")
                
                # Get stock data (30 days for better volume average)
                stock_data = self.get_stock_data(symbol, period="1mo", interval="1d")
                if stock_data.empty:
                    continue
                
                # Current price check
                current_price = stock_data['Close'].iloc[-1]
                if current_price <= 20:
                    continue
                
                # Average volume check (exclude zeros and outliers)
                volumes = stock_data['Volume'][stock_data['Volume'] > 0]
                if volumes.empty:
                    continue
                
                avg_volume = volumes.mean()
                if avg_volume <= 1_000_000:
                    continue
                
                # Options volume check
                options_volume = self.get_average_options_volume(symbol)
                if options_volume <= 1000:
                    continue
                
                # IV Rank check
                iv_rank = self.calculate_iv_rank(symbol)
                if iv_rank <= 50:
                    continue
                
                # Get additional stock info
                stock_info = self.get_stock_info(symbol)
                
                # Stock passed all criteria
                stock_result = {
                    'symbol': symbol,
                    'price': round(current_price, 2),
                    'avg_volume': int(avg_volume),
                    'options_volume': int(options_volume),
                    'iv_rank': round(iv_rank, 1),
                    'market_cap': stock_info.get('marketCap', 0),
                    'sector': stock_info.get('sector', ''),
                    'company_name': stock_info.get('longName', symbol)
                }
                
                matching_stocks.append(stock_result)
                print(f"✓ {symbol} matches criteria: Price=${current_price:.2f}, Vol={avg_volume:,.0f}, OptVol={options_volume:.0f}, IV={iv_rank:.1f}%")
                
            except Exception as e:
                print(f"Error processing {symbol}: {e}")
                continue
        
        print(f"\nFound {len(matching_stocks)} stocks matching all criteria.")
        return matching_stocks
    
    def filter_stocks_by_criteria(self, symbols: List[str], criteria: Dict) -> List[Dict]:
        """
        Filter stocks based on specified criteria.
        
        Args:
            symbols: List of stock symbols to analyze
            criteria: Dictionary of filtering criteria
                     Examples:
                     - {'min_price': 50, 'max_price': 200}
                     - {'min_volume': 1000000}
                     - {'min_market_cap': 1000000000}
                     - {'sector': 'Technology'}
        
        Returns:
            List of dictionaries containing symbol and relevant data for matching stocks
        """
        matching_stocks = []
        
        for symbol in symbols:
            try:
                # Get stock data and info
                stock_data = self.get_stock_data(symbol, period="5d")
                stock_info = self.get_stock_info(symbol)
                
                if stock_data.empty:
                    continue
                
                current_price = stock_data['Close'].iloc[-1]
                current_volume = stock_data['Volume'].iloc[-1]
                
                # Check criteria
                matches = True
                
                if 'min_price' in criteria and current_price < criteria['min_price']:
                    matches = False
                if 'max_price' in criteria and current_price > criteria['max_price']:
                    matches = False
                if 'min_volume' in criteria and current_volume < criteria['min_volume']:
                    matches = False
                if 'max_volume' in criteria and current_volume > criteria['max_volume']:
                    matches = False
                if 'min_market_cap' in criteria:
                    market_cap = stock_info.get('marketCap', 0)
                    if market_cap < criteria['min_market_cap']:
                        matches = False
                if 'sector' in criteria:
                    sector = stock_info.get('sector', '')
                    if sector != criteria['sector']:
                        matches = False
                
                if matches:
                    matching_stocks.append({
                        'symbol': symbol,
                        'price': current_price,
                        'volume': current_volume,
                        'market_cap': stock_info.get('marketCap', 0),
                        'sector': stock_info.get('sector', ''),
                        'company_name': stock_info.get('longName', '')
                    })
                    
            except Exception as e:
                print(f"Error processing {symbol}: {e}")
                continue
        
        return matching_stocks
    
    def filter_options_by_criteria(self, symbol: str, criteria: Dict, option_type: str = "calls") -> pd.DataFrame:
        """
        Filter options based on specified criteria.
        
        Args:
            symbol: Stock ticker symbol
            criteria: Dictionary of filtering criteria
                     Examples:
                     - {'min_volume': 100, 'max_strike_distance': 10}
                     - {'min_open_interest': 50, 'in_the_money': True}
            option_type: "calls" or "puts"
        
        Returns:
            Filtered DataFrame of options
        """
        options_data = self.get_options_data(symbol)
        
        if option_type not in options_data or options_data[option_type].empty:
            return pd.DataFrame()
        
        options_df = options_data[option_type].copy()
        
        # Get current stock price for strike distance calculations
        stock_data = self.get_stock_data(symbol, period="1d")
        if not stock_data.empty:
            current_price = stock_data['Close'].iloc[-1]
        else:
            current_price = None
        
        # Apply filters
        if 'min_volume' in criteria:
            options_df = options_df[options_df['volume'] >= criteria['min_volume']]
        
        if 'min_open_interest' in criteria:
            options_df = options_df[options_df['openInterest'] >= criteria['min_open_interest']]
        
        if 'max_strike_distance' in criteria and current_price:
            strike_distance = abs(options_df['strike'] - current_price)
            options_df = options_df[strike_distance <= criteria['max_strike_distance']]
        
        if 'in_the_money' in criteria and current_price:
            if option_type == "calls":
                if criteria['in_the_money']:
                    options_df = options_df[options_df['strike'] < current_price]
                else:
                    options_df = options_df[options_df['strike'] >= current_price]
            else:  # puts
                if criteria['in_the_money']:
                    options_df = options_df[options_df['strike'] > current_price]
                else:
                    options_df = options_df[options_df['strike'] <= current_price]
        
        return options_df
    
    def generate_watchlist(self, symbols: List[str], criteria: Dict) -> pd.DataFrame:
        """
        Generate a watchlist of stocks/options matching criteria.
        
        Args:
            symbols: List of symbols to analyze
            criteria: Filtering criteria
        
        Returns:
            DataFrame with watchlist results
        """
        matching_stocks = self.filter_stocks_by_criteria(symbols, criteria)
        
        if not matching_stocks:
            return pd.DataFrame()
        
        return pd.DataFrame(matching_stocks)
    
    def get_all_nyse_nasdaq_tickers(self, use_cache: bool = True) -> List[str]:
        """
        Fetch all NYSE and NASDAQ ticker symbols.
        
        Args:
            use_cache: Whether to use cached ticker list if available
        
        Returns:
            List of ticker symbols
        """
        cache_key = "all_tickers"
        
        if use_cache and cache_key in self.ticker_cache:
            print(f"Using cached ticker list with {len(self.ticker_cache[cache_key])} symbols")
            return self.ticker_cache[cache_key]
        
        print("Fetching NYSE and NASDAQ ticker lists...")
        all_tickers = []
        
        try:
            # Get S&P 500 tickers
            print("Fetching S&P 500 tickers...")
            sp500_url = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"
            sp500_tables = pd.read_html(sp500_url)
            sp500_tickers = sp500_tables[0]['Symbol'].tolist()
            all_tickers.extend(sp500_tickers)
            
            # Get NASDAQ 100 tickers
            print("Fetching NASDAQ 100 tickers...")
            nasdaq100_url = "https://en.wikipedia.org/wiki/Nasdaq-100"
            nasdaq100_tables = pd.read_html(nasdaq100_url)
            nasdaq100_tickers = nasdaq100_tables[4]['Ticker'].tolist()
            all_tickers.extend(nasdaq100_tickers)
            
            # Add additional major tickers
            additional_tickers = [
                # Major tech stocks
                'AAPL', 'MSFT', 'GOOGL', 'GOOG', 'AMZN', 'TSLA', 'META', 'NVDA',
                'NFLX', 'ADBE', 'CRM', 'ORCL', 'CSCO', 'AVGO', 'TXN', 'QCOM',
                # Major financial stocks
                'JPM', 'BAC', 'WFC', 'GS', 'MS', 'C', 'AXP', 'BLK', 'SCHW',
                # Major healthcare stocks
                'JNJ', 'PFE', 'UNH', 'ABBV', 'MRK', 'TMO', 'ABT', 'LLY', 'BMY',
                # Major consumer stocks
                'WMT', 'HD', 'PG', 'KO', 'PEP', 'NKE', 'SBUX', 'MCD', 'DIS',
                # Major industrial stocks
                'GE', 'CAT', 'BA', 'MMM', 'HON', 'UPS', 'RTX', 'LMT', 'NOC',
                # Major energy stocks
                'XOM', 'CVX', 'COP', 'EOG', 'SLB', 'PSX', 'VLO', 'MPC', 'KMI'
            ]
            all_tickers.extend(additional_tickers)
            
            # Remove duplicates and sort
            all_tickers = sorted(list(set(all_tickers)))
            
            print(f"Successfully fetched {len(all_tickers)} ticker symbols")
            
            # Cache the results
            self.ticker_cache[cache_key] = all_tickers
            
            return all_tickers
            
        except Exception as e:
            print(f"Error fetching ticker lists: {e}")
            # Fallback to a smaller list of major tickers
            fallback_tickers = [
                'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'TSLA', 'META', 'NVDA', 'JPM',
                'JNJ', 'V', 'PG', 'UNH', 'HD', 'MA', 'BAC', 'DIS', 'XOM', 'CVX',
                'WMT', 'KO', 'PFE', 'NFLX', 'ADBE', 'CRM', 'ORCL', 'CSCO'
            ]
            print(f"Using fallback ticker list with {len(fallback_tickers)} symbols")
            self.ticker_cache[cache_key] = fallback_tickers
            return fallback_tickers
    
    def _fetch_single_stock_data(self, symbol: str, criteria: Dict) -> Optional[Dict]:
        """
        Fetch data for a single stock symbol with error handling.
        
        Args:
            symbol: Stock ticker symbol
            criteria: Filtering criteria
        
        Returns:
            Stock data dictionary if it matches criteria, None otherwise
        """
        try:
            # Get stock data and info
            stock_data = self.get_stock_data(symbol, period="5d")
            if stock_data.empty:
                return None
            
            stock_info = self.get_stock_info(symbol)
            
            current_price = stock_data['Close'].iloc[-1]
            current_volume = stock_data['Volume'].iloc[-1]
            
            # Check criteria
            matches = True
            
            if 'min_price' in criteria and current_price < criteria['min_price']:
                matches = False
            if 'max_price' in criteria and current_price > criteria['max_price']:
                matches = False
            if 'min_volume' in criteria and current_volume < criteria['min_volume']:
                matches = False
            if 'max_volume' in criteria and current_volume > criteria['max_volume']:
                matches = False
            if 'min_market_cap' in criteria:
                market_cap = stock_info.get('marketCap', 0)
                if market_cap < criteria['min_market_cap']:
                    matches = False
            if 'sector' in criteria:
                sector = stock_info.get('sector', '')
                if sector != criteria['sector']:
                    matches = False
            
            if matches:
                return {
                    'symbol': symbol,
                    'price': current_price,
                    'volume': current_volume,
                    'market_cap': stock_info.get('marketCap', 0),
                    'sector': stock_info.get('sector', ''),
                    'company_name': stock_info.get('longName', ''),
                    'pe_ratio': stock_info.get('trailingPE', 0),
                    'dividend_yield': stock_info.get('dividendYield', 0),
                    'beta': stock_info.get('beta', 0)
                }
            
            return None
            
        except Exception as e:
            print(f"Error processing {symbol}: {e}")
            return None
    
    def scan_all_exchanges(self, criteria: Dict, max_results: int = 100) -> pd.DataFrame:
        """
        Scan all NYSE and NASDAQ tickers for stocks matching criteria.
        
        Args:
            criteria: Dictionary of filtering criteria
            max_results: Maximum number of results to return
        
        Returns:
            DataFrame with matching stocks
        """
        print("Starting comprehensive exchange scan...")
        
        # Get all tickers
        all_tickers = self.get_all_nyse_nasdaq_tickers()
        
        print(f"Scanning {len(all_tickers)} tickers with {self.max_workers} workers...")
        
        matching_stocks = []
        
        # Use ThreadPoolExecutor for concurrent processing
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # Submit all tasks
            future_to_symbol = {
                executor.submit(self._fetch_single_stock_data, symbol, criteria): symbol 
                for symbol in all_tickers
            }
            
            # Process completed tasks with progress bar
            with tqdm(total=len(all_tickers), desc="Scanning tickers") as pbar:
                for future in as_completed(future_to_symbol):
                    symbol = future_to_symbol[future]
                    try:
                        result = future.result(timeout=30)  # 30 second timeout per stock
                        if result:
                            matching_stocks.append(result)
                            
                        # Stop if we've reached max results
                        if len(matching_stocks) >= max_results:
                            print(f"Reached maximum results limit ({max_results})")
                            break
                            
                    except Exception as e:
                        print(f"Error with {symbol}: {e}")
                    finally:
                        pbar.update(1)
        
        print(f"Scan complete! Found {len(matching_stocks)} matching stocks")
        
        if not matching_stocks:
            return pd.DataFrame()
        
        return pd.DataFrame(matching_stocks)
    
    def scan_by_sector(self, sector: str, additional_criteria: Dict = None) -> pd.DataFrame:
        """
        Scan for stocks in a specific sector.
        
        Args:
            sector: Target sector (e.g., "Technology", "Healthcare")
            additional_criteria: Additional filtering criteria
        
        Returns:
            DataFrame with matching stocks in the sector
        """
        criteria = {'sector': sector}
        if additional_criteria:
            criteria.update(additional_criteria)
        
        return self.scan_all_exchanges(criteria)
    
    def scan_by_price_range(self, min_price: float, max_price: float, 
                           additional_criteria: Dict = None) -> pd.DataFrame:
        """
        Scan for stocks within a specific price range.
        
        Args:
            min_price: Minimum stock price
            max_price: Maximum stock price
            additional_criteria: Additional filtering criteria
        
        Returns:
            DataFrame with matching stocks in the price range
        """
        criteria = {'min_price': min_price, 'max_price': max_price}
        if additional_criteria:
            criteria.update(additional_criteria)
        
        return self.scan_all_exchanges(criteria)
    
    def scan_high_volume_stocks(self, min_volume: int = 1000000, 
                               additional_criteria: Dict = None) -> pd.DataFrame:
        """
        Scan for high-volume stocks.
        
        Args:
            min_volume: Minimum trading volume
            additional_criteria: Additional filtering criteria
        
        Returns:
            DataFrame with high-volume stocks
        """
        criteria = {'min_volume': min_volume}
        if additional_criteria:
            criteria.update(additional_criteria)
        
        return self.scan_all_exchanges(criteria)


def main():
    """Example usage of TradeGen with exchange scanning."""
    tg = TradeGen(max_workers=5)  # Use 5 workers for demo
    
    # Example 1: Get stock data
    print("=== Example 1: Stock Data ===")
    aapl_data = tg.get_stock_data("AAPL", period="1mo")
    if not aapl_data.empty:
        print(f"AAPL data shape: {aapl_data.shape}")
        print(f"Latest close price: ${aapl_data['Close'].iloc[-1]:.2f}")
        print(f"Latest volume: {aapl_data['Volume'].iloc[-1]:,}")
    
    # Example 2: Get options data
    print("\n=== Example 2: Options Data ===")
    aapl_options = tg.get_options_data("AAPL")
    if not aapl_options["calls"].empty:
        print(f"AAPL calls available: {len(aapl_options['calls'])}")
        print(f"Expiration date: {aapl_options['expiration']}")
    
    # Example 3: Get all NYSE/NASDAQ tickers
    print("\n=== Example 3: NYSE/NASDAQ Ticker List ===")
    all_tickers = tg.get_all_nyse_nasdaq_tickers()
    print(f"Total tickers available: {len(all_tickers)}")
    print(f"Sample tickers: {all_tickers[:10]}")
    
    # Example 4: Scan by price range
    print("\n=== Example 4: Price Range Scan ===")
    price_range_results = tg.scan_by_price_range(
        min_price=50, 
        max_price=200, 
        additional_criteria={'min_volume': 5000000}
    )
    if not price_range_results.empty:
        print(f"Found {len(price_range_results)} stocks in $50-$200 range with high volume:")
        print(price_range_results[['symbol', 'price', 'volume', 'company_name']].head().to_string(index=False))
    
    # Example 5: Scan by sector
    print("\n=== Example 5: Technology Sector Scan ===")
    tech_results = tg.scan_by_sector(
        sector="Technology",
        additional_criteria={'min_price': 100}
    )
    if not tech_results.empty:
        print(f"Found {len(tech_results)} technology stocks over $100:")
        print(tech_results[['symbol', 'price', 'sector', 'company_name']].head().to_string(index=False))
    
    # Example 6: High volume stock scan
    print("\n=== Example 6: High Volume Stock Scan ===")
    high_volume_results = tg.scan_high_volume_stocks(
        min_volume=10000000,
        additional_criteria={'min_price': 20}
    )
    if not high_volume_results.empty:
        print(f"Found {len(high_volume_results)} high-volume stocks:")
        print(high_volume_results[['symbol', 'price', 'volume', 'company_name']].head().to_string(index=False))
    
    # Example 7: Custom comprehensive scan
    print("\n=== Example 7: Custom Comprehensive Scan ===")
    custom_criteria = {
        'min_price': 25,
        'max_price': 500,
        'min_volume': 1000000,
        'min_market_cap': 1000000000  # $1B market cap
    }
    
    comprehensive_results = tg.scan_all_exchanges(custom_criteria, max_results=20)
    if not comprehensive_results.empty:
        print(f"Found {len(comprehensive_results)} stocks matching custom criteria:")
        print(comprehensive_results[['symbol', 'price', 'volume', 'market_cap', 'company_name']].to_string(index=False))


if __name__ == "__main__":
    main()