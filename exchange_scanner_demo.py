#!/usr/bin/env python3
"""
TradeGen Exchange Scanner Demo
Demonstrates comprehensive NYSE and NASDAQ scanning capabilities.
"""

from tradegen import TradeGen
import pandas as pd

def demo_exchange_scanning():
    """Demonstrate the exchange scanning capabilities."""
    print("🚀 TradeGen Exchange Scanner Demo")
    print("=" * 50)
    
    # Initialize TradeGen with moderate concurrency
    tg = TradeGen(max_workers=8)
    
    # Demo 1: Get ticker list
    print("\n📋 Demo 1: Fetching NYSE/NASDAQ Ticker Lists")
    print("-" * 40)
    tickers = tg.get_all_nyse_nasdaq_tickers()
    print(f"✅ Successfully loaded {len(tickers)} ticker symbols")
    print(f"Sample tickers: {', '.join(tickers[:15])}")
    
    # Demo 2: Price range scanning
    print("\n💰 Demo 2: Price Range Scanning ($20-$100)")
    print("-" * 40)
    price_results = tg.scan_by_price_range(
        min_price=20,
        max_price=100,
        additional_criteria={'min_volume': 2000000}
    )
    
    if not price_results.empty:
        print(f"✅ Found {len(price_results)} stocks in price range:")
        display_cols = ['symbol', 'price', 'volume', 'market_cap', 'company_name']
        print(price_results[display_cols].head(10).to_string(index=False))
    else:
        print("❌ No stocks found in this price range")
    
    # Demo 3: Sector scanning
    print("\n🏥 Demo 3: Healthcare Sector Scanning")
    print("-" * 40)
    healthcare_results = tg.scan_by_sector(
        sector="Healthcare",
        additional_criteria={'min_price': 30, 'min_volume': 500000}
    )
    
    if not healthcare_results.empty:
        print(f"✅ Found {len(healthcare_results)} healthcare stocks:")
        display_cols = ['symbol', 'price', 'sector', 'pe_ratio', 'company_name']
        print(healthcare_results[display_cols].head(8).to_string(index=False))
    else:
        print("❌ No healthcare stocks found matching criteria")
    
    # Demo 4: High volume scanning
    print("\n📈 Demo 4: High Volume Stock Scanning (>5M volume)")
    print("-" * 40)
    volume_results = tg.scan_high_volume_stocks(
        min_volume=5000000,
        additional_criteria={'min_price': 50}
    )
    
    if not volume_results.empty:
        print(f"✅ Found {len(volume_results)} high-volume stocks:")
        display_cols = ['symbol', 'price', 'volume', 'beta', 'company_name']
        print(volume_results[display_cols].head(8).to_string(index=False))
    else:
        print("❌ No high-volume stocks found")
    
    # Demo 5: Custom comprehensive scan
    print("\n🎯 Demo 5: Custom Multi-Criteria Scan")
    print("-" * 40)
    custom_criteria = {
        'min_price': 40,
        'max_price': 300,
        'min_volume': 1000000,
        'min_market_cap': 5000000000  # $5B market cap
    }
    
    print("Criteria:")
    print(f"  • Price: ${custom_criteria['min_price']}-${custom_criteria['max_price']}")
    print(f"  • Volume: >{custom_criteria['min_volume']:,}")
    print(f"  • Market Cap: >${custom_criteria['min_market_cap']:,}")
    
    custom_results = tg.scan_all_exchanges(custom_criteria, max_results=15)
    
    if not custom_results.empty:
        print(f"\n✅ Found {len(custom_results)} stocks matching all criteria:")
        display_cols = ['symbol', 'price', 'volume', 'market_cap', 'dividend_yield', 'company_name']
        print(custom_results[display_cols].to_string(index=False))
        
        # Show some statistics
        print(f"\n📊 Statistics:")
        print(f"  • Average Price: ${custom_results['price'].mean():.2f}")
        print(f"  • Average Volume: {custom_results['volume'].mean():,.0f}")
        print(f"  • Average Market Cap: ${custom_results['market_cap'].mean():,.0f}")
        
        # Show sector distribution
        if 'sector' in custom_results.columns:
            sector_counts = custom_results['sector'].value_counts()
            print(f"\n🏢 Sector Distribution:")
            for sector, count in sector_counts.head(5).items():
                print(f"  • {sector}: {count} stocks")
    else:
        print("❌ No stocks found matching all criteria")
    
    print("\n🎉 Demo Complete!")
    print("=" * 50)

def quick_scan_demo():
    """Quick demonstration with fewer API calls."""
    print("\n⚡ Quick Scan Demo (Limited API calls)")
    print("-" * 40)
    
    tg = TradeGen(max_workers=3)
    
    # Quick price range scan with fewer results
    results = tg.scan_by_price_range(
        min_price=100,
        max_price=500,
        additional_criteria={'min_volume': 10000000}
    )
    
    if not results.empty:
        print(f"Found {len(results)} high-priced, high-volume stocks:")
        print(results[['symbol', 'price', 'volume', 'company_name']].head().to_string(index=False))
    else:
        print("No stocks found in quick scan")

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "--quick":
        quick_scan_demo()
    else:
        demo_exchange_scanning()
