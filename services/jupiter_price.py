"""
Token Price Service
==================
Fetch token prices from Dexscreener API (free, no auth needed).
"""

import os
import time
import requests
from typing import Optional, Dict, List
from functools import lru_cache


DEXSCREENER_API = "https://api.dexscreener.com/latest/dex"


class TokenPriceService:
    """Service for fetching token prices from Dexscreener."""
    
    def __init__(self, api_key: str = None):
        self.api_key = api_key
        self._price_cache = {}
        self._cache_time = {}
        self._cache_ttl = 30  # Cache prices for 30 seconds
        
    def get_price(self, mint_address: str, use_cache: bool = True) -> Optional[float]:
        """Get price for a single token."""
        if use_cache and mint_address in self._price_cache:
            if time.time() - self._cache_time.get(mint_address, 0) < self._cache_ttl:
                return self._price_cache[mint_address]
        
        try:
            url = f"{DEXSCREENER_API}/tokens/{mint_address}"
            response = requests.get(url, timeout=10)
            
            if response.status_code == 404:
                return None
            
            response.raise_for_status()
            data = response.json()
            
            # Get the first pair with price
            pairs = data.get("pairs", [])
            if pairs:
                price = pairs[0].get("priceUsd")
                if price:
                    self._price_cache[mint_address] = float(price)
                    self._cache_time[mint_address] = time.time()
                    return float(price)
                    
        except Exception as e:
            print(f"Error fetching price for {mint_address}: {e}")
        
        return None
    
    def get_prices(self, mint_addresses: List[str], use_cache: bool = True) -> Dict[str, float]:
        """Get prices for multiple tokens."""
        result = {}
        
        for mint in mint_addresses:
            price = self.get_price(mint, use_cache)
            if price:
                result[mint] = price
        
        return result
    
    def search_token(self, query: str) -> Optional[Dict]:
        """Search for a token by symbol/name."""
        try:
            url = f"{DEXSCREENER_API}/search?q={query}"
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            pairs = data.get("pairs", [])
            if pairs:
                return {
                    "symbol": pairs[0].get("baseToken", {}).get("symbol"),
                    "address": pairs[0].get("baseToken", {}).get("address"),
                    "price": pairs[0].get("priceUsd"),
                    "liquidity": pairs[0].get("liquidity", {}).get("usd"),
                }
        except Exception as e:
            print(f"Error searching for {query}: {e}")
        
        return None
    
    def get_token_by_symbol(self, symbol: str) -> Optional[str]:
        """Get token mint address by symbol."""
        result = self.search_token(symbol)
        if result:
            return result.get("address")
        return None
    
    def get_price_by_symbol(self, symbol: str) -> Optional[float]:
        """Get price by symbol."""
        result = self.search_token(symbol)
        if result:
            return result.get("price")
        return None


# Alias for backward compatibility
class JupiterPriceService(TokenPriceService):
    """Legacy alias - now uses Dexscreener."""
    pass


# Example usage
if __name__ == "__main__":
    service = TokenPriceService()
    
    # Test with popular tokens
    print("🪐 Token Price Test (Dexscreener)")
    print("="*40)
    
    # Search by symbol
    for symbol in ["WIF", "BONK", "PEPE"]:
        price = service.get_price_by_symbol(symbol)
        if price:
            print(f"{symbol}: ${price}")
        else:
            print(f"{symbol}: Not found")
