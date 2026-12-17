import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from scipy import stats

df = pd.read_csv("data/processed/analytic.csv")

# Main variables

w = df["WTMEC2YR"]
sbp = df["SBP"]
sleep = df["SLEEP_WEEK"]

short = sleep < 7
normal = (sleep >= 7) & (sleep <= 9)

# Bootstrap settings

rng = np.random.default_rng(1405)

B = 20000
alpha = 0.05

# Survey design

keys = [df["SDMVSTRA"], df["SDMVPSU"]]

n_strata = df["SDMVSTRA"].nunique()

n_psu = df.groupby(
    ["SDMVSTRA", "SDMVPSU"]
).ngroups

degrees_freedom = n_psu - n_strata

t_critical = stats.t.ppf(
    1 - alpha / 2,
    degrees_freedom
)

# Calculate PSU totals

def psu_totals(values):

    totals = values.groupby(keys).sum().unstack()

    assert totals.shape == (15, 2)
    assert not totals.isna().any().any()

    return totals.to_numpy()


# Analytical standard error

def survey_se(linearized):

    totals = psu_totals(linearized)

    differences = totals[:, 0] - totals[:, 1]

    variance = np.sum(differences ** 2)

    return np.sqrt(variance)


# Weighted estimates

def weighted_estimate(values, weights):

    estimate = np.average(
        values,
        weights=weights
    )

    linearized = (
        weights * (values - estimate)
        / weights.sum()
    )

    return estimate, linearized


# Original weighted mean

mean_sbp, lin_mean = weighted_estimate(
    sbp, w
)

# Original weighted standard deviation

variance_sbp = np.average(
    (sbp - mean_sbp) ** 2,
    weights=w
)

sd_sbp = np.sqrt(variance_sbp)

# Delta method for standard deviation

lin_sd = (
    w * ((sbp - mean_sbp) ** 2 - variance_sbp)
    / (2 * sd_sbp * w.sum())
)

# Original difference between groups

mean_short, lin_short = weighted_estimate(
    sbp, w * short
)

mean_normal, lin_normal = weighted_estimate(
    sbp, w * normal
)

difference = mean_short - mean_normal

lin_difference = lin_short - lin_normal

# Analytical standard errors

se_mean = survey_se(lin_mean)

se_sd = survey_se(lin_sd)

se_difference = survey_se(lin_difference)

# Rao-Wu rescaled bootstrap

selected = rng.integers(
    0, 2,
    size=(B, n_strata)
)

rows = np.arange(n_strata)


def bootstrap_total(values):

    totals = psu_totals(values)

    selected_totals = totals[rows, selected]

    return 2 * selected_totals.sum(axis=1)


# Bootstrap mean

boot_weights = bootstrap_total(w)

boot_mean = (
    bootstrap_total(w * sbp)
    / boot_weights
)

# Bootstrap standard deviation

boot_second_moment = (
    bootstrap_total(w * sbp ** 2)
    / boot_weights
)

boot_variance = (
    boot_second_moment - boot_mean ** 2
)

boot_sd = np.sqrt(boot_variance)

# Bootstrap difference between means

boot_short = (
    bootstrap_total(w * short * sbp)
    / bootstrap_total(w * short)
)

boot_normal = (
    bootstrap_total(w * normal * sbp)
    / bootstrap_total(w * normal)
)

boot_difference = boot_short - boot_normal

# Compare confidence intervals

def compare_ci(name, estimate, se, bootstrap_values):

    analytical_lower = estimate - t_critical * se

    analytical_upper = estimate + t_critical * se

    bootstrap_lower = np.percentile(
        bootstrap_values, 2.5
    )

    bootstrap_upper = np.percentile(
        bootstrap_values, 97.5
    )

    bootstrap_se = np.std(
        bootstrap_values,
        ddof=1
    )

    return {
        "Parameter": name,
        "Estimate": estimate,
        "Analytical SE": se,
        "Bootstrap SE": bootstrap_se,
        "Analytical Lower": analytical_lower,
        "Analytical Upper": analytical_upper,
        "Bootstrap Lower": bootstrap_lower,
        "Bootstrap Upper": bootstrap_upper
    }


# Results table

results = pd.DataFrame([

    compare_ci(
        "Mean SBP",
        mean_sbp,
        se_mean,
        boot_mean
    ),

    compare_ci(
        "Standard deviation",
        sd_sbp,
        se_sd,
        boot_sd
    ),

    compare_ci(
        "Short - Normal",
        difference,
        se_difference,
        boot_difference
    )

])

print("Bootstrap repetitions:", B)

print("Number of strata:", n_strata)

print("Number of PSUs:", n_psu)

print("\nConfidence interval comparison:")

print(results.round(4).to_string(index=False))

# Save results

os.makedirs("reports/phase3", exist_ok=True)

os.makedirs("figures/phase3", exist_ok=True)

results.to_csv(
    "reports/phase3/bootstrap_comparison.csv",
    index=False
)

# Bootstrap distributions

fig, axes = plt.subplots(
    1, 3,
    figsize=(16, 5)
)

plots = [
    (boot_mean, mean_sbp, "Weighted Mean SBP"),
    (boot_sd, sd_sbp, "Weighted Standard Deviation"),
    (boot_difference, difference, "Short - Normal")
]

for ax, (values, estimate, title) in zip(axes, plots):

    lower = np.percentile(values, 2.5)

    upper = np.percentile(values, 97.5)

    ax.hist(
        values,
        bins=40,
        color="steelblue",
        edgecolor="white"
    )

    ax.axvline(
        estimate,
        color="red",
        linewidth=2,
        label="Original estimate"
    )

    ax.axvline(
        lower,
        color="green",
        linestyle="--",
        label="95% Bootstrap CI"
    )

    ax.axvline(
        upper,
        color="green",
        linestyle="--"
    )

    ax.set_title(title)

    ax.set_xlabel("Estimate (mmHg)")

    ax.set_ylabel("Frequency")

    ax.legend(fontsize=8)

plt.tight_layout()

plt.savefig(
    "figures/phase3/bootstrap_distributions.png",
    dpi=200
)

plt.show()
