# African climate — Week 0 (dashboard bonus)

This repository includes a **Streamlit** dashboard that reads **local** climate CSVs (not committed) and visualises trends for Ethiopia, Kenya, Sudan, Tanzania, and Nigeria.

## Environment

Python 3.10+ is recommended.

```bash
cd /path/to/this/repo
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Data (local only)

- Create a `data/` folder in the project root. It is listed in `.gitignore`; **do not commit** CSVs.
- Place one file per country, e.g. Task 2 outputs: `ethiopia_clean.csv`, `kenya_clean.csv`, …
- The app also looks for `ethiopia.csv` style names if the `_clean` file is not present.
- Each file should use the challenge schema (e.g. `YEAR`, `DOY`, `T2M`, `PRECTOTCORR`, `RH2M`, …) with `-999` replaced by your cleaned pipeline, or a parseable date column.
- **Optional override:** set `CLIMATE_DATA_DIR` to a folder path if your CSVs live elsewhere.

## Run the dashboard

```bash
streamlit run app/main.py
```

Open the URL shown in the terminal (usually `http://localhost:8501`).

## Features (bonus assignment)

- **Country** multi-select to filter all charts
- **Year range** slider to focus on a period
- **Variable** dropdown (e.g. T2M, PRECTOTCORR, RH2M) for the main time series
- **Temperature (T2M) trend** line chart (monthly means)
- **PRECTOTCORR** distribution with **boxplots** by country

`app/utils.py` holds data loading, date construction from `YEAR`/`DOY` when needed, and Plotly chart helpers so processing stays out of the UI file.

## Deploying on Streamlit Community Cloud

1. Push this branch to your GitHub repository (without any data under `data/`).
2. In [Streamlit Community Cloud](https://streamlit.io/cloud), connect the repo, set the **main file** to `app/main.py` and the **Python** version to 3.10+.
3. In **Advanced settings** → **Secrets** (or **Settings**), if your app needs a remote data URL later, add a `secrets.toml` entry. For this assignment the app only reads from `data/` (or `CLIMATE_DATA_DIR`), so you may upload small test files via Cloud **Secrets** is not required for local-path-only usage. For a public demo without committing data, use a **raw GitHub** URL in code (out of scope here) or Streamlit [file_uploader] — the assignment allows **code only, no data in repo**; for Cloud you typically add **secrets** with a data URL or mount — document whatever method you use.

4. If deployment requires environment variables, set `CLIMATE_DATA_DIR` in the app settings if you mount storage.

## Development notes

- Branch used for the bonus: `dashboard-dev` (see assignment).
- Conventional Commits: e.g. `feat: basic Streamlit UI`.

## Licence

For the 10 Academy / KAIM Week 0 challenge context only, unless you add your own.
