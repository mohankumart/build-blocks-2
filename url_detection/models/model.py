import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from sklearn.pipeline import FeatureUnion
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import FunctionTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from features import normalize_url, manual_features


# =========================================================
# EXTRACTOR FUNCTIONS (for pickling compatibility)
# =========================================================

def extract_url(x):
    """Extract URL column."""
    return x["url"]

def extract_normalized_url(x):
    """Extract and normalize URL column."""
    return x["url"].apply(normalize_url)

def extract_tokens(x):
    """Extract tokens column."""
    return x["tokens"]


# =========================================================
# CHARACTER TF-IDF
# Used for detection intelligence
# =========================================================

char_vectorizer = TfidfVectorizer(

    analyzer="char",

    ngram_range=(3, 5),

    max_features=300,

    sublinear_tf=True
)


# =========================================================
# TOKEN TF-IDF
# Used for explainability
# =========================================================

word_vectorizer = TfidfVectorizer(

    analyzer="word",

    max_features=5000,

    min_df=2,

    max_df=0.95,

    sublinear_tf=True
)


# =========================================================
# FEATURE PIPELINE
# =========================================================

features = FeatureUnion([

    # -----------------------------------------------------
    # CHARACTER TF-IDF
    # -----------------------------------------------------

    (
        "char_tfidf",

        Pipeline([

            (
                "extract_url",

                FunctionTransformer(
                    extract_normalized_url,
                    validate=False
                )
            ),

            ("tfidf", char_vectorizer)

        ])
    ),

    # -----------------------------------------------------
    # WORD TOKEN TF-IDF
    # -----------------------------------------------------

    (
        "word_tfidf",

        Pipeline([

            (
                "extract_tokens",

                FunctionTransformer(
                    extract_tokens,
                    validate=False
                )
            ),

            ("tfidf", word_vectorizer)

        ])
    ),

    # -----------------------------------------------------
    # MANUAL FEATURES
    # -----------------------------------------------------

    (
        "manual",

        Pipeline([

            (
                "extract_url",

                FunctionTransformer(
                    extract_url,
                    validate=False
                )
            ),

            (
                "manual_features",

                FunctionTransformer(
                    manual_features,
                    validate=False
                )
            )

        ])
    )
])


# =========================================================
# MODEL
# =========================================================

model = Pipeline([

    ("features", features),

    (
        "classifier",

        LogisticRegression(
            max_iter=10000,           # Increased from 5000
            solver='saga',            # Changed from 'lbfgs' (better for large sparse data)
            random_state=42,
            verbose=0                 # Reduce output
        )
    )
])
