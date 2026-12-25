"""Stage 1, Steps 4-6: EDA, model evaluation, interpretation.

Run from the project folder (Final Project/):

    python stage1_eda_models.py

Inputs:
    stage1_blocks_clean.csv   (67 blocks, 9 features, 1 target, from Steps 1-3)

Outputs (all in outputs/):
    eda_summary.csv                 distribution summary and IQR outlier counts
    feature_correlations.csv        Pearson correlation matrix (features + target)
    collinearity_pairs.csv          feature pairs with |r| >= 0.70
    vif.csv                         variance inflation factors (redundancy check)
    model_metrics.csv               MAE / RMSE / R2 + bootstrap CIs, block CV & zone CV
    predictions.csv                 block-level 5-fold CV predictions (one row per block)
    predictions_zone_cv.csv         leave-one-zone-out predictions (one row per block)
    weather_value_test.csv          paired bootstrap: does set C beat set A?
    per_zone_errors.csv             error by zone for baseline, Ridge C, RF C
    tuning_choices.csv              hyperparameters chosen inside each training fold
    redundancy_check.csv            sensitivity: C_reduced (7 features) vs C (9)
    rf_feature_importance.csv       mean RF impurity importance across folds (set C)
    fig_*.png                       figures for the report, notebook and slides

Validation design
-----------------
Two complementary grouped splits, both using the same rows for A, B and C:
  * block_cv : 5-fold StratifiedKFold on zone, shuffled (seed 42). Every block is
               held out once; folds keep the zone mix. Tests predicting a new block
               in a known zone.
  * zone_cv  : leave-one-zone-out (8 folds). Every block is held out once; the whole
               zone is unseen. Tests transport to a new zone.

Preprocessing and tuning happen only inside each training fold:
  * Ridge: StandardScaler + Ridge; alpha chosen from [0.1, 1, 10, 100].
  * Random Forest: 300 trees; grid over (min_samples_leaf, max_features).
  * Mean baseline: mean of the training-fold target.
No test-fold target is used for fitting or tuning.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GroupKFold, LeaveOneGroupOut, StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

BASE = Path(__file__).resolve().parent
CSV = BASE / "stage1_blocks_clean.csv"
OUT = BASE / "outputs"
OUT.mkdir(exist_ok=True)

TARGET = "young_fruits_mean_per_plant_60dat"
PLANT = [
    "survival_rate_pct_7dat",
    "vigor_mean_30dat",
    "height_mean_cm_30dat",
    "canopy_mean_cm_30dat",
    "branches_mean_30dat",
    "flowers_mean_per_plant_45dat",
]
WEATHER = ["cum_gdd_0_45dat", "total_rainfall_mm_0_45dat", "mean_rh_pct_0_45dat"]
FEATURES = PLANT + WEATHER

FEATURE_SETS = {"A": PLANT, "B": WEATHER, "C": FEATURES}
# Sensitivity set for the Step 4 redundancy check: drop two plant size measures
# that correlate strongly with height (canopy, branches); keep all weather features.
C_REDUCED = [
    "survival_rate_pct_7dat",
    "vigor_mean_30dat",
    "height_mean_cm_30dat",
    "flowers_mean_per_plant_45dat",
    "cum_gdd_0_45dat",
    "total_rainfall_mm_0_45dat",
    "mean_rh_pct_0_45dat",
]

LABELS = {
    "survival_rate_pct_7dat": "Survival 7 DAT (%)",
    "vigor_mean_30dat": "Vigor 30 DAT (1-5)",
    "height_mean_cm_30dat": "Height 30 DAT (cm)",
    "canopy_mean_cm_30dat": "Canopy 30 DAT (cm)",
    "branches_mean_30dat": "Branches 30 DAT (count)",
    "flowers_mean_per_plant_45dat": "Flowers 45 DAT (/plant)",
    "cum_gdd_0_45dat": "GDD 0-45 DAT (degC-days)",
    "total_rainfall_mm_0_45dat": "Rainfall 0-45 DAT (mm)",
    "mean_rh_pct_0_45dat": "Mean RH 0-45 DAT (%)",
    "young_fruits_mean_per_plant_60dat": "Young fruits 60 DAT (/plant) - target",
}

RANDOM_STATE = 42
N_TREES = 300
N_BOOT = 2000
RIDGE_ALPHAS = [0.1, 1.0, 10.0, 100.0]
RF_GRID = [(1, 0.33), (2, 0.33), (2, 0.50), (3, 0.33)]  # (min_samples_leaf, max_features)

# Colors used in figures (also used by the slide deck).
C_NAVY = "#0F1D2E"
C_TEAL = "#2A9D8F"
C_ORANGE = "#E8A33D"
C_GRAY = "#8D99AE"
C_RED = "#C8553D"
C_BLUE = "#3A7CA5"

plt.rcParams.update(
    {
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "axes.edgecolor": "#CBD5E1",
        "axes.labelcolor": C_NAVY,
        "axes.titlecolor": C_NAVY,
        "axes.titlesize": 12,
        "axes.labelsize": 10,
        "xtick.color": "#334155",
        "ytick.color": "#334155",
        "font.size": 10,
        "axes.grid": True,
        "grid.color": "#E2E8F0",
        "grid.linewidth": 0.8,
        "axes.axisbelow": True,
        "figure.dpi": 150,
        "savefig.dpi": 170,
        "savefig.bbox": "tight",
    }
)


# --------------------------------------------------------------------------- data
def load_data() -> pd.DataFrame:
    df = pd.read_csv(CSV)
    assert len(df) == 67, len(df)
    assert int(df[TARGET].isna().sum()) == 0
    assert int(df["block_id"].duplicated().sum()) == 0
    return df


# --------------------------------------------------------------------------- EDA
def run_eda(df: pd.DataFrame) -> None:
    y = df[TARGET].to_numpy(float)
    zones = df["zone"].to_numpy()

    # 1. Distribution summary + IQR outliers
    rows = []
    for col in FEATURES + [TARGET]:
        s = df[col].astype(float)
        q1, q3 = s.quantile(0.25), s.quantile(0.75)
        iqr = q3 - q1
        lo, hi = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        rows.append(
            {
                "variable": col,
                "role": "target" if col == TARGET else ("plant" if col in PLANT else "weather"),
                "n": int(s.notna().sum()),
                "missing": int(s.isna().sum()),
                "mean": s.mean(),
                "std": s.std(),
                "min": s.min(),
                "q1": q1,
                "median": s.median(),
                "q3": q3,
                "max": s.max(),
                "skew": s.skew(),
                "outliers_iqr": int(((s < lo) | (s > hi)).sum()),
            }
        )
    eda = pd.DataFrame(rows).round(3)
    eda.to_csv(OUT / "eda_summary.csv", index=False)

    # 2. Correlations + collinearity pairs
    corr = df[FEATURES + [TARGET]].corr(method="pearson").round(3)
    corr.to_csv(OUT / "feature_correlations.csv")

    pairs = []
    for i, a in enumerate(FEATURES):
        for b in FEATURES[i + 1 :]:
            r = corr.loc[a, b]
            if abs(r) >= 0.70:
                pairs.append({"feature_1": a, "feature_2": b, "pearson_r": r})
    pairs_df = pd.DataFrame(pairs).sort_values("pearson_r", key=np.abs, ascending=False)
    pairs_df.to_csv(OUT / "collinearity_pairs.csv", index=False)

    # 3. VIF (helper regression, no statsmodels needed)
    vif_rows = []
    X = df[FEATURES].astype(float)
    for col in FEATURES:
        others = X.drop(columns=col).to_numpy()
        r2 = LinearRegression().fit(others, X[col].to_numpy()).score(others, X[col].to_numpy())
        vif_rows.append({"feature": col, "r2_on_others": r2, "vif": 1.0 / max(1e-9, 1.0 - r2)})
    pd.DataFrame(vif_rows).round(3).sort_values("vif", ascending=False).to_csv(
        OUT / "vif.csv", index=False
    )

    # 4. Distribution figure: 2 rows x 5 columns
    fig, axes = plt.subplots(2, 5, figsize=(18, 7))
    axes = axes.ravel()
    for ax, col in zip(axes, FEATURES + [TARGET]):
        color = C_ORANGE if col == TARGET else (C_TEAL if col in PLANT else C_BLUE)
        ax.hist(df[col], bins=12, color=color, edgecolor="white", alpha=0.9)
        ax.axvline(df[col].mean(), color=C_NAVY, lw=1.4, ls="--", label="mean")
        ax.axvline(df[col].median(), color=C_RED, lw=1.4, ls=":", label="median")
        ax.set_title(LABELS[col], fontsize=9.5, pad=6)
        ax.grid(axis="x", visible=False)
    axes[0].legend(fontsize=7, frameon=False, loc="upper right")
    fig.suptitle(
        "Step 4 - Distributions of the 9 features and the target (67 blocks)",
        fontsize=14,
        color=C_NAVY,
        y=1.01,
    )
    fig.tight_layout()
    fig.savefig(OUT / "fig_feature_distributions.png")
    plt.close(fig)

    # 5. Correlation heatmap (features + target)
    cols = FEATURES + [TARGET]
    mat = df[cols].corr().to_numpy()
    labels = [LABELS[c].replace(" - target", "*").replace(" (degC-days)", "") for c in cols]
    fig, ax = plt.subplots(figsize=(10, 8.2))
    im = ax.imshow(mat, cmap="RdBu_r", vmin=-1, vmax=1)
    ax.set_xticks(range(len(cols)), labels=labels, rotation=45, ha="right", fontsize=8.5)
    ax.set_yticks(range(len(cols)), labels=labels, fontsize=8.5)
    for i in range(len(cols)):
        for j in range(len(cols)):
            v = mat[i, j]
            txt = f"{v:.2f}"
            ax.text(j, i, txt, ha="center", va="center", fontsize=7.3,
                    color="white" if abs(v) > 0.6 else C_NAVY)
    ax.grid(False)
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.03, label="Pearson r")
    ax.set_title("Step 4 - Correlation matrix (features and target*, n = 67)", pad=12)
    fig.tight_layout()
    fig.savefig(OUT / "fig_correlation_heatmap.png")
    plt.close(fig)

    # 6. Zone profile: target differs by zone and weather is tied to zone
    zone_stats = (
        df.groupby("zone")
        .agg(n=("block_id", "count"), target_mean=(TARGET, "mean"),
             rainfall=( "total_rainfall_mm_0_45dat", "mean"),
             gdd=("cum_gdd_0_45dat", "mean"))
        .round(1)
    )
    zone_stats.to_csv(OUT / "zone_profile.csv")


# --------------------------------------------------------------------------- CV helpers
def outer_splits(df: pd.DataFrame, scheme: str):
    if scheme == "block_cv":
        skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
        return list(skf.split(df, df["zone"]))
    logo = LeaveOneGroupOut()
    return list(logo.split(df, df[TARGET], groups=df["zone"]))


def inner_splits(X: np.ndarray, zones: np.ndarray, scheme: str):
    if scheme == "block_cv":
        skf = StratifiedKFold(n_splits=4, shuffle=True, random_state=7)
        return list(skf.split(X, zones))
    gkf = GroupKFold(n_splits=min(4, len(np.unique(zones))))
    return list(gkf.split(X, groups=zones))


def ridge_pipe(alpha: float) -> Pipeline:
    return Pipeline([("scaler", StandardScaler()), ("ridge", Ridge(alpha=alpha))])


def rf_model(leaf: int, max_features: float) -> RandomForestRegressor:
    return RandomForestRegressor(
        n_estimators=N_TREES,
        min_samples_leaf=leaf,
        max_features=max_features,
        random_state=RANDOM_STATE,
        n_jobs=1,
    )


def tune_inner(Xtr, ytr, ztr, scheme, kind):
    """Select Ridge alpha or RF config using inner CV on the training fold only."""
    best_score, best_cfg = np.inf, None
    if kind == "Ridge":
        candidates = [("alpha", a) for a in RIDGE_ALPHAS]
    else:
        candidates = [("rf", g) for g in RF_GRID]
    for tag, cfg in candidates:
        abs_err = []
        for itr, ite in inner_splits(Xtr, ztr, scheme):
            model = ridge_pipe(cfg) if tag == "alpha" else rf_model(*cfg)
            model.fit(Xtr[itr], ytr[itr])
            abs_err.extend(np.abs(ytr[ite] - model.predict(Xtr[ite])))
        score = float(np.mean(abs_err))
        if score < best_score - 1e-12:
            best_score, best_cfg = score, cfg
    if kind == "Ridge":
        return {"alpha": best_cfg}, best_score
    return {"min_samples_leaf": best_cfg[0], "max_features": best_cfg[1]}, best_score


def run_validation(df: pd.DataFrame, scheme: str):
    y = df[TARGET].to_numpy(float)
    zones = df["zone"].to_numpy()
    splits = outer_splits(df, scheme)
    keys = [("Mean baseline", "Baseline")] + [
        (m, s) for m in ("Ridge", "Random Forest") for s in ("A", "B", "C", "C_reduced")
    ]
    preds = {k: np.full(len(df), np.nan) for k in keys}
    fold_id = np.full(len(df), -1)
    tuning_rows = []
    importances = []

    for f, (tr, te) in enumerate(splits, start=1):
        fold_id[te] = f
        fold_label = int(np.unique(zones[te])[0]) if scheme == "zone_cv" else f
        ytr = y[tr]

        # Mean baseline (no features)
        preds[("Mean baseline", "Baseline")][te] = ytr.mean()

        for s, cols in [(k, FEATURE_SETS[k]) for k in ("A", "B", "C")] + [("C_reduced", C_REDUCED)]:
            X = df[cols].to_numpy(float)
            Xtr, Xte, ztr = X[tr], X[te], zones[tr]

            # Ridge
            cfg, inner_mae = tune_inner(Xtr, ytr, ztr, scheme, "Ridge")
            model = ridge_pipe(cfg["alpha"])
            model.fit(Xtr, ytr)
            preds[("Ridge", s)][te] = model.predict(Xte)
            tuning_rows.append(
                {
                    "validation": scheme,
                    "feature_set": s,
                    "model": "Ridge",
                    "fold": fold_label,
                    "n_train": len(tr),
                    "n_test": len(te),
                    "chosen": f"alpha={cfg['alpha']}",
                    "inner_mae": round(inner_mae, 3),
                }
            )

            # Random Forest
            cfg, inner_mae = tune_inner(Xtr, ytr, ztr, scheme, "Random Forest")
            model = rf_model(cfg["min_samples_leaf"], cfg["max_features"])
            model.fit(Xtr, ytr)
            preds[("Random Forest", s)][te] = model.predict(Xte)
            if s == "C":
                importances.append(model.feature_importances_)
            tuning_rows.append(
                {
                    "validation": scheme,
                    "feature_set": s,
                    "model": "Random Forest",
                    "fold": fold_label,
                    "n_train": len(tr),
                    "n_test": len(te),
                    "chosen": (
                        f"min_samples_leaf={cfg['min_samples_leaf']}, "
                        f"max_features={cfg['max_features']:.2f}"
                    ),
                    "inner_mae": round(inner_mae, 3),
                }
            )

    # Mean baseline also evaluated once per fold for metrics; assign same fold ids.
    out = {}
    for k in keys:
        out[k] = {"pred": preds[k], "fold": fold_id.copy()}
    summary_tuning = pd.DataFrame(tuning_rows)
    imp = pd.DataFrame(importances, columns=FEATURES)
    return out, summary_tuning, imp


# --------------------------------------------------------------------------- metrics
def point_metrics(y, p):
    return (
        float(mean_absolute_error(y, p)),
        float(np.sqrt(mean_squared_error(y, p))),
        float(r2_score(y, p)),
    )


def bootstrap_metrics(y, p, n_boot=N_BOOT, seed=RANDOM_STATE):
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(y), size=(n_boot, len(y)))
    # compute metrics from resampled block indices directly
    yb = y[idx]
    pb = p[idx]
    mae = np.mean(np.abs(yb - pb), axis=1)
    rmse = np.sqrt(np.mean((yb - pb) ** 2, axis=1))
    return (
        float(np.percentile(mae, 2.5)),
        float(np.percentile(mae, 97.5)),
        float(np.percentile(rmse, 2.5)),
        float(np.percentile(rmse, 97.5)),
    )


def paired_bootstrap(y, pa, pc, n_boot=N_BOOT, seed=RANDOM_STATE):
    """Improvement from A (pa) to C (pc): negative delta means C is better."""
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(y), size=(n_boot, len(y)))
    yb, ab, cb = y[idx], pa[idx], pc[idx]
    d_mae = np.mean(np.abs(yb - cb) - np.abs(yb - ab), axis=1)
    d_rmse = np.sqrt(np.mean((yb - cb) ** 2, axis=1)) - np.sqrt(
        np.mean((yb - ab) ** 2, axis=1)
    )
    pct_better = float(100.0 * np.mean(np.abs(y - pc) < np.abs(y - pa)))
    return (
        float(np.percentile(d_mae, 2.5)),
        float(np.percentile(d_mae, 97.5)),
        float(np.percentile(d_rmse, 2.5)),
        float(np.percentile(d_rmse, 97.5)),
        pct_better,
    )


def build_outputs(df, results):
    y = df[TARGET].to_numpy(float)
    metric_rows = []
    compare_rows = []

    for scheme, res in results.items():
        for (model_name, fset), v in res.items():
            p = v["pred"]
            folds = v["fold"]
            mae, rmse, r2 = point_metrics(y, p)
            ci = bootstrap_metrics(y, p)
            fold_maes = [
                mean_absolute_error(y[folds == f], p[folds == f]) for f in np.unique(folds)
            ]
            row = {
                "validation": scheme,
                "feature_set": fset,
                "model": model_name,
                "n_blocks": len(y),
                "n_folds": len(np.unique(folds)),
                "MAE": mae,
                "RMSE": rmse,
                "R2": r2,
                "MAE_ci_low": ci[0],
                "MAE_ci_high": ci[1],
                "RMSE_ci_low": ci[2],
                "RMSE_ci_high": ci[3],
                "fold_MAE_mean": float(np.mean(fold_maes)),
                "fold_MAE_sd": float(np.std(fold_maes, ddof=1)),
            }
            if scheme == "block_cv":
                if not (fset in ("A", "B", "C") or fset == "Baseline"):
                    # append sensitivity rows to a separate table later
                    pass
            metric_rows.append(row)

        # Paired weather-value test (C vs A), Ridge and RF
        for model_name in ("Ridge", "Random Forest"):
            pa = res[(model_name, "A")]["pred"]
            pc = res[(model_name, "C")]["pred"]
            d_mae = float(mean_absolute_error(y, pc) - mean_absolute_error(y, pa))
            d_rmse = float(
                np.sqrt(mean_squared_error(y, pc)) - np.sqrt(mean_squared_error(y, pa))
            )
            ci_low, ci_high, r_low, r_high, pct_better = paired_bootstrap(y, pa, pc)
            compare_rows.append(
                {
                    "validation": scheme,
                    "model": model_name,
                    "comparison": "C (plant + weather) minus A (plant only)",
                    "delta_MAE": d_mae,
                    "delta_MAE_ci_low": ci_low,
                    "delta_MAE_ci_high": ci_high,
                    "delta_RMSE": d_rmse,
                    "delta_RMSE_ci_low": r_low,
                    "delta_RMSE_ci_high": r_high,
                    "pct_blocks_C_better": pct_better,
                }
            )

    metrics = pd.DataFrame(metric_rows)
    main = metrics[metrics["feature_set"].isin(["Baseline", "A", "B", "C"])].copy()
    sens = metrics[~metrics["feature_set"].isin(["Baseline", "A", "B", "C"])].copy()

    num = [
        "MAE", "RMSE", "R2", "MAE_ci_low", "MAE_ci_high", "RMSE_ci_low",
        "RMSE_ci_high", "fold_MAE_mean", "fold_MAE_sd",
    ]
    main[num] = main[num].round(3)
    main.to_csv(OUT / "model_metrics.csv", index=False)

    if len(sens):
        sens[num] = sens[num].round(3)
        sens.to_csv(OUT / "redundancy_check.csv", index=False)

    comp = pd.DataFrame(compare_rows).round(3)
    comp.to_csv(OUT / "weather_value_test.csv", index=False)
    return main


def write_predictions(df, results):
    meta = df[["block_id", "zone", "planting_date", TARGET]].copy()
    for scheme, fname in [("block_cv", "predictions.csv"), ("zone_cv", "predictions_zone_cv.csv")]:
        table = meta.copy()
        res = results[scheme]
        table["fold"] = res[("Mean baseline", "Baseline")]["fold"].astype(int)
        table["pred_mean_baseline"] = res[("Mean baseline", "Baseline")]["pred"]
        for model_tag, model_name in [("ridge", "Ridge"), ("rf", "Random Forest")]:
            for s in ("A", "B", "C"):
                table[f"pred_{model_tag}_{s}"] = res[(model_name, s)]["pred"]
        # Best model highlighted for Stage 2; still an out-of-fold prediction.
        table["pred_recommended_rf_C"] = table["pred_rf_C"]
        for c in table.columns:
            if c.startswith("pred_"):
                table[c] = table[c].round(2)
        table.to_csv(OUT / fname, index=False)


def per_zone(df, results):
    rows = []
    for scheme in ("block_cv", "zone_cv"):
        y = df[TARGET].to_numpy(float)
        for model_name, fset in [("Mean baseline", "Baseline"), ("Ridge", "C"), ("Random Forest", "C")]:
            p = results[scheme][(model_name, fset)]["pred"]
            for z in sorted(df["zone"].unique()):
                mask = df["zone"].to_numpy() == z
                rows.append(
                    {
                        "validation": scheme,
                        "model": model_name,
                        "feature_set": fset,
                        "zone": int(z),
                        "n_blocks": int(mask.sum()),
                        "actual_mean": float(y[mask].mean()),
                        "pred_mean": float(p[mask].mean()),
                        "MAE": float(mean_absolute_error(y[mask], p[mask])),
                        "RMSE": float(np.sqrt(mean_squared_error(y[mask], p[mask]))),
                        "bias": float(np.mean(p[mask] - y[mask])),
                    }
                )
    out = pd.DataFrame(rows).round(2)
    out.to_csv(OUT / "per_zone_errors.csv", index=False)


# --------------------------------------------------------------------------- figures
def plot_models(metrics: pd.DataFrame):
    # metric labels and validation panels
    order = ["A", "B", "C"]
    names = {"A": "A  Plant only", "B": "B  Weather/GDD only", "C": "C  Combined"}
    models = [("Ridge", C_TEAL), ("Random Forest", C_ORANGE)]
    fig, axes = plt.subplots(2, 2, figsize=(12.5, 7.5))
    metrics_specs = [("MAE", "MAE (fruits/plant)"), ("RMSE", "RMSE (fruits/plant)")]
    for col, scheme in enumerate(["block_cv", "zone_cv"]):
        title = "Block-level 5-fold CV (new block, known zone)" if scheme == "block_cv" else "Leave-one-zone-out CV (new zone)"
        for row, (metric, ylabel) in enumerate(metrics_specs):
            ax = axes[row, col]
            sub = metrics[metrics["validation"] == scheme]
            base = sub[sub["feature_set"] == "Baseline"][metric].iloc[0]
            x = np.arange(3)
            w = 0.36
            for i, (model, color) in enumerate(models):
                vals = [sub[(sub["feature_set"] == s) & (sub["model"] == model)][metric].iloc[0] for s in order]
                bars = ax.bar(x + (i - 0.5) * w, vals, w, label=model, color=color, edgecolor="white")
                for b, v in zip(bars, vals):
                    ax.text(b.get_x() + b.get_width() / 2, v + 0.12, f"{v:.1f}", ha="center", va="bottom", fontsize=8)
            ax.axhline(base, color=C_GRAY, ls="--", lw=1.5, label=f"Mean baseline ({base:.1f})")
            ax.set_xticks(x, [names[s] for s in order], fontsize=9)
            ax.set_ylabel(ylabel)
            ax.set_title(f"{'MAE' if metric == 'MAE' else 'RMSE'} - {title}", fontsize=10)
            ax.grid(axis="x", visible=False)
            ax.set_ylim(0, max(sub[metric].max(), base) * 1.18)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=3, frameon=False, fontsize=9, bbox_to_anchor=(0.5, 1.01))
    fig.suptitle(
        "Step 5 - Model comparison: plant vs weather vs combined (lower is better)",
        fontsize=14, color=C_NAVY, y=1.05,
    )
    fig.tight_layout()
    fig.savefig(OUT / "fig_model_comparison.png")
    plt.close(fig)


def plot_actual_vs_pred(df, results):
    y = df[TARGET].to_numpy(float)
    zones = df["zone"].to_numpy()
    fig, axes = plt.subplots(1, 2, figsize=(12, 5.6), sharex=True, sharey=True)
    cmap = plt.get_cmap("tab10")
    uz = sorted(df["zone"].unique())
    lim = [0, 55]
    for ax, scheme, title in [
        (axes[0], "block_cv", "Block-level 5-fold CV"),
        (axes[1], "zone_cv", "Leave-one-zone-out CV"),
    ]:
        p = results[scheme][("Random Forest", "C")]["pred"]
        for i, z in enumerate(uz):
            m = zones == z
            ax.scatter(y[m], p[m], s=46, alpha=0.9, color=cmap(i % 10), edgecolor="white",
                       linewidth=0.7)
        ax.plot(lim, lim, ls="--", color=C_NAVY, lw=1.4, label="Perfect prediction")
        mae, rmse, r2 = point_metrics(y, p)
        ax.text(0.04, 0.96, f"MAE {mae:.2f}\nRMSE {rmse:.2f}\nR2 {r2:.2f}\nn = 67",
                transform=ax.transAxes, va="top", fontsize=9,
                bbox=dict(boxstyle="round,pad=0.35", fc="white", ec="#CBD5E1"))
        ax.set_xlim(lim)
        ax.set_ylim(0, 52)
        ax.set_xlabel("Actual young fruits per plant at 60 DAT")
        ax.set_title(f"Random Forest - set C - {title}", fontsize=11)
    axes[0].set_ylabel("Predicted young fruits per plant")
    axes[0].legend(loc="lower right", frameon=True, framealpha=0.9, fontsize=8.5)
    fig.suptitle(
        "Step 6 - Actual vs predicted on held-out blocks (RF, combined features)",
        fontsize=14, color=C_NAVY, y=1.04,
    )
    fig.tight_layout()
    fig.savefig(OUT / "fig_actual_vs_predicted.png")
    plt.close(fig)


def plot_zone_errors(df, results):
    y = df[TARGET].to_numpy(float)
    zones = df["zone"].to_numpy()
    uz = sorted(df["zone"].unique())
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.9))
    x = np.arange(len(uz))
    w = 0.38

    # left: block CV MAE by zone
    ax = axes[0]
    base = [mean_absolute_error(y[zones == z], results["block_cv"][("Mean baseline", "Baseline")]["pred"][zones == z]) for z in uz]
    rf = [mean_absolute_error(y[zones == z], results["block_cv"][("Random Forest", "C")]["pred"][zones == z]) for z in uz]
    ax.bar(x - w / 2, base, w, color=C_GRAY, label="Mean baseline")
    ax.bar(x + w / 2, rf, w, color=C_ORANGE, label="RF, set C")
    ax.set_xticks(x, [f"Z{z}\n(n={int((zones==z).sum())})" for z in uz], fontsize=8.5)
    ax.set_ylabel("MAE (fruits/plant)")
    ax.set_title("Block-level 5-fold CV: MAE by zone", fontsize=10.5)
    ax.legend(frameon=False, fontsize=8.5)
    ax.grid(axis="x", visible=False)

    # right: per-zone mean actual vs mean predicted (block CV RF vs LOZO RF)
    ax = axes[1]
    actual_mean = [y[zones == z].mean() for z in uz]
    pred_block = [results["block_cv"][("Random Forest", "C")]["pred"][zones == z].mean() for z in uz]
    pred_zone = [results["zone_cv"][("Random Forest", "C")]["pred"][zones == z].mean() for z in uz]
    ax.plot(x, actual_mean, "-o", color=C_NAVY, lw=2.2, ms=6, label="Actual mean")
    ax.plot(x, pred_block, "--s", color=C_ORANGE, lw=1.8, ms=5, label="Predicted mean - block CV")
    ax.plot(x, pred_zone, ":^", color=C_RED, lw=1.8, ms=5, label="Predicted mean - zone CV")
    ax.set_xticks(x, [f"Z{z}" for z in uz], fontsize=8.5)
    ax.set_ylabel("Young fruits per plant (mean)")
    ax.set_title("Mean actual vs mean predicted, by zone", fontsize=10.5)
    ax.legend(frameon=False, fontsize=8)
    fig.suptitle("Step 6 - Where the errors sit: zone differences dominate", fontsize=14, color=C_NAVY, y=1.03)
    fig.tight_layout()
    fig.savefig(OUT / "fig_zone_errors.png")
    plt.close(fig)


def plot_importance(imp: pd.DataFrame):
    stats = pd.DataFrame(
        {"feature": FEATURES, "mean_importance": imp.mean().to_numpy(), "sd": imp.std(ddof=1).to_numpy()}
    ).sort_values("mean_importance")
    stats["label"] = stats["feature"].map(LABELS).str.replace(" (degC-days)", "", regex=False)
    stats.round(4).to_csv(OUT / "rf_feature_importance.csv", index=False)
    colors = [C_TEAL if f in PLANT else C_BLUE for f in stats["feature"]]
    fig, ax = plt.subplots(figsize=(8.6, 4.8))
    ax.barh(stats["label"], stats["mean_importance"], xerr=stats["sd"], color=colors,
            edgecolor="white", capsize=3, error_kw={"ecolor": "#64748B", "lw": 1})
    ax.set_xlabel("Mean impurity importance (RF, set C, 5 folds)")
    ax.set_title("Step 6 - What the Random Forest uses (teal = plant, blue = weather)", fontsize=11.5)
    ax.grid(axis="y", visible=False)
    fig.tight_layout()
    fig.savefig(OUT / "fig_rf_importance.png")
    plt.close(fig)


# --------------------------------------------------------------------------- main
def main():
    df = load_data()
    print("Loaded", CSV.name, df.shape)
    run_eda(df)

    results = {}
    tune_tables = []
    imp_frames = []
    for scheme in ("block_cv", "zone_cv"):
        res, tune, imp = run_validation(df, scheme)
        results[scheme] = res
        tune_tables.append(tune)
        imp_frames.append(imp)

    pd.concat(tune_tables, ignore_index=True).to_csv(OUT / "tuning_choices.csv", index=False)

    metrics = build_outputs(df, results)
    write_predictions(df, results)
    per_zone(df, results)
    plot_models(metrics)
    plot_actual_vs_pred(df, results)
    plot_zone_errors(df, results)
    plot_importance(pd.concat(imp_frames, ignore_index=True))

    print("\nModel metrics (main feature sets):")
    print(metrics[["validation", "feature_set", "model", "MAE", "RMSE", "R2"]].to_string(index=False))
    if (OUT / "redundancy_check.csv").exists():
        print("\nRedundancy sensitivity (C_reduced):")
        r = pd.read_csv(OUT / "redundancy_check.csv")
        print(r[["validation", "feature_set", "model", "MAE", "RMSE", "R2"]].to_string(index=False))
    print("\nWeather value (paired bootstrap, C minus A; negative = combined better):")
    print(pd.read_csv(OUT / "weather_value_test.csv").round(3).to_string(index=False))
    print("\nWrote outputs to", OUT)


if __name__ == "__main__":
    main()
