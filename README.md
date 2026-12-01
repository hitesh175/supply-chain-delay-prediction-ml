# Relay | Shipment triage

[![CI](https://github.com/hitesh175/supply-chain-delay-prediction-ml/actions/workflows/ci.yml/badge.svg)](https://github.com/hitesh175/supply-chain-delay-prediction-ml/actions/workflows/ci.yml)

Relay ranks a batch of shipments by expected delay so a logistics team knows which ones to check first. It runs entirely in the browser: the trained model is a 0.4 MB file scored client-side, so shipment data never leaves the user's machine and the app deploys as static files.

![Relay shipment triage](docs/triage.png)

## What it does

- **Shipment triage:** upload or drop a CSV (`shipment_id, origin, destination, shipping_mode`) or try the sample. Each row shows the forecast as a dot on a number line with its likely range, so you can see how sure the model is. Shipments are ranked and labelled **Act now** (forecast over 2 days late), **Watch** (late by up to 2 days) or **Monitor**.
- **Decisions:** record a status and note per shipment. The queue and decisions are saved in the browser and can be exported to CSV with the forecast, a likely range and whether the route was in the training data.
- **Upload checks:** every bad row is reported with its spreadsheet row number before anything is scored.
- **Unseen routes:** a route missing from the training data gets its shipping mode's historical average and is marked as such.
- **Historical analytics** and **Check one shipment** use the same model.

## How well it works

The data has one row per order line, and lines of one order share route, mode and delay. The holdout is therefore split by **order**, so every test order is unseen. A random row split reported 0.55 days of error, which turned out to be leakage.

| Measure (13,151 held-out orders) | Value |
| --- | --- |
| Average error of the forest | 1.00 days |
| Average error of guessing each shipping mode's typical delay | 0.98 days |
| Shipments flagged Act now | 10.1% |
| Shipments truly over 2 days late | 7.8% |
| Act now precision (flagged that were truly late) | 41% |
| Act now recall (truly late that were flagged) | 53% |

Reviewing the flagged 10% finds about half of the badly late shipments, and flagged shipments are about five times more likely to be late than a typical one. Average error is no better than the mode-only baseline, so use the ranking to decide what to check first, not as a delivery promise. Route features (raw city codes and smoothed per-city averages) added almost nothing, and so did order dates, market, customer segment and product inputs, for both the delay forecast and a late-or-not classifier ([experiments/feature_test.py](experiments/feature_test.py)). Delay in this data is set mostly by shipping mode. See the [model card](docs/MODEL_CARD.md) for method, limits and intended use.

![Historical analytics](docs/history.png)

## Limits

- The forest barely beats a shipping-mode guess on average error. Its value is the ranking and the likely range, not a delivery promise.
- Act now is right 41% of the time. Treat it as a list of what to check first.
- DataCo is a public, partly synthetic dataset from one source. Real use needs your own shipment and carrier data and a fresh evaluation.
- Only origin, destination and shipping mode are used. Other inputs I tested added nothing here; see the model card.

## Run locally

Serve the browser files and open http://localhost:8000.

    python -m http.server 8000 --directory web/dist

## Refresh the model and run the tests

    python -m pip install -r requirements.txt
    python web/export_model.py . web/dist
    python -m unittest discover -s tests -v
    node --test tests/model.test.mjs

The exporter trains the forest, writes `web/dist/forest.json.gz` and `model-info.json`, and creates `web/parity.json`. A Node test checks that the browser predictor matches scikit-learn on 1,000 rows. GitHub Actions runs everything on each push.

## Deploy

Import the repository in Vercel and leave the root directory at the repository root. `vercel.json` serves `web/dist` with no build step.

## Data

[DataCo Smart Supply Chain](https://www.kaggle.com/datasets/shashwatwork/dataco-smart-supply-chain-for-big-data-analysis) (180,519 order lines, 65,752 orders), supplied as `compressed_data.csv.gz`. See the dataset listing for usage terms. The interface font is Archivo (SIL Open Font License, `web/dist/fonts/OFL.txt`), served from the app itself so no request leaves the browser. Historical reports from the first version of the project are in [output.pdf](legacy/streamlit/output.pdf) and [Output2.pdf](legacy/streamlit/Output2.pdf).
