# Relay model card

## Purpose and intended use
Rank a batch of shipments by expected delay so a person decides which to review first. It is a prompt to check, not a delivery promise, and it does not replace carrier tracking.

Not suitable for: customer promises, penalties, or automated decisions without a person reviewing the result.

## Data
DataCo Smart Supply Chain: 180,519 order lines in 65,752 orders. The target is actual shipping days minus scheduled days, so positive means late. Rows with missing fields or negative day counts are dropped. The dataset labels Customer City as origin and Order City as destination. Check that these are physical shipment endpoints before operational use. The source file lost the accented letters in 238 city names (for example "Berlín" appears with a replacement character). `data/city_fixes.json` restores them; it was built by matching the damaged names against a public city list, with the ambiguous ones checked by hand.

## Model
Random Forest regression (50 trees, `min_samples_leaf=200`, seed 42) on three inputs: customer city, order city and shipping mode, each as an integer code. The forest is exported to JSON and scored in the browser.

## Evaluation
- **Split:** 80/20 by order id (`GroupShuffleSplit`), because lines of one order share the same route, mode and delay. Splitting by row leaks orders into the test set and reported 0.55 days of error.
- **Results on 13,151 unseen orders:** average error 1.00 days. A shipping-mode-only baseline (median delay per mode) scores 0.98 days.
- **Act now (forecast over 2 days):** precision 41%, recall 53%. The flagged group is 10.1% of shipments against a 7.8% base rate of truly late ones.
- **Likely range:** the forecast plus the 10th to 90th percentile of the model's misses for that shipping mode on unseen orders. For unseen routes it is the shipping mode's historical 10th to 90th percentile.
- **Tried and rejected:** smoothed per-city delay averages in place of city codes gave 0.99 days and no stable gain in recall or precision.
- **Extra inputs tested** (`experiments/feature_test.py`, same order-grouped holdout, Random Forest and gradient boosting): order month, weekday and day of month; market and region; customer segment and payment type; product category, department, quantity and order value. None beat the mode-only baseline on average error (best 0.988 against 0.981). A late-or-not classifier (more than 2 days late) did no better: ranking quality (AUC) was 0.937 for shipping mode alone and 0.932 to 0.938 with any of the extra inputs, and the best precision among the top 10% was 40% in every case. Scheduled days was not used as an input because it is fixed by shipping mode. In this data, delay risk is explained by shipping mode, so the model stays small.

## Limits
- Delay in this data is driven mainly by shipping mode (First Class is always exactly 1 day late). Route adds little.
- Only past data from one dataset. No time-based split, so performance on future shipments is untested.
- No weather, carrier or congestion inputs. Order-date features were tested and added nothing.
- DataCo is a public dataset, partly synthetic. Real use needs the company's own shipment and carrier history, and the numbers above would have to be measured again.
- Routes outside the training data fall back to a mode average and are marked.

## Privacy
Uploaded files are parsed and scored in the browser. Decisions are saved in the browser's local storage and can be removed with Clear saved queue.
