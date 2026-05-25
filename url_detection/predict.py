from pathlib import Path
from train import load_model
from explain import explain_url


# =========================================================
# MAIN
# =========================================================

def main():

    # Get the directory of this script
    script_dir = Path(__file__).parent
    model_path = script_dir / "url_phishing_model.pkl"

    # Load trained model
    model = load_model(str(model_path))

    test_url = (
        "http://verify-account-security-login-update.com"
    )

    explain_url(model, test_url)


if __name__ == "__main__":
    main()
