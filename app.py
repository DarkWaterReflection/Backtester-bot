import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime, timedelta

# Page config
st.set_page_config(page_title="Quant Strategy Backtester", layout="wide")

# Custom CSS for premium look
st.markdown("""
<style>
    .metric-card {
        background-color: #1e2130;
        padding: 20px;
        border-radius: 10px;
        border-left: 5px solid #4e73df;
        box-shadow: 2px 2px 10px rgba(0,0,0,0.1);
    }
    .metric-label {
        color: #858796;
        font-size: 0.8rem;
        font-weight: bold;
        text-transform: uppercase;
    }
    .metric-value {
        color: #f8f9fc;
        font-size: 1.5rem;
        font-weight: bold;
    }
</style>
""", unsafe_allow_html=True)

def get_data(ticker, period):
    try:
        data = yf.download(ticker, period=period)
        if data.empty:
            return None
            
        # Handle recent yfinance multi-index columns for single ticker
        if isinstance(data.columns, pd.MultiIndex):
            data.columns = data.columns.get_level_values(0)
            
        # Use Adj Close if available, otherwise Close
        if 'Adj Close' in data.columns:
            data['Price'] = data['Adj Close']
        else:
            data['Price'] = data['Close']
            
        # Drop any remaining multi-index complexity if it's still a DataFrame
        if isinstance(data['Price'], pd.DataFrame):
            data['Price'] = data['Price'].iloc[:, 0]
            
        return data
    except Exception as e:
        st.error(f"Error fetching data: {e}")
        return None

def backtest_strategy(data, fast_sma_len, slow_sma_len):
    df = data.copy()
    
    # Indicators
    df['FastSMA'] = df['Price'].rolling(window=fast_sma_len).mean()
    df['SlowSMA'] = df['Price'].rolling(window=slow_sma_len).mean()
    
    # Drop rows with NaN indicators
    df.dropna(subset=['FastSMA', 'SlowSMA'], inplace=True)
    
    if len(df) < 2:
        return None, None, None
        
    # Signal: 1 if FastSMA > SlowSMA, else 0
    df['Signal'] = np.where(df['FastSMA'] > df['SlowSMA'], 1, 0)
    
    # Returns
    df['Daily_Return'] = df['Price'].pct_change()
    # Strategy Return: Shift signal by 1 day to avoid look-ahead bias
    df['Strategy_Return'] = df['Signal'].shift(1) * df['Daily_Return']
    df['Strategy_Return'].fillna(0, inplace=True)
    
    # Equity Curve
    df['Equity_Curve'] = (1 + df['Strategy_Return']).cumprod()
    
    # Drawdown
    df['Peak'] = df['Equity_Curve'].cummax()
    df['Drawdown'] = (df['Equity_Curve'] / df['Peak']) - 1
    
    # Extract Trades
    trades = []
    in_position = False
    entry_date = None
    entry_price = 0
    
    for i in range(len(df)):
        current_signal = df['Signal'].iloc[i]
        
        # 0 -> 1 : Entry
        if not in_position and current_signal == 1:
            in_position = True
            entry_date = df.index[i]
            entry_price = df['Price'].iloc[i]
            
        # 1 -> 0 : Exit
        elif in_position and current_signal == 0:
            in_position = False
            exit_date = df.index[i]
            exit_price = df['Price'].iloc[i]
            ret = (exit_price / entry_price - 1) * 100
            trades.append({
                'Entry Date': entry_date,
                'Exit Date': exit_date,
                'Entry Price': entry_price,
                'Exit Price': exit_price,
                'Return %': ret
            })
            
    # Handle open trade at the end
    if in_position:
        exit_date = df.index[-1]
        exit_price = df['Price'].iloc[-1]
        ret = (exit_price / entry_price - 1) * 100
        trades.append({
            'Entry Date': entry_date,
            'Exit Date': exit_date,
            'Entry Price': entry_price,
            'Exit Price': exit_price,
            'Return %': ret,
            'Status': 'Open'
        })
        
    return df, pd.DataFrame(trades), df['Equity_Curve'].iloc[-1] - 1

