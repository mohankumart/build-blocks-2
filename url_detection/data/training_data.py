import pandas as pd
import os
from pathlib import Path
from features import tokenize_url


# =========================================================
# DATASET CONFIGURATION
# =========================================================

# Dataset file path
DATASET_FILE = Path(__file__).parent / "dataset.csv"

# =========================================================
# TRAINING SAMPLE SIZES
# =========================================================
# Set these values to limit training data per class
# None = use all available URLs
# Integer = use only that many URLs per class

# Local configuration (edit these directly)
LOCAL_LEGITIMATE_COUNT = 5000  # Limit to 5000 for faster training
LOCAL_PHISHING_COUNT = 5000    # Limit to 5000 for faster training

# Environment variables override local config
LEGITIMATE_COUNT = int(os.getenv("TRAIN_LEGITIMATE_COUNT", "0")) or LOCAL_LEGITIMATE_COUNT
PHISHING_COUNT = int(os.getenv("TRAIN_PHISHING_COUNT", "0")) or LOCAL_PHISHING_COUNT


# =========================================================
# LOAD DATASET
# =========================================================

def load_dataset():
    """
    Load dataset from local dataset.csv file.
    """

    if not DATASET_FILE.exists():
        print(f"Error: Dataset file not found: {DATASET_FILE}")
        print("Using fallback sample dataset")
        return get_fallback_dataset()

    print(f"Loading dataset from: {DATASET_FILE}")
    df = pd.read_csv(DATASET_FILE)
    return df


def get_fallback_dataset():
    """
    Fallback sample dataset if file not found.
    """
    data = {
        "url": [
            "https://google.com",
            "https://github.com",
            "https://microsoft.com",

            "http://paypa1-login-security-alert.com",
            "http://verify-account-update-login.net",
            "http://micr0soft-secure-login.com",
            "http://secure-banking-login-alert.ru",
            "http://google.verify.account.security-update.com",

            # Dataset-style URLs without scheme
            "oxylala.gdn/chibest/panelnew/",
            "navigator-est.ru/gif/gh.php",
            "oxylala.gdn/africa/panelnew/"
        ],

        # 0 = legitimate
        # 1 = phishing
        "label": [0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1]
    }

    return pd.DataFrame(data)


# =========================================================
# PROCESS DATASET
# =========================================================

def process_dataset(df, legitimate_count=None, phishing_count=None):
    """
    Process and clean the dataset.

    Args:
        df: Input dataframe
        legitimate_count: Max number of legitimate URLs to use (None = all)
        phishing_count: Max number of phishing URLs to use (None = all)
    """

    # Ensure required columns exist
    if 'url' not in df.columns:
        # Try to find URL column with different name
        url_cols = [col for col in df.columns if 'url' in col.lower()]
        if url_cols:
            df = df.rename(columns={url_cols[0]: 'url'})
        else:
            raise ValueError("No URL column found in dataset")

    if 'label' not in df.columns:
        # Try to find label column
        label_cols = [col for col in df.columns if any(x in col.lower() for x in ['label', 'class', 'type'])]
        if label_cols:
            df = df.rename(columns={label_cols[0]: 'label'})
        else:
            raise ValueError("No label column found in dataset")

    # Keep only url and label columns
    df = df[['url', 'label']].copy()

    # Drop missing values
    df = df.dropna()

    # Convert label to 0 or 1
    # Handle various label formats: 'bad'/'good', 'phishing'/'legitimate', 1/0, etc.
    df['label'] = df['label'].astype(str).str.lower()

    # Map common label values to 0 (legitimate) or 1 (phishing)
    label_mapping = {
        'good': 0, 'legitimate': 0, 'safe': 0, 'benign': 0, '0': 0, '0.0': 0,
        'bad': 1, 'phishing': 1, 'malicious': 1, 'unsafe': 1, '1': 1, '1.0': 1
    }

    df['label'] = df['label'].map(label_mapping)

    # Drop rows with unmapped labels
    df = df.dropna(subset=['label'])

    # Ensure label is integer
    df['label'] = df['label'].astype(int)

    # Remove duplicates
    df = df.drop_duplicates(subset=['url'])

    print(f"Dataset loaded: {len(df)} URLs")
    print(f"  Legitimate: {(df['label'] == 0).sum()}")
    print(f"  Phishing: {(df['label'] == 1).sum()}")

    # Sample specified counts per class
    if legitimate_count is not None or phishing_count is not None:
        legitimate_df = df[df['label'] == 0]
        phishing_df = df[df['label'] == 1]

        # Sample legitimate URLs
        if legitimate_count is not None:
            if len(legitimate_df) > legitimate_count:
                legitimate_df = legitimate_df.sample(n=legitimate_count, random_state=42)
            print(f"Using {len(legitimate_df)} legitimate URLs")

        # Sample phishing URLs
        if phishing_count is not None:
            if len(phishing_df) > phishing_count:
                phishing_df = phishing_df.sample(n=phishing_count, random_state=42)
            print(f"Using {len(phishing_df)} phishing URLs")

        # Combine and shuffle
        df = pd.concat([legitimate_df, phishing_df], ignore_index=True)
        df = df.sample(frac=1, random_state=42).reset_index(drop=True)

        print(f"\nFinal training set: {len(df)} URLs")
        print(f"  Legitimate: {(df['label'] == 0).sum()}")
        print(f"  Phishing: {(df['label'] == 1).sum()}")

    return df


# =========================================================
# LOAD AND PREPARE DATA
# =========================================================

def get_training_data():
    """
    Load and prepare training dataset.
    Only called when training, not when loading model for prediction.
    """
    # Load dataset
    df = load_dataset()

    # Process dataset with sampling
    df = process_dataset(df, legitimate_count=LEGITIMATE_COUNT, phishing_count=PHISHING_COUNT)

    # Create tokens
    print("\nTokenizing URLs...")
    df["tokens"] = df["url"].apply(tokenize_url)

    # Remove rows with empty tokens (invalid URLs)
    df = df[df["tokens"].str.len() > 0]

    print(f"Dataset ready: {len(df)} valid URLs")

    return df


# Only load dataset if this module is run directly or imported by train.py
# This prevents loading the large dataset when just using the model for prediction
df = None
if __name__ == "__main__":
    df = get_training_data()
