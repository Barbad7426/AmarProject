# Sleep duration and systolic blood pressure in U.S. adults

Statistics and Its Applications, Fall 1405 · Path A · NHANES August 2021–August 2023

How does systolic blood pressure (SBP) vary with sleep duration among U.S. adults aged 20 or older? The analytic sample includes 5,726 examined participants. See the [project card](PROJECT_CARD.md) for variable definitions and study limitations.

## Reports and code

| Phase | Report | Scripts in `src/` | Results |
|---|---|---|---|
| 1 | [Data and descriptive statistics](reports/phase1.pdf) | 01–06 | [Tables](reports/phase1/) and [figures](figures/) |
| 2 | [Probability and distributions](reports/phase2.pdf) | 07–09 | [Tables](reports/phase2/) and [figures](figures/phase2/) |
| 3 | [Estimation and inference](reports/phase3.pdf) | 10–17 | [Tables](reports/phase3/) and [figures](figures/phase3/) |

## Reproduce the analysis

Run the following commands from the repository root in a macOS or Linux shell. If the project environment already exists, activate it and skip creation.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Follow the [data instructions](data/README.md) to place the four public XPT files in `data/raw/`. Then run the scripts in numerical order. This regenerates the intermediate datasets, CSV tables and plots. The PDF reports are separate written documents.

```bash
mkdir -p reports/phase1 reports/phase2 reports/phase3 figures/phase2 figures/phase3
for script in src/[0-9][0-9]_*.py; do
  echo "$script"
  MPLBACKEND=Agg python "$script" || break
done
```

The noninteractive plotting backend saves figures without opening windows. To inspect an individual plot interactively, run its script without the backend setting. Script 04 selects participants and script 05 adds the categorical variables used in later analyses.

The analysis was checked with Python 3.12.16, pandas 2.2.3, NumPy 2.3.5, SciPy 1.17.0, Matplotlib 3.10.8 and seaborn 0.13.2. The requirements file lists the dependencies without version pins. Rendering and rounding can vary across environments.

## Phase 3

The primary comparison uses short sleep (under 7 hours) versus normal sleep (7 to 9 hours, inclusive). The secondary comparison uses short sleep versus all participants with at least 7 hours of sleep. Its outcome is the proportion with measured SBP of at least 130 mmHg.

| Script | Analysis | Main output |
|---|---|---|
| `10_estimation.py` | Means and proportions with and without examination weights | Terminal output |
| `11_sampling.py` | Sampling distribution of the weighted mean, 5,000 replicates | [Histogram](figures/phase3/sampling_distribution.png) |
| `12_confidence_intervals.py` | Taylor linearization for the mean and proportion | [Intervals](reports/phase3/confidence_intervals.csv) |
| `13_group_comparison.py` | Short and normal sleep groups | [Mean difference](reports/phase3/group_comparison.csv) |
| `14_hypothesis_tests.py` | Two-sided tests of differences in means and proportions | [Test results](reports/phase3/hypothesis_tests.csv) |
| `15_bootstrap.py` | Rescaled PSU bootstrap, 20,000 replicates | [Interval comparison](reports/phase3/bootstrap_comparison.csv) and [distributions](figures/phase3/bootstrap_distributions.png) |
| `16_anova.py` | Classical ANOVA, Welch ANOVA and survey Wald test | [Group summaries](reports/phase3/anova_group_summary.csv), [tests](reports/phase3/anova_results.csv), [Q–Q plots](figures/phase3/anova_qqplots.png) and [boxplot](figures/phase3/anova_boxplot.png) |
| `17_effect_size.py` | Eta squared and Bonferroni comparisons | [Effect sizes](reports/phase3/effect_sizes.csv), [pairwise results](reports/phase3/pairwise_comparisons.csv) and [interval plot](figures/phase3/pairwise_comparisons.png) |

Population estimates use `WTMEC2YR`. Variance calculations use 15 strata (`SDMVSTRA`) with two primary sampling units (`SDMVPSU`) per stratum, giving 15 design degrees of freedom. Scripts 11 and 15 each use random seed 1405. These calculations are specific to this survey cycle and its paired PSU structure.

The weighted short-minus-normal difference in mean SBP was 1.50 mmHg (95% CI −0.36 to 3.35). The design-based test across all three groups gave p = 0.156. The study is cross-sectional and the comparisons do not adjust for age, sex or BMI.

The [editable Phase 3 report](reports/phase3.html) uses relative links to the figures. Keep the directory structure intact. To export it again, use WeasyPrint 70 with Noto Naskh Arabic, Noto Sans Arabic and Liberation fonts installed, then run `weasyprint reports/phase3.html reports/phase3.pdf`. This step is optional.
