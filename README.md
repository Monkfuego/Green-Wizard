# 1. Install
cd quantforge
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt

# 2. Set env vars (NEVER put secrets in config.yaml)
export EXCHANGE_API_KEY="your_key"
export EXCHANGE_API_SECRET="your_secret"

# 3. Run modes
python main.py --mode backtest          # Backtest all strategies
python main.py --mode compare           # Compare + radar chart
python main.py --mode paper             # Paper trade live
python main.py --mode paper --symbol BTC/USDT
python main.py --mode live              # ⚠️ REAL MONEY — requires "YES" confirmation