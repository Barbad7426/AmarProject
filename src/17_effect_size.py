import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy import stats

df = pd.read_csv("data/processed/analytic.csv")

# Main variables

y = df["SBP"]
x = df["SLEEP_WEEK"]
w = df["WTMEC2YR"]

keys = [df["SDMVSTRA"], df["SDMVPSU"]]

# Sleep groups

groups = {
    "Short": x < 7,
    "Normal": x.between(7, 9),
    "Long": x > 9
}

# Effect size: eta squared

def eta_squared(weights):

    overall = np.average(
        y,
        weights=weights
    )

    total = (
        weights * (y - overall) ** 2
    ).sum()

    between = 0

    for mask in groups.values():

        wg = weights * mask

        mean = np.average(
            y,
            weights=wg
        )

        between += wg.sum() * (mean - overall) ** 2

    return between / total


# Weighted group estimate

def estimate(values, mask):

    wg = w * mask

    mean = np.average(
        values,
        weights=wg
    )

    lin = (
        wg * (values - mean)
        / wg.sum()
    )

    return mean, lin


# Survey design

counts = df.groupby(
    "SDMVSTRA"
)["SDMVPSU"].nunique()

assert counts.eq(2).all()

dof = int((counts - 1).sum())

alpha = 0.05

# Pairwise comparison function

def compare(values, mask1, mask2, m):

    mean1, lin1 = estimate(values, mask1)

    mean2, lin2 = estimate(values, mask2)

    diff = mean1 - mean2

    totals = (
        (lin1 - lin2)
        .groupby(keys)
        .sum()
        .unstack()
    )

    assert not totals.isna().any().any()

    gaps = totals.iloc[:, 0] - totals.iloc[:, 1]

    se = np.sqrt((gaps ** 2).sum())

    p = 2 * stats.t.sf(
        abs(diff / se),
        dof
    )

    # Bonferroni-adjusted confidence intervals

    margin = stats.t.ppf(
        1 - alpha / (2 * m),
        dof
    ) * se

    return {
        "Difference": diff,
        "SE": se,
        "Lower": diff - margin,
        "Upper": diff + margin,
        "p_raw": p,
        "p_adjusted": min(1.0, m * p)
    }


# Three pairwise comparisons

pairs = [
    ("Short", "Normal"),
    ("Long", "Normal"),
    ("Short", "Long")
]

rows = []

for a, b in pairs:

    result = compare(
        y,
        groups[a],
        groups[b],
        len(pairs)
    )

    result["Comparison"] = f"{a} - {b}"

    rows.append(result)

table = pd.DataFrame(rows).set_index(
    "Comparison"
)

# Difference in proportions
# Expressed in percentage points

high = 100 * (y >= 130).astype(int)

gap = compare(
    high,
    x < 7,
    x >= 7,
    1
)

# Effect size results

effects = pd.DataFrame([{

    "eta2_unweighted": eta_squared(
        pd.Series(1.0, index=df.index)
    ),

    "eta2_weighted": eta_squared(w),

    "B_diff_pp": gap["Difference"],

    "B_lower95_pp": gap["Lower"],

    "B_upper95_pp": gap["Upper"]

}])

# Display results

print("Effect sizes:")

print(
    effects.round(6).to_string(index=False)
)

print("\nPairwise comparisons:")

print(table.round(6).to_string())

# Save tables

effects.to_csv(
    "reports/phase3/effect_sizes.csv",
    index=False
)

table.to_csv(
    "reports/phase3/pairwise_comparisons.csv"
)

# Forest plot

fig, ax = plt.subplots(figsize=(8, 3.5))

ax.errorbar(
    table["Difference"],
    table.index,
    xerr=table["Upper"] - table["Difference"],
    fmt="o",
    capsize=5,
    color="teal"
)

ax.axvline(
    0,
    color="red",
    linestyle="--"
)

ax.invert_yaxis()

ax.set_xlabel(
    "Difference in weighted mean SBP (mmHg)"
)

ax.set_title(
    "Sleep groups: simultaneous 95% Bonferroni intervals"
)

fig.tight_layout()

fig.savefig(
    "figures/phase3/pairwise_comparisons.png",
    dpi=200
)

plt.show()
