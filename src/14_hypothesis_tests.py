import os
import pandas as pd
import numpy as np
from scipy import stats

df = pd.read_csv("data/processed/analytic.csv")

# Main variables

w = df["WTMEC2YR"]
sbp = df["SBP"]
sleep = df["SLEEP_WEEK"]

# Define groups

short = sleep < 7
normal = (sleep >= 7) & (sleep <= 9)
nonshort = sleep >= 7

B = (sbp >= 130).astype(int)

# Significance level

alpha = 0.05

# Survey design

n_strata = df["SDMVSTRA"].nunique()

n_psu = df.groupby(
    ["SDMVSTRA", "SDMVPSU"]
).ngroups

degrees_freedom = n_psu - n_strata

t_critical = stats.t.ppf(
    1 - alpha / 2,
    degrees_freedom
)

# Weighted group estimate

def group_estimate(values, mask):

    group_weights = w * mask

    estimate = np.average(
        values,
        weights=group_weights
    )

    linearized = (
        group_weights * (values - estimate)
        / group_weights.sum()
    )

    return estimate, linearized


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


# Two-sided hypothesis test

def hypothesis_test(values, group1, group2):

    estimate1, lin1 = group_estimate(
        values, group1
    )

    estimate2, lin2 = group_estimate(
        values, group2
    )

    difference = estimate1 - estimate2

    se = survey_se(lin1 - lin2)

    null_difference = 0

    t_stat = (difference - null_difference) / se

    p_value = 2 * stats.t.sf(
        abs(t_stat),
        degrees_freedom
    )

    margin = t_critical * se

    lower = difference - margin
    upper = difference + margin

    if p_value < alpha:
        decision = "Reject H0"
    else:
        decision = "Fail to reject H0"

    return {
        "Group 1 estimate": estimate1,
        "Group 2 estimate": estimate2,
        "Difference": difference,
        "SE": se,
        "t-statistic": t_stat,
        "Degrees of freedom": degrees_freedom,
        "p-value": p_value,
        "Lower 95%": lower,
        "Upper 95%": upper,
        "Decision": decision
    }


# Test 1: Difference in mean SBP
# H0: mean_short - mean_normal = 0
# H1: mean_short - mean_normal != 0

test1 = hypothesis_test(
    sbp,
    short,
    normal
)

# Test 2: Difference in proportions
# H0: p_short - p_nonshort = 0
# H1: p_short - p_nonshort != 0

test2 = hypothesis_test(
    B,
    short,
    nonshort
)

# Display results

print("Significance level:", alpha)

print("Degrees of freedom:", degrees_freedom)

print("Critical t-value:", round(t_critical, 4))

print("\nTest 1: Difference in mean SBP")

for key, value in test1.items():

    if isinstance(value, (float, np.floating)):
        print(key, ":", round(value, 6))
    else:
        print(key, ":", value)

print("\nTest 2: Difference in proportions")

for key, value in test2.items():

    if isinstance(value, (float, np.floating)):
        print(key, ":", round(value, 6))
    else:
        print(key, ":", value)

# Save results

results = pd.DataFrame(
    [test1, test2],
    index=[
        "Mean SBP: Short vs Normal",
        "Proportion: Short vs Nonshort"
    ]
)

os.makedirs("reports/phase3", exist_ok=True)

results.to_csv(
    "reports/phase3/hypothesis_tests.csv"
)
