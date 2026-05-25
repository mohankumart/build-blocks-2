import pandas as pd

from features import normalize_url, tokenize_url, manual_feature_names


# =========================================================
# URL EXPLANATION ENGINE
# =========================================================

def explain_url(model, url):

    # Normalize URL
    normalized_url = normalize_url(url)

    # Tokenize
    tokens = tokenize_url(normalized_url)

    input_df = pd.DataFrame({

        "url": [normalized_url],

        "tokens": [tokens]
    })

    # =====================================================
    # FEATURE VECTOR
    # =====================================================

    X = model.named_steps["features"].transform(
        input_df
    )

    # =====================================================
    # MODEL WEIGHTS
    # =====================================================

    coefficients = (
        model.named_steps["classifier"]
        .coef_[0]
    )

    # =====================================================
    # FEATURE CONTRIBUTIONS
    # =====================================================

    contributions = (
        X.toarray()[0] * coefficients
    )

    # =====================================================
    # PREDICTION
    # =====================================================

    phishing_prob = (
        model.predict_proba(input_df)[0][1]
    )

    print("\n================================================")
    print("URL ANALYSIS")
    print("================================================")

    print(f"\nOriginal URL: {url}")

    print(f"Normalized URL: {normalized_url}")

    print(f"\nPhishing Probability: {phishing_prob:.4f}")

    # =====================================================
    # FEATURE NAMES
    # =====================================================

    char_feature_names = (

        model.named_steps["features"]

        .transformer_list[0][1]

        .named_steps["tfidf"]

        .get_feature_names_out()
    )

    word_feature_names = (

        model.named_steps["features"]

        .transformer_list[1][1]

        .named_steps["tfidf"]

        .get_feature_names_out()
    )

    all_feature_names = (

        list(char_feature_names)

        + list(word_feature_names)

        + manual_feature_names
    )

    # =====================================================
    # FEATURE GROUP BOUNDARIES
    # =====================================================

    char_count = len(char_feature_names)

    word_count = len(word_feature_names)

    manual_start_idx = (
        char_count + word_count
    )

    # =====================================================
    # SORT FEATURES
    # =====================================================

    top_indices = contributions.argsort()[::-1]

    suspicious_tokens = []

    suspicious_manual = []

    print("\n================================================")
    print("TOP SUSPICIOUS FEATURES")
    print("================================================")

    for idx in top_indices[:50]:

        score = contributions[idx]

        if score <= 0:
            continue

        feature = all_feature_names[idx]

        # -------------------------------------------------
        # CHARACTER NGRAMS
        # -------------------------------------------------

        if idx < char_count:

            feature_type = "CHAR_NGRAM"

        # -------------------------------------------------
        # WORD TOKENS
        # -------------------------------------------------

        elif idx < manual_start_idx:

            feature_type = "WORD_TOKEN"

            suspicious_tokens.append(
                (feature, score)
            )

        # -------------------------------------------------
        # MANUAL FEATURES
        # -------------------------------------------------

        else:

            feature_type = "MANUAL"

            suspicious_manual.append(
                (feature, score)
            )

        print(
            f"{feature:<30}"
            f"{score:<12.4f}"
            f"{feature_type}"
        )

    # =====================================================
    # SUSPICIOUS KEYWORDS
    # =====================================================

    print("\n================================================")
    print("SUSPICIOUS KEYWORDS")
    print("================================================")

    for token, score in suspicious_tokens:

        print(
            f"{token:<30}"
            f"{score:.4f}"
        )

    # =====================================================
    # MANUAL FEATURES
    # =====================================================

    print("\n================================================")
    print("MANUAL SUSPICIOUS FEATURES")
    print("================================================")

    for feature, score in suspicious_manual:

        print(
            f"{feature:<30}"
            f"{score:.4f}"
        )
