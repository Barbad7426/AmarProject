import os
import pandas as pd
import numpy as np
from scipy import stats

df = pd.read_csv("data/processed/analytic.csv")

# Main variables

w = df["WTMEC2YR"]
sbp = df["SBP"]
sleep = df["SLEEP_WEEK"]

# Define sleep groups

short = sleep < 7

normal = (sleep >= 7) & (sleep <= 9)

# Survey design

n_strata = df["SDMVSTRA"].nunique()

n_psu = df.groupby(
    ["SDMVSTRA", "SDMVPSU"]
).ngroups

degrees_freedom = n_psu - n_strata

t_critical = stats.t.ppf(
    0.975,
    degrees_freedom
)

# Weighted group mean

def group_mean(mask):

    group_weights = w * mask

    mean = np.average(
        sbp,
        weights=group_weights
    )

    linearized = (
        group_weights * (sbp - mean)
        / group_weights.sum()
    )

    return mean, linearized


# Survey standard error

def survey_se(linearized):

    totals = linearized.groupby(
        [df["SDMVSTRA"], df["SDMVPSU"]]
    ).sum().unstack()

    assert totals.shape == (15, 2)
    assert not totals.isna().any().any()

    differences = (
        totals.iloc[:, 0]
        - totals.iloc[:, 1]
    )

    variance = np.sum(differences ** 2)

    return np.sqrt(variance)


# Calculate group means

mean_short, lin_short = group_mean(short)

mean_normal, lin_normal = group_mean(normal)

se_short = survey_se(lin_short)

se_normal = survey_se(lin_normal)

# Difference between means

difference = mean_short - mean_normal

lin_difference = lin_short - lin_normal

se_difference = survey_se(lin_difference)

# Confidence interval

margin = t_critical * se_difference

lower = difference - margin

upper = difference + margin

# Display results

print("Short sleep group")
print("Sample size:", short.sum())
print("Weighted mean:", round(mean_short, 4))
print("Standard error:", round(se_short, 4))

print("\nNormal sleep group")
print("Sample size:", normal.sum())
print("Weighted mean:", round(mean_normal, 4))
print("Standard error:", round(se_normal, 4))

print("\nDifference between means")
print("Difference:", round(difference, 4))
print("Standard error:", round(se_difference, 4))
print("Margin of error:", round(margin, 4))

print(
    "95% Confidence interval:",
    round(lower, 4),
    "to",
    round(upper, 4)
)

# Save results

results = pd.DataFrame({
    "Group": [
        "Short",
        "Normal",
        "Short - Normal"
    ],

    "Estimate": [
        mean_short,
        mean_normal,
        difference
    ],

    "SE": [
        se_short,
        se_normal,
        se_difference
    ]
})

results["Lower_95"] = (
    results["Estimate"]
    - t_critical * results["SE"]
)

results["Upper_95"] = (
    results["Estimate"]
    + t_critical * results["SE"]
)

os.makedirs("reports/phase3", exist_ok=True)

results.to_csv(
    "reports/phase3/group_comparison.csv",
    index=False
)
