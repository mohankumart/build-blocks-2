# URL Phishing Detection Model

## File Structure

```
url_detection/
├── features.py          # Feature extraction functions
├── data.py             # Dataset definition
├── train.py            # Training and saving/loading
├── predict.py          # Prediction with saved model
├── explain.py          # Explanation engine
└── models/
    └── model.py        # Model pipeline definition
```

## Usage

### 1. Train and Save Model

```bash
cd url_detection
python train.py
```

This will:
- Train the model on the dataset
- Display classification report
- Save the model to `url_phishing_model.pkl`

### 2. Load Model and Make Predictions

```bash
cd url_detection
python predict.py
```

This will:
- Load the saved model from disk
- Run prediction on test URL
- Display detailed explanation

### 3. Use in Your Code

```python
from train import load_model
from explain import explain_url

# Load model
model = load_model("url_phishing_model.pkl")

# Predict
test_url = "http://suspicious-site.com"
explain_url(model, test_url)
```

## Components

### features.py
- `normalize_url()` - URL normalization
- `safe_parse_url()` - Safe URL parsing
- `tokenize_url()` - URL tokenization
- `manual_features()` - Manual feature extraction

### data.py
- Sample dataset with legitimate and phishing URLs

### models/model.py
- TF-IDF vectorizers (character and word)
- Feature pipeline (char TF-IDF, word TF-IDF, manual features)
- Logistic regression classifier

### train.py
- `train_model()` - Train the model
- `save_model()` - Save model to disk
- `load_model()` - Load model from disk

### explain.py
- `explain_url()` - Detailed explanation of predictions

### predict.py
- Example script for loading and using saved model
