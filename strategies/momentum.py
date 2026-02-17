"""
Momentum Strategy
================
Trade based on price momentum and volume spikes.
"""

import time
from typing import List, Dict, Optional
from dataclasses import dataclass, field


@dataclass
class PricePoint:
    """Single price observation."""
    price: float
    timestamp: float
    volume: Optional[float] = None


class MomentumStrategy:
    """Momentum-based trading strategy."""
    
    def __init__(
        self,
        min_price_change: float = 0.10,  # 10% minimum
        min_volume_ratio: float = 2.0,    # 2x volume spike
        lookback_period: int = 5,          # Check last 5 points
    ):
        self.min_price_change = min_price_change
        self.min_volume_ratio = min_volume_ratio
        self.lookback_period = lookback_period
        
        # Track price history per token
        self._price_history: Dict[str, List[PricePoint]] = {}
        
    def add_price(self, mint: str, price: float, volume: float = None):
        """Add a price observation."""
        if mint not in self._price_history:
            self._price_history[mint] = []
        
        self._price_history[mint].append(PricePoint(
            price=price,
            timestamp=time.time(),
            volume=volume
        ))
        
        # Keep only last N points
        if len(self._price_history[mint]) > self.lookback_period * 2:
            self._price_history[mint] = self._price_history[mint][-self.lookback_period * 2:]
    
    def analyze(self, mint: str, current_price: float, volume: float = None) -> Optional[Dict]:
        """
        Analyze if there's a momentum signal.
        
        Returns:
            Dict with signal info or None
        """
        self.add_price(mint, current_price, volume)
        
        history = self._price_history.get(mint, [])
        if len(history) < 2:
            return None
        
        # Calculate price change
        old_price = history[0].price
        price_change = (current_price - old_price) / old_price
        
        # Calculate volume ratio (if we have volume data)
        volume_ratio = 1.0
        if volume and history[0].volume:
            volume_ratio = volume / history[0].volume
        
        # Check for momentum signal
        if price_change >= self.min_price_change and volume_ratio >= self.min_volume_ratio:
            return {
                "signal": "BUY",
                "reason": f"Momentum: +{price_change*100:.1f}% price, {volume_ratio:.1f}x volume",
                "confidence": min(1.0, price_change * 2),
                "price_change": price_change,
                "volume_ratio": volume_ratio,
            }
        
        # Check for exit signal (price reversed)
        if len(history) >= 3:
            recent_change = (history[-1].price - history[-3].price) / history[-3].price
            if recent_change < -0.05:  # 5% drop
                return {
                    "signal": "SELL",
                    "reason": f"Momentum failed: {recent_change*100:.1f}% drop",
                    "confidence": 0.7,
                }
        
        return None
    
    def get_signal(self, prices: Dict[str, float]) -> List[Dict]:
        """Analyze multiple tokens and return signals."""
        signals = []
        
        for mint, price in prices.items():
            signal = self.analyze(mint, price)
            if signal:
                signal["mint"] = mint
                signal["price"] = price
                signals.append(signal)
        
        return signals
    
    def reset(self, mint: str = None):
        """Reset price history."""
        if mint:
            self._price_history.pop(mint, None)
        else:
            self._price_history.clear()


# Example usage
if __name__ == "__main__":
    strategy = MomentumStrategy()
    
    # Simulate price movements
    test_prices = [0.50, 0.52, 0.55, 0.58, 0.62]  # 24% increase
    
    for price in test_prices:
        signal = strategy.analyze("TEST_MINT", price, volume=100000)
        if signal:
            print(f"Signal: {signal}")
        else:
            print(f"No signal at ${price}")
