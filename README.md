<p align="center">
  <img src="docs/images/readme-hero.svg" alt="AI Exchange Rate forecasting system hero banner" width="100%" />
</p>

<h1 align="center">AI Exchange Rate forecasting system</h1>

<p align="center">
  Full-stack USD/KRW analytics, factor monitoring, and recursive forecasting in one polished research dashboard.
</p>

<p align="center">
  <code>FastAPI</code>
  <code>PyTorch GRU</code>
  <code>React</code>
  <code>Vite</code>
  <code>TypeScript</code>
  <code>Recharts</code>
</p>

<p align="center">
  <a href="#dashboard-preview">Dashboard Preview</a> •
  <a href="#quick-start">Quick Start</a> •
  <a href="#model-workflow">Model Workflow</a> •
  <a href="#api-endpoints">API Endpoints</a>
</p>

AI Exchange Rate forecasting system is a full-stack USD/KRW analytics workspace for teams that want to inspect exchange-rate history, understand factor signals, retrain a forecasting model, and generate forward-looking scenarios from a modern browser dashboard.

It combines a FastAPI backend, a PyTorch GRU forecasting pipeline, curated Excel inputs, and a React dashboard designed for analysts, researchers, and product demos.

## Dashboard Preview

![AI Exchange Rate forecasting system dashboard](docs/images/dashboard-overview.png)

The interface is organized to help new viewers understand the product quickly:

- `Top summary cards` highlight the latest USD/KRW level, current direction, forecast average, forecast range, and model quality metrics.
- `Historical movement panel` shows daily price behaviour across a selected date range, together with recent market sessions and factor tags.
- `Factor signal map` summarizes how often each signal category appears in the loaded factor and event labels.
- `Forecast panel` runs recursive multi-step forecasts for a future window and returns projected rates, daily changes, direction, and confidence bands.

## Why This Project Exists

- Give a compact, visual view of USD/KRW market behaviour.
- Connect time-series forecasting with interpretable factor labels.
- Provide a reusable demo system for analysts, internal stakeholders, or portfolio discussions.
- Offer a clean starting point for extending exchange-rate research into a productized workflow.

## Tech Stack

- `Backend`: FastAPI, pandas, scikit-learn, PyTorch, openpyxl, joblib
- `Frontend`: React, Vite, TypeScript, Tailwind CSS, Recharts
- `Model`: GRU-based next-day forecasting with recursive multi-step inference
- `Data inputs`: Excel workbooks stored in `data/`

## Repository Structure

```text
.
├── backend/
│   ├── app/
│   │   ├── data_loader.py
│   │   ├── factor_analysis.py
│   │   ├── feature_engineering.py
│   │   ├── forecast.py
│   │   ├── main.py
│   │   ├── model.py
│   │   ├── schemas.py
│   │   └── train.py
│   ├── models/
│   ├── outputs/
│   └── requirements.txt
├── data/
│   ├── USD_KRW_daily_ml_data_with_factor_explanations.xlsx
│   └── USD_KRW_Influencing_Factors.xlsx
├── docs/
│   └── images/
├── frontend/
│   ├── src/
│   ├── package.json
│   └── index.html
├── run_backend.sh
├── run_frontend.sh
└── README.md
```

## Product Walkthrough

### 1. Market Overview

The dashboard opens with a compact KPI layer showing the latest market level, recent direction, forecast summary, and model evaluation metrics. This makes it easy for reviewers to understand the current market snapshot without reading the raw tables first.

### 2. Historical Exploration

The historical section lets users filter a date range, inspect the USD/KRW time series, and review a condensed tape of recent sessions. Factor tags and short summaries stay close to the chart so that price action and explanatory context can be read together.

### 3. Factor Monitoring

The signal distribution card groups factor labels into readable buckets such as technical trend, momentum, volatility, event, and rate-direction signals. It is intentionally framed as a signal distribution view rather than a causal model.

### 4. Forward Forecasting

The forecast area allows users to select a future business-date window, run recursive forecasting, and inspect both a line chart and a row-level table of predictions. Confidence bands help present forecast uncertainty in a more responsible way.

## Data Inputs

The backend expects the following files inside `data/`:

- `USD_KRW_daily_ml_data_with_factor_explanations.xlsx`
- `USD_KRW_Influencing_Factors.xlsx`

The loader:

- reads the `Daily_ML_Template` sheet from the daily workbook
- auto-detects the date column and USD/KRW spot column
- preserves missing macro fields instead of fabricating values
- keeps factor text columns for summaries and signal distribution

## Quick Start

### 1. Start the backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Or run from the project root:

```bash
./run_backend.sh
```

Backend base URL:

- `http://127.0.0.1:8000`

### 2. Start the frontend

```bash
cd frontend
npm install
npm run dev
```

Or run from the project root:

```bash
./run_frontend.sh
```

Frontend URL:

- `http://127.0.0.1:5173`

## Model Workflow

You can train or refresh the forecasting model in two ways:

1. Open the dashboard and click `Train Model`.
2. Call the backend endpoint directly:

```bash
curl -X POST http://127.0.0.1:8000/api/train
```

Forecasting defaults:

- `Model`: PyTorch GRU
- `Window size`: 60 trading days
- `Target`: next-day USD/KRW rate
- `Split`: 70% train / 15% validation / 15% test
- `Normalization`: fit on training data only
- `Forecast mode`: recursive multi-step prediction

The forecast endpoint returns:

- predicted USD/KRW level
- predicted daily change
- predicted direction
- lower confidence band
- upper confidence band

Example request:

```bash
curl -X POST http://127.0.0.1:8000/api/forecast \
  -H "Content-Type: application/json" \
  -d '{"start_date":"2026-05-11","end_date":"2026-05-29"}'
```

## API Endpoints

- `GET /api/health`
- `GET /api/summary`
- `GET /api/history?start_date=YYYY-MM-DD&end_date=YYYY-MM-DD`
- `GET /api/factors?start_date=YYYY-MM-DD&end_date=YYYY-MM-DD`
- `POST /api/train`
- `POST /api/forecast`
- `GET /api/metrics`

## Notes For GitHub Visitors

- The repository is prepared as a source distribution and ignores local environments, caches, and build output.
- Model artifacts and outputs generated locally should stay outside version control.
- This project is intended for research, demos, and product exploration rather than trading decisions.

## Disclaimer

This repository is for research and educational use only. It does not provide financial advice, investment recommendations, or execution guidance.
