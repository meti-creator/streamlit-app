"""
Load NASA POWER–style country CSVs from a local `data/` folder and build Plotly figures.

Expected files (per assignment): `data/{country}_clean.csv` (Task 2 export), or
`{country}.csv` with the same column schema. Data must stay out of version control.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# Countries aligned with the Week 0 challenge
DEFAULT_COUNTRIES: tuple[str, ...] = (
    "Ethiopia",
    "Kenya",
    "Sudan",
    "Tanzania",
    "Nigeria",
)

# User-selectable continuous variables for time-series (from dataset overview)
TS_VARIABLES: tuple[str, ...] = (
    "T2M",
    "T2M_MAX",
    "T2M_MIN",
    "T2M_RANGE",
    "PRECTOTCORR",
    "RH2M",
    "WS2M",
    "WS2M_MAX",
    "PS",
    "QV2M",
)


def project_root() -> Path:
    return Path(__file__).resolve().parent.parent


def resolve_data_dir(explicit: str | None = None) -> Path:
    if explicit:
        return Path(explicit).expanduser().resolve()
    return project_root() / "data"


def _slug_to_country_name(filename: str) -> str:
    base = re.sub(r"_clean$", "", Path(filename).stem.lower(), flags=re.I)
    for c in DEFAULT_COUNTRIES:
        if c.lower().replace(" ", "_") == base or c.lower() == base:
            return c
    return Path(filename).stem.replace("_", " ").title()


def _candidate_paths(data_dir: Path, country: str) -> list[Path]:
    slug = country.lower().replace(" ", "_")
    return [
        data_dir / f"{slug}_clean.csv",
        data_dir / f"{country}_clean.csv",
        data_dir / f"{slug}.csv",
        data_dir / f"{country}.csv",
    ]


def _ensure_date_column(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    for col in ("date", "Date", "DATE", "datetime", "Time"):
        if col in out.columns:
            out["_dt"] = pd.to_datetime(out[col], errors="coerce")
            return out

    if "YEAR" in out.columns and "DOY" in out.columns:
        y = pd.to_numeric(out["YEAR"], errors="coerce")
        d = pd.to_numeric(out["DOY"], errors="coerce")
        out["_dt"] = pd.to_datetime(y * 1000 + d, format="%Y%j", errors="coerce")
        return out
    raise ValueError("CSV must include YEAR+DOY, or a parseable date column.")


def clean_sentinels(df: pd.DataFrame) -> pd.DataFrame:
    out = df.replace(-999, np.nan)
    return out


def load_country_dataframe(path: Path, country: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    df = clean_sentinels(df)
    if "Country" not in df.columns:
        df["Country"] = country
    df = _ensure_date_column(df)
    df = df.sort_values("_dt")
    return df


def load_all_available(data_dir: Path) -> pd.DataFrame:
    data_dir = Path(data_dir)
    if not data_dir.is_dir():
        return pd.DataFrame()

    seen: set[Path] = set()
    frames: list[pd.DataFrame] = []
    for country in DEFAULT_COUNTRIES:
        for p in _candidate_paths(data_dir, country):
            if p in seen:
                continue
            if p.is_file():
                seen.add(p)
                try:
                    frames.append(load_country_dataframe(p, country))
                except (OSError, ValueError, pd.errors.EmptyDataError):
                    continue
                break

    if not frames:
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True)


def available_ts_columns(df: pd.DataFrame) -> list[str]:
    if df.empty:
        return list(TS_VARIABLES)
    present = [c for c in TS_VARIABLES if c in df.columns]
    return present or [c for c in df.select_dtypes(include=[np.number]).columns if c not in ("YEAR", "DOY")]


def filter_data(
    df: pd.DataFrame,
    countries: Iterable[str] | None,
    year_min: int,
    year_max: int,
) -> pd.DataFrame:
    if df.empty or "_dt" not in df.columns:
        return df.iloc[0:0].copy()
    out = df.copy()
    m = (out["_dt"].dt.year >= year_min) & (out["_dt"].dt.year <= year_max)
    out = out.loc[m]
    if countries:
        out = out[out["Country"].isin(list(countries))]
    return out


def monthly_mean_series(df: pd.DataFrame, value_col: str) -> pd.DataFrame:
    """Monthly mean of `value_col` per country (time series on calendar month start)."""
    if df.empty or value_col not in df.columns:
        return pd.DataFrame()
    d = df.dropna(subset=[value_col, "_dt", "Country"])
    if d.empty:
        return pd.DataFrame()
    d = d.set_index("_dt")
    out = (
        d.groupby("Country", group_keys=True)[[value_col]]
        .resample("MS")
        .mean()
        .dropna(subset=[value_col])
        .reset_index()
    )
    return out


def figure_temperature_trend(
    df: pd.DataFrame,
    *,
    prefer_monthly: bool = True,
) -> go.Figure:
    """Line chart: monthly mean T2M (recommended) or daily T2M if not enough data."""
    if df.empty or "T2M" not in df.columns:
        return _empty_fig("No T2M column or no rows after filters.")

    plot_df = (
        monthly_mean_series(df, "T2M")
        if prefer_monthly
        else df.dropna(subset=["T2M"])[["Country", "_dt", "T2M"]].copy()
    )
    if plot_df.empty:
        plot_df = df.dropna(subset=["T2M"])[["Country", "_dt", "T2M"]].copy()
    if "_dt" not in plot_df.columns and "index" in plot_df.columns:
        plot_df = plot_df.rename(columns={"index": "_dt"})

    fig = px.line(
        plot_df,
        x="_dt",
        y="T2M",
        color="Country",
        title="Mean temperature (T2M) trend",
        labels={"T2M": "T2M (°C)", "_dt": "Date", "index": "Date"},
    )
    fig.update_layout(hovermode="x unified", template="plotly_white", height=480)
    return fig


def figure_precipitation_boxplot(df: pd.DataFrame) -> go.Figure:
    if df.empty or "PRECTOTCORR" not in df.columns:
        return _empty_fig("No PRECTOTCORR column or no rows after filters.")
    p = df.dropna(subset=["PRECTOTCORR"])
    if p.empty:
        return _empty_fig("No valid precipitation after filtering.")
    fig = px.box(
        p,
        x="Country",
        y="PRECTOTCORR",
        color="Country",
        title="Daily precipitation (PRECTOTCORR) distribution by country",
        points=False,
    )
    fig.update_layout(
        yaxis_title="PRECTOTCORR (mm/day)",
        xaxis_title="",
        showlegend=False,
        template="plotly_white",
        height=480,
    )
    return fig


def figure_variable_time_series(
    df: pd.DataFrame,
    variable: str,
    *,
    prefer_monthly: bool = True,
) -> go.Figure:
    if df.empty or variable not in df.columns:
        return _empty_fig(f"Column {variable!r} missing or no data.")

    ylabel = f"{variable}"

    plot_df = (
        monthly_mean_series(df, variable) if prefer_monthly else _daily_plot_df(df, variable)
    )
    if plot_df.empty and prefer_monthly:
        plot_df = _daily_plot_df(df, variable)

    if plot_df.empty:
        return _empty_fig("No values to plot for this variable.")

    fig = px.line(
        plot_df,
        x="_dt",
        y=variable,
        color="Country",
        title=f"{variable} — time series (monthly mean where applicable)",
        labels={variable: ylabel, "_dt": "Date"},
    )
    fig.update_layout(hovermode="x unified", template="plotly_white", height=480)
    return fig


def _daily_plot_df(df: pd.DataFrame, variable: str) -> pd.DataFrame:
    return df.dropna(subset=[variable])[["Country", "_dt", variable]].copy()


def _empty_fig(msg: str) -> go.Figure:
    fig = go.Figure()
    fig.add_annotation(
        x=0.5,
        y=0.5,
        xref="paper",
        yref="paper",
        text=msg,
        showarrow=False,
        font=dict(size=14, color="gray"),
    )
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    fig.update_layout(height=320, template="plotly_white", title="No data")
    return fig


def year_bounds(df: pd.DataFrame) -> tuple[int, int]:
    if df.empty or "_dt" not in df.columns or df["_dt"].isna().all():
        return 2015, 2026
    y = df["_dt"].dt.year
    return int(y.min()), int(y.max())
