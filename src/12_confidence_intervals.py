import os
import pandas as pd
import numpy as np
from scipy import stats

df = pd.read_csv("data/processed/analytic.csv")

# Survey design

w = df["WTMEC2YR"]

n_strata = df["SDMVSTRA"].nunique()

n_psu = df.groupby(
    ["SDMVSTRA", "SDMVPSU"]
).ngroups

degrees_freedom = n_psu - n_strata

# Confidence level

confidence = 0.95
alpha = 1 - confidence

t_critical = stats.t.ppf(
    1 - alpha / 2,
    degrees_freedom
)

# Weighted estimates and confidence intervals

def survey_ci(values):

    estimate = np.average(values, weights=w)

    linearized = w * (values - estimate) / w.sum()

    psu_totals = linearized.groupby(
        [df["SDMVSTRA"], df["SDMVPSU"]]
    ).sum().unstack()

    assert psu_totals.shape == (15, 2)
    assert not psu_totals.isna().any().any()

    differences = (
        psu_totals.iloc[:, 0]
        - psu_totals.iloc[:, 1]
    )

    variance = np.sum(differences ** 2)

    se = np.sqrt(variance)

    margin = t_critical * se

    lower = estimate - margin
    upper = estimate + margin

    return estimate, se, margin, lower, upper


# Parameter 1: Mean SBP

sbp = df["SBP"]

mean_results = survey_ci(sbp)

# Parameter 2: Proportion of SBP >= 130

B = (df["SBP"] >= 130).astype(int)

proportion_results = survey_ci(B)

# Results table

results = pd.DataFrame(
    [mean_results, proportion_results],
    columns=[
        "Estimate",
        "SE",
        "Margin",
        "Lower_95",
        "Upper_95"
    ],
    index=[
        "Mean SBP",
        "Proportion SBP >= 130"
    ]
)

print("Number of strata:", n_strata)
print("Number of PSUs:", n_psu)
print("Degrees of freedom:", degrees_freedom)
print("Confidence level:", confidence)
print("Critical t-value:", round(t_critical, 4))

print("\n95% Confidence Intervals:")
print(results.round(4))

# Save results

os.makedirs("reports/phase3", exist_ok=True)

results.to_csv(
    "reports/phase3/confidence_intervals.csv"
)
