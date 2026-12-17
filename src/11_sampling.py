import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

df = pd.read_csv("data/processed/analytic.csv")

rng = np.random.default_rng(1405)

B = 5000

df["weighted_sbp"] = df["SBP"] * df["WTMEC2YR"]

# Group participants by stratum and PSU

psu = df.groupby(["SDMVSTRA", "SDMVPSU"]).agg(
    total_weight=("WTMEC2YR", "sum"),
    total_sbp=("weighted_sbp", "sum")
)

weights = psu["total_weight"].unstack().to_numpy()
sbp_totals = psu["total_sbp"].unstack().to_numpy()

n_strata = weights.shape[0]

weighted_mean = (
    sbp_totals.sum() / weights.sum()
)

# Resampling

sample_means = []

for i in range(B):

    selected = rng.integers(0, 2, size=n_strata)

    rows = np.arange(n_strata)

    selected_weights = 2 * weights[rows, selected]

    selected_sbp = 2 * sbp_totals[rows, selected]

    mean = selected_sbp.sum() / selected_weights.sum()

    sample_means.append(mean)

sample_means = np.array(sample_means)

# Standard error

mean_of_means = np.mean(sample_means)

standard_error = np.std(sample_means, ddof=1)

print("Number of strata:", n_strata)
print("Number of PSUs:", len(psu))
print("Number of repetitions:", B)
print("Original weighted mean:", round(weighted_mean, 4))
print("Mean of sample means:", round(mean_of_means, 4))
print("Standard error:", round(standard_error, 4))

# Plot

os.makedirs("figures/phase3", exist_ok=True)

plt.figure(figsize=(9, 5))

plt.hist(
    sample_means,
    bins=40,
    color="steelblue",
    edgecolor="white"
)

plt.axvline(
    weighted_mean,
    color="red",
    linestyle="--",
    label="Original weighted mean"
)

plt.xlabel("Weighted Mean SBP (mmHg)")
plt.ylabel("Frequency")
plt.title("Sampling Distribution of Weighted Mean SBP")

plt.legend()
plt.tight_layout()

plt.savefig(
    "figures/phase3/sampling_distribution.png",
    dpi=200
)

plt.show()
