PTJ India Market AI - Scalper (Streamlit app)

How to run (simple, 5-10 minutes):
1. Install Python 3.10+
2. Extract files from the ZIP.
3. Open a terminal in the folder.
4. (Optional) Create a virtual environment:
   python -m venv venv
   source venv/bin/activate   (on Windows: venv\Scripts\activate)
5. Install requirements:
   pip install -r requirements.txt
6. Run the app:
   streamlit run app.py
7. In the app UI, paste your OpenAI API key (required for AI). Click RUN SCAN.

Notes:
- The app uses Yahoo Finance via yfinance for data. Some Indian tickers may not be available via Yahoo; the app will show warnings in that case.
- Voice option uses Google TTS (gTTS). It requires internet.
- If you want me to host this app or convert it to a packaged Windows EXE, tell me and I will provide next steps.