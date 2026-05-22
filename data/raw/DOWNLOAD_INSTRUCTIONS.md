# Raw Dataset Download Instructions

## Source

Use Kaggle's public dataset:

- Dataset: **Marketing A/B Testing**
- Author: Favio Vázquez
- Kaggle URL: https://www.kaggle.com/datasets/faviovaz/marketing-ab-testing
- License shown by Kaggle: CC0 / Public Domain

The expected raw file is:

```text
data/raw/marketing_AB.csv
```

## Manual Download

1. Open the Kaggle dataset page.
2. Select **Download**.
3. Unzip the downloaded file if needed.
4. Place `marketing_AB.csv` in this folder:

```text
data/raw/marketing_AB.csv
```

## Kaggle CLI Option

If you use the Kaggle CLI, configure your own credentials outside this repo using Kaggle's official setup flow. Do not commit `kaggle.json` or API tokens.

```bash
kaggle datasets download -d faviovaz/marketing-ab-testing -p data/raw --unzip
```

## Public Mirror Used During Build

For reproducibility in this local build, the raw CSV was also available from this public classroom-data mirror:

```bash
curl -L https://github.com/cbrown-clu/class_data/raw/main/data/marketing_AB.csv -o data/raw/marketing_AB.csv
```

The mirror is used only to avoid storing private Kaggle credentials. The README and methodology cite Kaggle as the dataset source.

## Important Data Limitation

The Kaggle file contains experiment assignment, conversion outcome, ad exposure count, and timing fields. It does **not** contain e-commerce funnel events, revenue, device, channel, region, customer type, or campaign metadata.

Those fields are created by `scripts/prepare_ab_test_project.py` as a deterministic synthetic augmentation layer and are flagged in the processed files with:

```text
augmentation_flag = synthetic_ecommerce_layer_v2
```
