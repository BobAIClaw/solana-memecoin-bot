#!/usr/bin/env python3
"""
Solana Memecoin Trading Bot
============================
Main entry point for the trading bot.
"""

import os
import sys
import time
import signal
import argparse
from datetime import datetime

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from services.jupiter_price import JupiterPriceService
from services.paper_trader import PaperTrader
from strategies.momentum import MomentumStrategy


class MemecoinBot:
    """Main trading bot class."""
    
    def __init__(self, config_path: str = None):
        self.running = False
        
        # Load configuration
        self.config = self._load_config(config_path)
        
        # Initialize services
        self.price_service = JupiterPriceService(
            api_key=self.config.get("JUPITER_API_KEY", "")
        )
        
        # Initialize paper trader
        self.trader = PaperTrader(
            initial_balance=self.config.get("PAPER_BALANCE", 100.0)
        )
        
        # Initialize strategies
        self.strategy = MomentumStrategy(
            min_price_change=self.config.get("MOMENTUM_MIN_PRICE_CHANGE", 0.10),
            min_volume_ratio=self.config.get("MOMENTUM_MIN_VOLUME_RATIO", 2.0),
        )
        
        # Watch tokens
        self.watch_tokens = self.config.get("WATCH_TOKENS", [])
        
        # Timing
        self.price_interval = self.config.get("PRICE_CHECK_INTERVAL", 5)
        self.scan_interval = self.config.get("SCAN_INTERVAL", 30)
        
        # Last prices for change detection
        self.last_prices = {}
        
    def _load_config(self, config_path: str = None) -> dict:
        """Load configuration from file."""
        if config_path is None:
            config_path = os.path.join(
                os.path.dirname(__file__), 
                "config.yaml"
            )
        
        config = {
            "MODE": "paper",
            "JUPITER_API_KEY": os.getenv("JUPITER_API_KEY", ""),
            "SOLANA_RPC_URL": os.getenv("SOLANA_RPC_URL", "https://api.mainnet-beta.solana.com"),
            "PAPER_BALANCE": 100.0,
            "PRICE_CHECK_INTERVAL": 5,
            "SCAN_INTERVAL": 30,
            "WATCH_TOKENS": [],
            "MOMENTUM_MIN_PRICE_CHANGE": 0.10,
            "MOMENTUM_MIN_VOLUME_RATIO": 2.0,
            "MAX_POSITION_SIZE": 0.05,
            "MAX_POSITIONS": 2,
            "STOP_LOSS": -0.10,
            "TAKE_PROFIT": 0.20,
        }
        
        if os.path.exists(config_path):
            import yaml
            with open(config_path, "r") as f:
                file_config = yaml.safe_load(f)
                if file_config:
                    config.update(file_config)
        
        return config
    
    def start(self):
        """Start the bot."""
        self.running = True
        
        print("="*50)
        print("🪐 Solana Memecoin Bot Starting...")
        print("="*50)
        print(f"Mode: {self.config['MODE'].upper()}")
        print(f"Initial Balance: ${self.config['PAPER_BALANCE']:.2f}")
        print(f"Watch Tokens: {len(self.watch_tokens)}")
        print("="*50)
        
        # Setup signal handlers
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
        
        self.main_loop()
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals."""
        print("\n🛑 Shutting down...")
        self.running = False
        self.trader.print_status()
        sys.exit(0)
    
    def main_loop(self):
        """Main trading loop."""
        last_scan = 0
        
        while self.running:
            try:
                current_time = time.time()
                
                # Fetch prices continuously
                if self.watch_tokens:
                    prices = self.price_service.get_prices(self.watch_tokens)
                    
                    if prices:
                        self._process_prices(prices)
                
                # Run strategy scan periodically
                if current_time - last_scan >= self.scan_interval:
                    self._run_scan()
                    last_scan = current_time
                
                # Sleep before next iteration
                time.sleep(self.price_interval)
                
            except Exception as e:
                print(f"Error in main loop: {e}")
                time.sleep(5)
    
    def _process_prices(self, prices: dict):
        """Process incoming prices."""
        # Update last prices
        for mint, price in prices.items():
            if mint in self.last_prices and self.last_prices[mint] != price:
                # Price changed - let strategy analyze
                signal = self.strategy.analyze(mint, price)
                
                if signal and signal.get("signal") == "BUY":
                    self._handle_buy_signal(mint, price, signal)
            
            self.last_prices[mint] = price
        
        # Check open positions for exit signals
        self._check_exits(prices)
    
    def _handle_buy_signal(self, mint: str, price: float, signal: dict):
        """Handle a buy signal."""
        # Check if we can open new position
        if len(self.trader.positions) >= self.config["MAX_POSITIONS"]:
            return
        
        # Calculate position size
        max_position = self.config["PAPER_BALANCE"] * self.config["MAX_POSITION_SIZE"]
        
        # Get symbol
        symbol = self.price_service.find_token_by_symbol(mint)
        symbol = symbol.get("symbol", mint[:8]) if symbol else mint[:8]
        
        # Execute buy
        success = self.trader.buy(
            mint=mint,
            symbol=symbol,
            price=price,
            amount=max_position,
            stop_loss=self.config["STOP_LOSS"],
            take_profit=self.config["TAKE_PROFIT"],
        )
        
        if success:
            print(f"✅ Opened position: {symbol} @ ${price}")
    
    def _check_exits(self, prices: dict):
        """Check if any positions should be closed."""
        to_close = self.trader.check_positions(prices)
        
        for close_info in to_close:
            self.trader.close_position(
                close_info["mint"],
                prices,
                close_info["reason"]
            )
    
    def _run_scan(self):
        """Run a full strategy scan."""
        if not self.watch_tokens:
            return
        
        print(f"\n🔍 Scan at {datetime.now().strftime('%H:%M:%S')}")
        
        # Get signals from strategy
        prices = self.price_service.get_prices(self.watch_tokens)
        
        if prices:
            signals = self.strategy.get_signal(prices)
            
            print(f"   Prices: {len(prices)} tokens")
            print(f"   Signals: {len(signals)}")
            
            for signal in signals:
                print(f"   - {signal.get('symbol', signal.get('mint', '?'))}: {signal.get('reason', '')}")


def main():
    parser = argparse.ArgumentParser(description="Solana Memecoin Bot")
    parser.add_argument("-c", "--config", help="Config file path")
    args = parser.parse_args()
    
    bot = MemecoinBot(config_path=args.config)
    bot.start()


if __name__ == "__main__":
    main()
