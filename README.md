# Quant Strategy Backtester

A premium web application for backtesting SMA Crossover strategies on stocks and crypto assets. Built with Python, Streamlit, and yfinance.

## 🚀 Features
- **Real-time Data**: Fetches data directly from Yahoo Finance.
- **Configurable Strategy**: Choose your ticker, period, and SMA lengths.
- **Interactive Charts**: Equity curves and price charts with entry/exit signals.
- **Performance Metrics**: Total Return, Max Drawdown, Win Rate, and CAGR.
- **Trades Table**: Detailed breakdown of every executed trade.

## 🛠️ Installation

1. Clone the repository:
   ```bash
   git clone <your-repo-url>
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Run the application:
   ```bash
   streamlit run app.py
   ```

## 🌐 Deployment

### Option 1: Streamlit Community Cloud (Recommended)
This is the easiest way to host Streamlit apps for free:
1. Push your code to GitHub.
2. Go to [share.streamlit.io](https://share.streamlit.io/).
3. Connect your GitHub repository and deploy.

### Option 2: Vercel
Hosting Streamlit on Vercel is possible but not natively supported for long-running processes. For Vercel, you would typically use a wrapper or convert the app to a static site using `stlite`. 

**Warning**: Vercel's serverless functions have size limits (50MB) and execution time limits that may interfere with heavy data processing in `pandas` and `yfinance`. 

## 📝 License
This project is licensed under the MIT License.
