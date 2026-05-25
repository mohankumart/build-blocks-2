# Training Data

This directory contains the dataset for training the URL phishing detection model.

## Dataset File

Place your dataset CSV file as `dataset.csv` in this directory.

### Required Columns

- `url`: The URL to classify
- `label`: The classification label

### Supported Label Formats

The dataset processor supports various label formats:

**Legitimate (0):**
- `good`, `legitimate`, `safe`, `benign`, `0`, `0.0`

**Phishing (1):**
- `bad`, `phishing`, `malicious`, `unsafe`, `1`, `1.0`

## Controlling Training Set Size

You can control how many URLs from each class are used for training via environment variables:

### Use All Data (Default)

```bash
python train.py
```

### Use Specific Counts

```bash
# Train with 10 legitimate and 10 phishing URLs
export TRAIN_LEGITIMATE_COUNT=10
export TRAIN_PHISHING_COUNT=10
python train.py
```

Or inline:

```bash
TRAIN_LEGITIMATE_COUNT=100 TRAIN_PHISHING_COUNT=100 python train.py
```

### Use All of One Class, Limit the Other

```bash
# Use all legitimate URLs but only 1000 phishing URLs
export TRAIN_PHISHING_COUNT=1000
python train.py
```

## Fallback Dataset

If `dataset.csv` is not found, the system will use a small sample dataset for demonstration purposes.

## Example Dataset Format

```csv
url,label
https://google.com,good
https://github.com,good
http://phishing-site-login.com,bad
http://fake-bank-alert.ru,bad
```
