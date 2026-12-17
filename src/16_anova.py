import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from scipy import stats

df = pd.read_csv("data/processed/analytic.csv")

# Main variables

sbp = df["SBP"]
sleep = df["SLEEP_WEEK"]
w = df["WTMEC2YR"]

alpha = 0.05

# Sleep groups

short = sleep < 7
normal = (sleep >= 7) & (sleep <= 9)
long = sleep > 9

groups = [
    sbp[short].to_numpy(),
    sbp[normal].to_numpy(),
    sbp[long].to_numpy()
]

labels = ["Short", "Normal", "Long"]

# Descriptive statistics

summary = pd.DataFrame({
    "Group": labels,
    "N": [len(g) for g in groups],
    "Mean": [np.mean(g) for g in groups],
    "SD": [np.std(g, ddof=1) for g in groups],
    "Variance": [np.var(g, ddof=1) for g in groups],
    "Skewness": [
        stats.skew(g, bias=False) for g in groups
    ]
})

print("Group summary:")
print(summary.round(4).to_string(index=False))

# Brown-Forsythe test for equal variances

levene_stat, levene_p = stats.levene(
    *groups,
    center="median"
)

print("\nEquality of variances:")
print("Statistic:", round(levene_stat, 6))
print("p-value:", round(levene_p, 6))

if levene_p < alpha:
    print("Equal variance assumption rejected")
else:
    print("Equal variance assumption not rejected")

# Classical ANOVA - manual calculations

N = len(df)
k = len(groups)

grand_mean = np.mean(sbp)

SSB = sum(
    len(g) * (np.mean(g) - grand_mean) ** 2
    for g in groups
)

SSW = sum(
    np.sum((g - np.mean(g)) ** 2)
    for g in groups
)

SST = SSB + SSW

df_between = k - 1
df_within = N - k

MSB = SSB / df_between
MSW = SSW / df_within

F_manual = MSB / MSW

# Classical ANOVA using SciPy

F_stat, p_value = stats.f_oneway(*groups)

assert np.isclose(F_manual, F_stat)

print("\nClassical ANOVA:")
print("Grand mean:", round(grand_mean, 4))
print("SSB:", round(SSB, 4))
print("SSW:", round(SSW, 4))
print("SST:", round(SST, 4))
print("MSB:", round(MSB, 4))
print("MSW:", round(MSW, 4))
print("F-statistic:", round(F_stat, 6))
print("p-value:", round(p_value, 6))

# Welch ANOVA

sizes = np.array([len(g) for g in groups])

means = np.array([
    np.mean(g) for g in groups
])

variances = np.array([
    np.var(g, ddof=1) for g in groups
])

welch_weights = sizes / variances

welch_mean = np.average(
    means,
    weights=welch_weights
)

correction = np.sum(
    (1 - welch_weights / welch_weights.sum()) ** 2
    / (sizes - 1)
) / (k ** 2 - 1)

welch_F = (
    np.sum(
        welch_weights * (means - welch_mean) ** 2
    )
    / (k - 1)
    / (1 + 2 * (k - 2) * correction)
)

welch_df = 1 / (3 * correction)

welch_p = stats.f.sf(
    welch_F,
    k - 1,
    welch_df
)

print("\nWelch ANOVA:")
print("F-statistic:", round(welch_F, 6))
print("Denominator df:", round(welch_df, 4))
print("p-value:", round(welch_p, 6))

# Survey-adjusted analysis

keys = [df["SDMVSTRA"], df["SDMVPSU"]]

n_strata = df["SDMVSTRA"].nunique()

n_psu = df.groupby(
    ["SDMVSTRA", "SDMVPSU"]
).ngroups

survey_df = n_psu - n_strata


def group_estimate(mask):

    weights = w * mask

    estimate = np.average(
        sbp,
        weights=weights
    )

    linearized = (
        weights * (sbp - estimate)
        / weights.sum()
    )

    return estimate, linearized


def psu_difference(values):

    totals = values.groupby(
        keys
    ).sum().unstack()

    assert totals.shape == (15, 2)
    assert not totals.isna().any().any()

    return (
        totals.iloc[:, 0]
        - totals.iloc[:, 1]
    ).to_numpy()


mean_short, lin_short = group_estimate(short)

mean_normal, lin_normal = group_estimate(normal)

mean_long, lin_long = group_estimate(long)

# Two independent contrasts

contrasts = np.array([
    mean_short - mean_normal,
    mean_long - mean_normal
])

D = np.array([
    psu_difference(lin_short - lin_normal),
    psu_difference(lin_long - lin_normal)
])

covariance = D @ D.T

# Wald F-test

q = len(contrasts)

wald_F = (
    contrasts @ np.linalg.solve(
        covariance,
        contrasts
    )
) / q

wald_p = stats.f.sf(
    wald_F,
    q,
    survey_df
)

print("\nWeighted group means:")
print("Short:", round(mean_short, 4))
print("Normal:", round(mean_normal, 4))
print("Long:", round(mean_long, 4))

print("\nSurvey-adjusted Wald F-test:")
print("F-statistic:", round(wald_F, 6))
print("Numerator df:", q)
print("Denominator df:", survey_df)
print("p-value:", round(wald_p, 6))

if wald_p < alpha:
    print("Reject H0")
else:
    print("Fail to reject H0")

# Save results

os.makedirs("reports/phase3", exist_ok=True)
os.makedirs("figures/phase3", exist_ok=True)

summary["Weighted Mean"] = [
    mean_short,
    mean_normal,
    mean_long
]

summary.to_csv(
    "reports/phase3/anova_group_summary.csv",
    index=False
)

results = pd.DataFrame({
    "Method": [
        "Brown-Forsythe variance test",
        "Classical ANOVA",
        "Welch ANOVA",
        "Survey Wald F-test"
    ],

    "F-statistic": [
        levene_stat,
        F_stat,
        welch_F,
        wald_F
    ],

    "df1": [
        df_between,
        df_between,
        k - 1,
        q
    ],

    "df2": [
        df_within,
        df_within,
        welch_df,
        survey_df
    ],

    "p-value": [
        levene_p,
        p_value,
        welch_p,
        wald_p
    ]
})

results.to_csv(
    "reports/phase3/anova_results.csv",
    index=False
)

# Q-Q plots

fig, axes = plt.subplots(
    1, 3,
    figsize=(15, 5)
)

for ax, group, label in zip(axes, groups, labels):

    residuals = (
        (group - np.mean(group))
        / np.std(group, ddof=1)
    )

    stats.probplot(
        residuals,
        dist="norm",
        plot=ax
    )

    ax.set_title(label + " Sleep")

    ax.set_xlabel("Theoretical Quantiles")

    ax.set_ylabel("Standardized Residuals")

plt.suptitle("Normal Q-Q Plots by Sleep Group")

plt.tight_layout()

plt.savefig(
    "figures/phase3/anova_qqplots.png",
    dpi=200
)

plt.show()

# Boxplot

plt.figure(figsize=(9, 6))

plt.boxplot(groups)

plt.xticks([1, 2, 3], labels)

plt.xlabel("Sleep Group")

plt.ylabel("Systolic Blood Pressure (mmHg)")

plt.title("SBP Distribution by Sleep Group")

plt.tight_layout()

plt.savefig(
    "figures/phase3/anova_boxplot.png",
    dpi=200
)

plt.show()
