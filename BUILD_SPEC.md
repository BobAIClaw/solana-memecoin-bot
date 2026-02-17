# Solana Memecoin Bot - Build Spec

## Goal
Build a Solana memecoin trading bot using Jupiter API that:
- Discovers tokens via Jupiter/Pump.fun
- Monitors prices in real-time
- Generates BUY/SELL signals
- Supports paper trading first
- Executes via Jupiter Swap API

## Architecture

```
solana-memecoin-bot/
├── services/
│   ├── jupiter_price.py     # Price fetching (FREE)
│   ├── signal_engine.py     # Entry/exit signals
│   ├── paper_trader.py      # Paper trading execution
│   └── notifier.py          # Telegram/discord alerts
├── strategies/
│   ├── momentum.py          # Volume + price momentum
│   ├── pump_detector.py    # Pump.fun spike detection
│   └── breakout.py         # New highs
├── config.yaml              # Configuration
└── main.py                  # Main loop
```

## Data Sources
- **Price:** Jupiter API (free, 10 RPS)
- **Token List:** Jupiter token list (cached)
- **RPC:** Helius/QuickNode (free tier)

## Execution Modes
- `paper` - Simulated trades (default)
- `live` - Real execution (requires wallet)

## Strategies

### S1 - Momentum
- Price increase > 10% in 5 min
- Volume spike > 2x
- Entry: Buy on breakout
- Exit: +20% TP, -10% SL

### S2 - Pump Detector
- Monitor Pump.fun new tokens
- Buy early, sell fast
- Max hold: 10 minutes

## Risk Rules
- Max position: 5% of portfolio
- Max 2 open positions
- Stop loss: -10%
- Take profit: +20%

## Requirements
- Python 3.10+
- requests library
- Solana keypair (for live trading)
- Jupiter API key (optional, reduces fees)