def main():
    st.title("🚀 Quant Strategy Backtester")
    st.markdown("SMA Crossover Strategy (Long-Only)")

    # Sidebar Inputs
    st.sidebar.header("Strategy Settings")
    ticker = st.sidebar.text_input("Ticker", value="BTC-USD").upper()
    period_options = ["6mo", "1y", "2y", "5y"]
    period = st.sidebar.selectbox("Period", period_options, index=2)
    
    fast_sma = st.sidebar.number_input("Fast SMA Length", value=20, min_value=1)
    slow_sma = st.sidebar.number_input("Slow SMA Length", value=50, min_value=2)
    
    run_button = st.sidebar.button("Run Backtest")
    
    if st.sidebar.button("Reset to Defaults"):
        st.rerun()

    # Validation
    if fast_sma >= slow_sma:
        st.sidebar.error("Error: Fast SMA must be less than Slow SMA.")
        run_button = False

    if run_button:
        with st.spinner(f"Fetching data for {ticker}..."):
            data = get_data(ticker, period)
            
        if data is None or data.empty:
            st.error(f"Failed to fetch data for ticker: {ticker}. Please check the symbol and try again.")
            return

        df, trades_df, total_ret = backtest_strategy(data, fast_sma, slow_sma)
        
        if df is None:
            st.warning("Not enough data to calculate SMAs. Try a longer period or smaller SMA lengths.")
            return

        # Metrics
        max_dd = df['Drawdown'].min() * 100
        total_ret_pct = total_ret * 100
        num_trades = len(trades_df)
        
        if num_trades > 0:
            win_rate = (trades_df['Return %'] > 0).sum() / num_trades * 100
        else:
            win_rate = 0
            
        # CAGR calculation
        years = (df.index[-1] - df.index[0]).days / 365.25
        if years >= 0.5:
            cagr = ((1 + total_ret)**(1/years) - 1) * 100
        else:
            cagr = None

        # Display Metrics
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Total Return", f"{total_ret_pct:.2f}%")
        m2.metric("Max Drawdown", f"{max_dd:.2f}%")
        m3.metric("Win Rate", f"{win_rate:.2f}%")
        m4.metric("Trades", num_trades)
        
        if cagr is not None:
            st.info(f"Annualized Return (CAGR): {cagr:.2f}%")

        # Charts
        # 1. Equity Curve
        fig_equity = go.Figure()
        fig_equity.add_trace(go.Scatter(x=df.index, y=df['Equity_Curve'], mode='lines', name='Equity Curve', line=dict(color='#00ff00')))
        fig_equity.update_layout(title="Equity Curve", xaxis_title="Date", yaxis_title="Equity (Base 1.0)", template="plotly_dark")
        st.plotly_chart(fig_equity, use_container_width=True)

        # 2. Price Chart with SMAs and Markers
        fig_price = go.Figure()
        fig_price.add_trace(go.Scatter(x=df.index, y=df['Price'], mode='lines', name='Price', line=dict(color='white', width=1)))
        fig_price.add_trace(go.Scatter(x=df.index, y=df['FastSMA'], mode='lines', name=f'Fast SMA ({fast_sma})', line=dict(color='#00d1ff', width=1.5)))
        fig_price.add_trace(go.Scatter(x=df.index, y=df['SlowSMA'], mode='lines', name=f'Slow SMA ({slow_sma})', line=dict(color='#ff9e00', width=1.5)))
        
        # Add Entry/Exit Markers
        if not trades_df.empty:
            entries = trades_df['Entry Date']
            entry_prices = trades_df['Entry Price']
            exits = trades_df['Exit Date']
            exit_prices = trades_df['Exit Price']
            
            fig_price.add_trace(go.Scatter(
                x=entries, y=entry_prices, mode='markers', name='Entry', 
                marker=dict(symbol='triangle-up', size=12, color='#00ff00')
            ))
            fig_price.add_trace(go.Scatter(
                x=exits, y=exit_prices, mode='markers', name='Exit', 
                marker=dict(symbol='triangle-down', size=12, color='#ff0000')
            ))

        fig_price.update_layout(title=f"{ticker} Price & SMA Crossover", xaxis_title="Date", yaxis_title="Price", template="plotly_dark")
        st.plotly_chart(fig_price, use_container_width=True)

        # Trades Table
        st.subheader("Trades Table")
        if not trades_df.empty:
            st.dataframe(trades_df.style.format({
                'Entry Price': '{:.2f}',
                'Exit Price': '{:.2f}',
                'Return %': '{:.2f}%'
            }), use_container_width=True)
        else:
            st.write("No trades executed within the period.")

if __name__ == "__main__":
    main()
