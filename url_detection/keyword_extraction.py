"""
Suspicious keyword extraction from ML model predictions.
"""


def extract_suspicious_keywords(model, input_df):
    """
    Extract important suspicious keywords
    contributing positively toward phishing.

    Args:
        model: Trained phishing detection model
        input_df: DataFrame with URL features

    Returns:
        List of top 10 suspicious keywords
    """

    try:

        # =================================================
        # TRANSFORM FEATURES
        # =================================================

        X = model.named_steps["features"].transform(input_df)

        # =================================================
        # MODEL COEFFICIENTS
        # =================================================

        coefficients = (
            model.named_steps["classifier"]
            .coef_[0]
        )

        # =================================================
        # FEATURE CONTRIBUTIONS
        # =================================================

        contributions = (
            X.toarray()[0] * coefficients
        )

        # =================================================
        # WORD FEATURE NAMES
        # =================================================

        word_feature_names = (
            model.named_steps["features"]
            .transformer_list[1][1]
            .named_steps["tfidf"]
            .get_feature_names_out()
        )

        # =================================================
        # CHAR FEATURE COUNT
        # =================================================

        char_count = len(
            model.named_steps["features"]
            .transformer_list[0][1]
            .named_steps["tfidf"]
            .get_feature_names_out()
        )

        word_count = len(word_feature_names)

        manual_start_idx = char_count + word_count

        # =================================================
        # EXTRACT POSITIVE WORD CONTRIBUTIONS
        # =================================================

        suspicious_keywords_with_scores = []

        for idx in range(char_count, manual_start_idx):

            contribution = contributions[idx]

            # Ignore weak noise
            if contribution <= 0.05:
                continue

            keyword = word_feature_names[
                idx - char_count
            ]

            suspicious_keywords_with_scores.append(
                (keyword, contribution)
            )

        # =================================================
        # SORT BY IMPORTANCE
        # =================================================

        suspicious_keywords_with_scores.sort(
            key=lambda x: x[1],
            reverse=True
        )

        # =================================================
        # RETURN TOP KEYWORDS
        # =================================================

        return [
            keyword
            for keyword, _ in suspicious_keywords_with_scores[:10]
        ]

    except Exception as e:

        print(f"Keyword extraction error: {e}")

        return []
