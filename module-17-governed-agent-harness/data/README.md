# data/

`minerals.json` is generated from Module 9's `minerals_data.py` (the `MINERALS` list) by:

    python export_minerals.py                  # finds data/minerals_data.py or ./minerals_data.py
    python export_minerals.py path\to\minerals_data.py

Each record keeps its `data_source` tag (`MCS2025` or `estimate`). The export refuses to write if
producing-country shares do not sum to 1, a symbol repeats, or a required key is missing.

## Concentration metric

The tools report `hhi_excluding_other`: the Herfindahl-Hirschman index over named producing
countries only, 0 to 10,000. The "Other" bucket is left out (treated as fragmented), so the value
is a lower bound. Check it against Module 9's own HHI before quoting the two side by side.

## Read the data honestly

- `estimate` records were not re-verified against USGS MCS 2025; the tools pass that caveat on.
- Neodymium and dysprosium share one figure: REE aggregate mine production, not element-specific.

Anything else in this folder is readable by the `read_note` tool (the sandbox root);
secret-bearing files (`.env`, keys, certificates) are always blocked.
The unit tests build their own small fixture from a few of these records.