# Human benchmark

Ten of 33 de-identified sessions in Andreoni et al. (2020) cover our four lottery treatments. [When Fair Isn’t Fair](https://doi.org/10.1086/705549) · [Journal archive](https://www.journals.uchicago.edu/doi/suppl/10.1086/705549/suppl_file/2016200data.zip) · [Session CSVs](raw/code%20and%20data%20files/data/de-identified/)

The [data guide](data_guide.md) covers choices, revisions, and demographics. The [processed data](processed/players.jsonl) contain one record per participant.

To rebuild the processed data from the repo root, run `uv run python -m human_benchmark.process_sessions`.
