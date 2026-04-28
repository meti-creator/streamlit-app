"""
Streamlit — EthioClimate / Week 0 bonus: interactive climate dashboard.
Run from repo root:  streamlit run app/main.py
Place CSVs under `data/` (not committed). See README.md.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import streamlit as st

project_root_candidate = Path(__file__).resolve().parent.parent
if str(project_root_candidate) not in sys.path:
    sys.path.insert(0, str(project_root_candidate))

from app import utils


@st.cache_data(show_spinner=False)
def load_data(data_dir: str) -> "object":
    p = Path(data_dir)
    return utils.load_all_available(p)


def main() -> None:
    st.set_page_config(
        page_title="African Climate Dashboard",
        page_icon="🌍",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    data_path = (
        Path(os.environ["CLIMATE_DATA_DIR"])
        if os.environ.get("CLIMATE_DATA_DIR")
        else utils.resolve_data_dir()
    )
    st.title("African climate explorer")
    st.caption("NASA POWER–style daily data (Ethiopia, Kenya, Sudan, Tanzania, Nigeria)")

    df = load_data(str(data_path))

    if df.empty:
        st.error(
            f"No CSVs found in `{data_path}`. Add cleaned files, e.g. `ethiopia_clean.csv`, "
            "or set `CLIMATE_DATA_DIR` to a folder with those files. See **README**."
        )
        st.stop()

    y_min, y_max = utils.year_bounds(df)
    countries = sorted(df["Country"].dropna().unique().tolist()) or list(utils.DEFAULT_COUNTRIES)
    ts_cols = utils.available_ts_columns(df)

    with st.sidebar:
        st.header("Filters")
        selected_countries = st.multiselect(
            "Countries",
            options=countries,
            default=countries,
        )
        if not selected_countries and countries:
            selected_countries = countries
        if int(y_min) >= int(y_max):
            year_start = int(y_min)
            year_end = int(y_max)
            st.caption(f"Year range fixed to {year_start} (single-year dataset).")
        else:
            year_start, year_end = st.slider(
                "Year range",
                min_value=int(y_min),
                max_value=int(y_max),
                value=(int(y_min), int(y_max)),
            )
        st.divider()
        variable = st.selectbox(
            "Time-series variable",
            options=ts_cols,
            index=ts_cols.index("T2M") if "T2M" in ts_cols else 0,
            help="E.g. T2M, PRECTOTCORR, RH2M (main line chart, monthly means).",
        )

    filtered = utils.filter_data(
        df,
        selected_countries if selected_countries else None,
        int(year_start),
        int(year_end),
    )

    st.subheader("Overview")
    c1, c2, c3 = st.columns(3)
    if not filtered.empty:
        c1.metric("Rows (filtered)", f"{len(filtered):,}")
        if "T2M" in filtered.columns:
            c2.metric("Mean T2M (°C) — selection", f"{filtered['T2M'].mean():.2f}")
        if "PRECTOTCORR" in filtered.columns:
            c3.metric("Mean PRECTOTCORR (mm/d)", f"{filtered['PRECTOTCORR'].mean():.2f}")
    else:
        c1.info("No rows for current filters.")

    st.divider()
    left, right = st.columns(2)

    with left:
        st.plotly_chart(
            utils.figure_variable_time_series(filtered, variable, prefer_monthly=True),
            use_container_width=True,
        )

    with right:
        st.plotly_chart(
            utils.figure_temperature_trend(filtered, prefer_monthly=True),
            use_container_width=True,
        )
        st.caption("Temperature trend: monthly mean T2M (assignment minimum).")

    st.subheader("Precipitation")
    st.plotly_chart(
        utils.figure_precipitation_boxplot(filtered),
        use_container_width=True,
    )
    st.caption("Precipitation distribution: boxplot by country (assignment minimum).")

    st.divider()
    with st.expander("Data & reproducibility"):
        st.markdown(
            f"- **Data directory:** `{data_path.resolve()}`\n"
            "- Files are read locally; `data/` is git-ignored per assignment.\n"
            "- Columns: YEAR, DOY, T2M, PRECTOTCORR, … or a proper date column after cleaning."
        )


# Streamlit executes the full file on every interaction; do not wrap in a guard.
main()
