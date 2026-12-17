# Data

Raw data files are not stored in this repository.

## Source

NHANES August 2021–August 2023, CDC / National Center for Health
Statistics. Public-use files:
https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/

## Files used

| File | Content |
|---|---|
| `DEMO_L.xpt` | Demographics, sampling weights, design variables |
| `BPXO_L.xpt` | Oscillometric blood pressure |
| `BMX_L.xpt` | Body measures |
| `SLQ_L.xpt` | Sleep questionnaire |

Date downloaded: 2026-11-02

## Download the files

Run this block from the repository root if you do not already have the four files.

```bash
mkdir -p data/raw
for f in DEMO_L BPXO_L BMX_L SLQ_L; do
  curl -fL -o "data/raw/$f.xpt" "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/$f.xpt" || break
done
```

## Rebuild the analytic dataset

Use the activated Python environment described in the [main README](../README.md). For a full rebuild, use the loop in that file. To regenerate only the analytic dataset, run the following commands.

```bash
mkdir -p reports/phase1
python src/01_load.py
python src/02_merge.py
python src/03_audit.py
python src/04_population.py
python src/05_descriptive.py
```

The loaders use Latin-1 to read the XPORT files. The four input tables should have 11,933, 7,801, 8,860 and 7,801 rows respectively in the order shown above. The demographic file is the base of a one-to-one left join by `SEQN`.

The analytic cohort includes 5,726 adults aged 20 or older with an examination, at least one systolic reading, complete weekday and weekend sleep information, and BMI. Check [the inclusion counts](../reports/phase1/flow_table.csv). The generated files `data/processed/merged.csv` and `data/processed/analytic.csv` are excluded from version control, as are the raw data.
