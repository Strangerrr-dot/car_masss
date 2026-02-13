# Car Production Plan App

Streamlit app for managing car production plans by year, with optional Google Sheets persistence.

## Quick Deploy (Recommended)

Use Streamlit Community Cloud for the fastest public web deployment.

1. Push this project to a GitHub repository.
2. Confirm `requirements.txt` exists in the repo root.
3. Go to `https://share.streamlit.io` and connect your GitHub account.
4. Click `Create app`.
5. Select:
   - Repository: your repo
   - Branch: usually `main`
   - Entrypoint: `car_production_plan_app.py`
6. Open `Advanced settings` and paste your secrets (Google Sheets credentials).
7. Click `Deploy`.

After deployment, share the generated `*.streamlit.app` URL.

## Secrets Setup (Google Sheets)

If you want multi-user persistent data, configure Google Sheets secrets.

1. Copy `secrets.template.toml` content.
2. Replace placeholders with your real sheet URL and service account JSON fields.
3. Paste the final TOML into Streamlit Community Cloud app `Advanced settings -> Secrets`.
4. Share the target Google Sheet with your service account email as `Editor`.

Without secrets, the app falls back to local CSV mode, which is not reliable for cloud multi-user persistence.

## Local Run

1. Install dependencies:
   - `pip install -r requirements.txt`
2. Run:
   - `streamlit run car_production_plan_app.py`

## Notes

- Default start year is the current year.
- Row height in table view is fixed at `64`.
- Images are stored as Data URI strings (base64), so very large datasets can grow storage size quickly.