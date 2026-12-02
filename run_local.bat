@echo off
REM One-click local run for Windows: creates venv, installs, builds data, runs ETL + tests, charts.
if not exist .venv ( python -m venv .venv )
call .venv\Scripts\activate.bat
pip install -r requirements.txt
python -m src.generate_data --rows 20000
python -m src.etl --raw data/raw/orders.csv --out data/processed
python -m src.make_charts
pytest -q
echo.
echo Done. Start the dashboard with:  streamlit run src/app.py
pause
