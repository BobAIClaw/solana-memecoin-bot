"""
Paper Trader
============
Simulated trading for testing strategies without real money.
"""

import json
import os
from datetime import datetime
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict


@dataclass
class Position:
    """Open position."""
    mint: str
    symbol: str
    entry_price: float
    quantity: float
    entry_time: float
    stop_loss: float
    take_profit: float


@dataclass
class Trade:
    """Executed trade record."""
    timestamp: float
    side: str  # BUY or SELL
    mint: str
    symbol: str
    price: float
    quantity: float
    value: float
    pnl: float = 0.0
    reason: str = ""


class PaperTrader:
    """Paper trading simulator."""
    
    def __init__(
        self,
        initial_balance: float = 100.0,
        base_token: str = "SOL",
    ):
        self.balance = initial_balance
        self.base_token = base_token
        self.positions: Dict[str, Position] = {}  # mint -> Position
        self.trades: List[Trade] = []
        self.start_balance = initial_balance
        
    def can_buy(self, amount: float) -> bool:
        """Check if we can afford a trade."""
        return self.balance >= amount
    
    def buy(
        self,
        mint: str,
        symbol: str,
        price: float,
        amount: float,
        stop_loss: float = -0.10,
        take_profit: float = 0.20,
    ) -> bool:
        """
        Execute a paper BUY.
        
        Returns:
            True if successful
        """
        if not self.can_buy(amount):
            print(f"Insufficient balance: ${self.balance:.2f} < ${amount:.2f}")
            return False
        
        if mint in self.positions:
            print(f"Already have position in {symbol}")
            return False
        
        # Calculate quantity
        quantity = amount / price
        
        # Deduct from balance
        self.balance -= amount
        
        # Open position
        self.positions[mint] = Position(
            mint=mint,
            symbol=symbol,
            entry_price=price,
            quantity=quantity,
            entry_time=datetime.now().timestamp(),
            stop_loss=stop_loss,
            take_profit=take_profit,
        )
        
        # Record trade
        self.trades.append(Trade(
            timestamp=datetime.now().timestamp(),
            side="BUY",
            mint=mint,
            symbol=symbol,
            price=price,
            quantity=quantity,
            value=amount,
            reason="Momentum signal",
        ))
        
        print(f"📗 PAPER BUY: {quantity:.4f} {symbol} @ ${price} (${amount:.2f})")
        return True
    
    def sell(self, mint: str, price: float, reason: str = "Signal") -> bool:
        """
        Execute a paper SELL.
        
        Returns:
            True if successful
        """
        if mint not in self.positions:
            print(f"No position in {mint}")
            return False
        
        position = self.positions[mint]
        
        # Calculate PnL
        pnl_pct = (price - position.entry_price) / position.entry_price
        pnl_value = position.quantity * (price - position.entry_price)
        
        # Add to balance
        sale_value = position.quantity * price
        self.balance += sale_value
        
        # Record trade with PnL
        self.trades.append(Trade(
            timestamp=datetime.now().timestamp(),
            side="SELL",
            mint=mint,
            symbol=position.symbol,
            price=price,
            quantity=position.quantity,
            value=sale_value,
            pnl=pnl_value,
            reason=reason,
        ))
        
        print(f"📕 PAPER SELL: {position.quantity:.4f} {position.symbol} @ ${price}")
        print(f"   PnL: {pnl_pct*100:+.2f}% (${pnl_value:+.2f})")
        
        # Close position
        del self.positions[mint]
        return True
    
    def check_positions(self, prices: Dict[str, float]) -> List[Dict]:
        """
        Check open positions for exit signals.
        
        Returns:
            List of positions to close
        """
        to_close = []
        
        for mint, position in self.positions.items():
            if mint not in prices:
                continue
            
            current_price = prices[mint]
            price_change = (current_price - position.entry_price) / position.entry_price
            
            # Check stop loss
            if price_change <= position.stop_loss:
                to_close.append({
                    "mint": mint,
                    "reason": "Stop loss",
                    "pnl_pct": price_change,
                })
                continue
            
            # Check take profit
            if price_change >= position.take_profit:
                to_close.append({
                    "mint": mint,
                    "reason": "Take profit",
                    "pnl_pct": price_change,
                })
                continue
            
            # Check if position is too old (max hold time)
            hold_time = datetime.now().timestamp() - position.entry_time
            max_hold = 3600 * 4  # 4 hours
            
            if hold_time > max_hold:
                to_close.append({
                    "mint": mint,
                    "reason": "Max hold time",
                    "pnl_pct": price_change,
                })
        
        return to_close
    
    def close_position(self, mint: str, prices: Dict[str, float], reason: str = "Signal") -> bool:
        """Close a specific position."""
        if mint not in prices:
            return False
        return self.sell(mint, prices[mint], reason)
    
    def get_stats(self) -> Dict:
        """Get trading statistics."""
        total_pnl = self.balance - self.start_balance
        total_pnl_pct = (total_pnl / self.start_balance) * 100
        
        winning_trades = [t for t in self.trades if t.pnl > 0]
        losing_trades = [t for t in self.trades if t.pnl < 0]
        
        return {
            "balance": self.balance,
            "start_balance": self.start_balance,
            "total_pnl": total_pnl,
            "total_pnl_pct": total_pnl_pct,
            "open_positions": len(self.positions),
            "total_trades": len(self.trades),
            "winning_trades": len(winning_trades),
            "losing_trades": len(losing_trades),
            "win_rate": len(winning_trades) / len(self.trades) * 100 if self.trades else 0,
        }
    
    def print_status(self):
        """Print current status."""
        stats = self.get_stats()
        
        print("\n" + "="*40)
        print("📊 PAPER TRADING STATS")
        print("="*40)
        print(f"Balance:      ${stats['balance']:.2f}")
        print(f"Start:        ${stats['start_balance']:.2f}")
        print(f"Total PnL:    ${stats['total_pnl']:+.2f} ({stats['total_pnl_pct']:+.2f}%)")
        print(f"Open Pos:     {stats['open_positions']}")
        print(f"Total Trades: {stats['total_trades']}")
        print(f"Win Rate:     {stats['win_rate']:.1f}%")
        print("="*40)
        
        if self.positions:
            print("\nOpen Positions:")
            for mint, pos in self.positions.items():
                print(f"  {pos.symbol}: {pos.quantity:.4f} @ ${pos.entry_price}")
    
    def save_state(self, filepath: str):
        """Save trading state to file."""
        data = {
            "balance": self.balance,
            "start_balance": self.start_balance,
            "positions": {k: asdict(v) for k, v in self.positions.items()},
            "trades": [asdict(t) for t in self.trades],
        }
        with open(filepath, "w") as f:
            json.dump(data, f, indent=2)
    
    def load_state(self, filepath: str) -> bool:
        """Load trading state from file."""
        if not os.path.exists(filepath):
            return False
        
        try:
            with open(filepath, "r") as f:
                data = json.load(f)
            
            self.balance = data.get("balance", self.start_balance)
            self.start_balance = data.get("start_balance", self.start_balance)
            self.positions = {
                k: Position(**v) for k, v in data.get("positions", {}).items()
            }
            self.trades = [Trade(**t) for t in data.get("trades", [])]
            return True
        except Exception as e:
            print(f"Error loading state: {e}")
            return False


# Example usage
if __name__ == "__main__":
    trader = PaperTrader(initial_balance=100.0)
    
    # Simulate some trades
    trader.buy("TEST_MINT", "TEST", 1.0, 10.0)
    
    # Simulate price movement
    prices = {"TEST_MINT": 1.20}  # 20% up
    
    # Check for exit
    to_close = trader.check_positions(prices)
    for close in to_close:
        trader.close_position(close["mint"], prices, close["reason"])
    
    # Print stats
    trader.print_status()
