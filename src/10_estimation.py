import pandas as pd
import numpy as np

df = pd.read_csv("data/processed/analytic.csv")

n = len(df)

sbp = df["SBP"]
w = df["WTMEC2YR"]

# Parameter 1: Mean systolic blood pressure

mean_sbp = sbp.mean()
weighted_mean_sbp = np.average(sbp, weights=w)

# Parameter 2: Proportion of participants with SBP >= 130

B = (sbp >= 130).astype(int)

p = B.mean()
weighted_p = np.average(B, weights=w)

# Results

print("Sample size:", n)

print("\nMean SBP")
print("Unweighted:", round(mean_sbp, 4))
print("Weighted:", round(weighted_mean_sbp, 4))

print("\nProportion of SBP >= 130")
print("Unweighted:", round(p, 4))
print("Weighted:", round(weighted_p, 4))

print("\nTotal sampling weights:", round(w.sum(), 2))
