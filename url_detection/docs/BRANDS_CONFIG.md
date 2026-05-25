# Brand Configuration Guide

## Overview

The typosquatting detection feature uses a list of popular brands. You can switch between two modes:

## Modes

### 🔧 Development Mode (Current: `USE_BRANDS_FILE = False`)

**Benefits:**
- ✅ **Fast training** - Only 64 brands
- ✅ **No dependencies** - Hardcoded in features.py
- ✅ **All critical targets** - Google, PayPal, Chase, HDFC, etc.
- ✅ **Quick iterations** - Model trains in minutes

**Brand count:** 64 curated brands

**Use for:**
- Training the model
- Development
- Testing
- Local work

---

### 🚀 Production Mode (`USE_BRANDS_FILE = True`)

**Benefits:**
- ✅ **Better coverage** - 200 brands from Tranco
- ✅ **Data-driven** - Top 10k real-world domains
- ✅ **Easy updates** - Re-run extraction script
- ✅ **Catches more typos** - More comprehensive

**Brand count:** 200 brands (64 priority + 136 from Tranco)

**Use for:**
- Production deployment
- API server
- Better phishing detection

---

## How to Switch

### Option 1: Edit features.py

Open [features.py](features.py) and change line 13:

```python
# Development (current)
USE_BRANDS_FILE = False

# Production (for deployment)
USE_BRANDS_FILE = True
```

### Option 2: Environment Variable (Future)

You could add:
```python
USE_BRANDS_FILE = os.getenv('USE_BRANDS_FILE', 'False').lower() == 'true'
```

---

## Workflow

### 1️⃣ **Training Phase** (Current)

```bash
# features.py: USE_BRANDS_FILE = False
python3 train.py

# Fast training with 64 brands
# Model saved to url_phishing_model.pkl
```

### 2️⃣ **Before Production Deployment**

```bash
# Step 1: Generate production brand list
python3 extract_from_tranco.py
# Creates: popular_brands.txt (200 brands)

# Step 2: Enable file loading in features.py
# Edit: USE_BRANDS_FILE = True

# Step 3: Retrain model with 200 brands
python3 train.py

# Step 4: Deploy model + popular_brands.txt together
```

### 3️⃣ **Deployment Files**

Make sure to deploy both:
- ✅ `url_phishing_model.pkl` (trained model)
- ✅ `popular_brands.txt` (200 brands)
- ✅ `features.py` (with USE_BRANDS_FILE=True)

---

## Brand Lists

### Development (64 brands)

**Categories:**
- Tech: google, microsoft, amazon, facebook, apple, meta, yahoo
- Social: instagram, linkedin, twitter, whatsapp, telegram, tiktok
- Finance: paypal, stripe, coinbase, binance, chase, wellsfargo
- Indian Banks: hdfc, icici, sbi, axis, kotak
- E-commerce: ebay, walmart, shopify, alibaba
- Streaming: netflix, spotify, youtube, hulu, disney
- Business: github, slack, zoom, dropbox, salesforce
- Government: irs, usps, fedex, ups, dhl

### Production (200 brands)

Same 64 priority brands PLUS:
- 136 additional brands from Tranco top 10k
- Examples: adobe, oracle, cisco, samsung, sony, visa, mastercard, etc.

---

## Performance

### Training Speed

| Mode | Brands | Time per URL | Total Training Time* |
|------|--------|--------------|---------------------|
| Development | 64 | ~0.3ms | ~3-5 minutes |
| Production | 200 | ~0.5ms | ~5-8 minutes |

*Estimated for 100k training URLs

### Prediction Speed (API)

| Mode | Brands | Time per URL |
|------|--------|--------------|
| Development | 64 | ~0.3ms |
| Production | 200 | ~0.5ms |

Both are fast enough for real-time API responses.

---

## Updating Brands

### Re-generate from latest Tranco data

```bash
# Downloads latest Tranco top 10k
# Extracts 200 brands
# Writes to popular_brands.txt
python3 extract_from_tranco.py
```

**When to update:**
- Monthly (Tranco updates regularly)
- When new popular sites emerge
- After major brand changes

---

## Files

| File | Purpose |
|------|---------|
| `features.py` | Main code with `USE_BRANDS_FILE` flag |
| `popular_brands.txt` | 200 brands for production (if USE_BRANDS_FILE=True) |
| `extract_from_tranco.py` | Script to generate popular_brands.txt |
| `data/tranco_3Q25L-1m.csv.zip` | Tranco top 1M domains (source data) |

---

## Troubleshooting

### Training is slow

**Solution:** Make sure `USE_BRANDS_FILE = False` in features.py

### "popular_brands.txt not found" error

**Solution:** Either:
1. Set `USE_BRANDS_FILE = False`, OR
2. Run `python3 extract_from_tranco.py` to generate the file

### Model not detecting typos in production

**Check:**
1. ✅ `USE_BRANDS_FILE = True` in features.py?
2. ✅ `popular_brands.txt` deployed with model?
3. ✅ Model retrained with production brands?

---

## Summary

✅ **Current Setup:**
- Development mode (USE_BRANDS_FILE=False)
- 64 hardcoded brands
- Fast training
- Ready to train model

✅ **For Production:**
- Switch to USE_BRANDS_FILE=True
- Deploy popular_brands.txt (200 brands)
- Retrain model once with production brands

✅ **Performance:**
- Development: ~0.3ms per URL
- Production: ~0.5ms per URL
- Both fast enough for real-time detection
