import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import datetime
import openai
from gtts import gTTS
import tempfile
import base64

st.set_page_config(page_title="PTJ India Market AI - Scalper", layout="wide")

st.title("PTJ India Market AI — Scalper (One-Click Scan)")
st.write("One-click intraday + pre-open + post-close scalper signals for NIFTY / BANKNIFTY / SENSEX / MIDCAP.")

with st.expander("Quick instructions (one-time)"):
    st.write("""
    1. Enter your OpenAI API key below (required for AI predictions). 
    2. Click **Run Scan**. The app will fetch market data, compute simple indicators, and generate concise PTJ-style scalper output.
    3. Optional: Click **Play Voice** to hear the prediction aloud (uses Google TTS).
    """)

openai_key = st.text_input("OpenAI API key (starts with sk-...)", type="password")
use_tts = st.checkbox("Enable voice (generate short mp3 via Google TTS)", value=True)

tickers = {
    "NIFTY": "^NSEI",
    "SENSEX": "^BSESN",
    "BANKNIFTY": "^NSEBANK",
    "MIDCAP": "^NSEMDCP"
}

st.sidebar.header("Scan Controls")
run = st.sidebar.button("RUN SCAN (One-Click)")

def sma(series, period):
    return series.rolling(period).mean()

def rsi(series, period=14):
    delta = series.diff()
    up = delta.clip(lower=0)
    down = -1 * delta.clip(upper=0)
    ma_up = up.rolling(window=period, min_periods=period).mean()
    ma_down = down.rolling(window=period, min_periods=period).mean()
    rs = ma_up / (ma_down.replace(0, np.nan))
    rsi = 100 - (100 / (1 + rs))
    return rsi.fillna(50)

def fetch_history(symbol, period='90d', interval='1d'):
    try:
        data = yf.download(symbol, period=period, interval=interval, progress=False)
        if data is None or data.empty:
            return None
        return data
    except Exception as e:
        return None

if run:
    st.info("Running scan... fetching data (this may take ~8-15 seconds)")
    data_results = {}
    for name, tk in tickers.items():
        hist = fetch_history(tk, period='90d', interval='1d')
        if hist is None or hist.empty:
            st.warning(f"Ticker {tk} for {name} returned no data.")
            data_results[name] = None
            continue
        hist['SMA20'] = sma(hist['Close'], 20)
        hist['SMA200'] = sma(hist['Close'], 200)
        hist['RSI14'] = rsi(hist['Close'], 14)
        latest = hist.iloc[-1]
        prev = hist.iloc[-2] if len(hist) > 1 else latest
        data_results[name] = {
            "symbol": tk,
            "close": float(latest['Close']),
            "pct_change": float((latest['Close'] - prev['Close'])/prev['Close']*100),
            "sma20": float(latest['SMA20']) if not np.isnan(latest['SMA20']) else None,
            "sma200": float(latest['SMA200']) if not np.isnan(latest['SMA200']) else None,
            "rsi14": float(latest['RSI14']) if not np.isnan(latest['RSI14']) else None
        }

    global_tickers = {"DOW": "^DJI", "NASDAQ": "^IXIC", "NIKKEI": "^N225", "HANGSENG":"^HSI"}
    global_results = {}
    for name, tk in global_tickers.items():
        hist = fetch_history(tk, period='60d', interval='1d')
        if hist is None or hist.empty:
            global_results[name] = None
            continue
        latest = hist.iloc[-1]
        prev = hist.iloc[-2] if len(hist) > 1 else latest
        global_results[name] = {"close": float(latest['Close']), "pct_change": float((latest['Close']-prev['Close'])/prev['Close']*100)}

    left, right = st.columns(2)
    with left:
        st.subheader("Indian Indices (latest)")
        rows = []
        for k,v in data_results.items():
            if v is None:
                rows.append([k, "N/A", "N/A", "N/A", "N/A"])
            else:
                rows.append([k, f"{v['close']:.2f}", f"{v['pct_change']:+.2f}%", f"{v['rsi14']:.1f}", f"{v['sma20']:.2f}" if v['sma20'] else "N/A"])
        df = pd.DataFrame(rows, columns=["Index","Price","Change%","RSI14","SMA20"])
        st.table(df.set_index("Index"))
    with right:
        st.subheader("Global cues")
        grows = []
        for k,v in global_results.items():
            if v is None:
                grows.append([k,"N/A","N/A"])
            else:
                grows.append([k, f"{v['close']:.2f}", f"{v['pct_change']:+.2f}%"])
        gdf = pd.DataFrame(grows, columns=["Index","Price","Change%"])
        st.table(gdf.set_index("Index"))

    prompt_lines = []
    prompt_lines.append("You are Paul Tudor Jones-style trader giving extremely concise scalper signals for Indian market. Output EXACTLY 3 short lines:")
    prompt_lines.append("1) SENTIMENT: Bullish/Bearish/Neutral")
    prompt_lines.append("2) TOP REASON: one short clause combining technical+fundamental")
    prompt_lines.append("3) ACTION: very short scalper instruction (entry, SL, target)")
    prompt_lines.append("Use the following values:")
    for k,v in data_results.items():
        if v is None:
            prompt_lines.append(f"{k}: N/A")
        else:
            prompt_lines.append(f"{k}: price {v['close']:.2f}, change% {v['pct_change']:+.2f}, RSI {v['rsi14']:.1f}")
    prompt_lines.append("Global cues:")
    for k,v in global_results.items():
        if v is None:
            prompt_lines.append(f"{k}: N/A")
        else:
            prompt_lines.append(f"{k}: change% {v['pct_change']:+.2f}%")
    prompt = "\\n".join(prompt_lines)

    st.subheader("AI prompt (for debugging)")
    with st.expander("Show/Hide prompt"):
        st.code(prompt, language='text')

    if not openai_key:
        st.error("OpenAI API key required in the top textbox to generate AI prediction. Please paste it and re-run.")
    else:
        try:
            openai.api_key = openai_key
            response = openai.ChatCompletion.create(
                model="gpt-4o-mini",
                messages=[{"role":"user","content":prompt}],
                max_tokens=200,
                temperature=0.2
            )
            text = response['choices'][0]['message']['content'].strip()
        except Exception as e:
            st.error("OpenAI request failed: " + str(e))
            text = "AI error - see logs."

        st.subheader("PTJ Scalper Output")
        st.markdown("**" + text.replace('\\n','  \\n') + "**")

        if 'history' not in st.session_state:
            st.session_state['history'] = []
        st.session_state['history'].append({"time": datetime.datetime.now().isoformat(), "output": text})

        if use_tts:
            try:
                tts = gTTS(text)
                tf_path = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3").name
                tts.save(tf_path)
                st.audio(tf_path)
            except Exception as e:
                st.warning("Voice generation failed: " + str(e))

        hist_df = pd.DataFrame(st.session_state['history'])
        csv = hist_df.to_csv(index=False).encode('utf-8')
        b64 = base64.b64encode(csv).decode()
        href = f'<a href="data:file/csv;base64,{b64}" download="ptj_history.csv">Download history CSV</a>'
        st.markdown(href, unsafe_allow_html=True)
