import pickle
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report

from data.training_data import get_training_data
from models.model import model


# =========================================================
# TRAIN MODEL
# =========================================================

def train_model():

    # Load training data
    df = get_training_data()

    X_train, X_test, y_train, y_test = train_test_split(

        df[["url", "tokens"]],

        df["label"],

        test_size=0.3,

        random_state=42
    )

    model.fit(X_train, y_train)

    preds = model.predict(X_test)

    print("\n================================================")
    print("CLASSIFICATION REPORT")
    print("================================================\n")

    print(
        classification_report(
            y_test,
            preds
        )
    )

    return model


# =========================================================
# SAVE MODEL
# =========================================================

def save_model(model, filepath="url_phishing_model.pkl"):
    """
    Save trained model to disk.
    """
    with open(filepath, "wb") as f:
        pickle.dump(model, f)
    print(f"\nModel saved to {filepath}")


# =========================================================
# LOAD MODEL
# =========================================================

def load_model(filepath="url_phishing_model.pkl"):
    """
    Load trained model from disk.
    """
    with open(filepath, "rb") as f:
        model = pickle.load(f)
    print(f"\nModel loaded from {filepath}")
    return model


# =========================================================
# MAIN
# =========================================================

if __name__ == "__main__":
    # Train model
    trained_model = train_model()

    # Save model to the correct location
    save_model(trained_model, filepath="url_phishing_model.pkl")
