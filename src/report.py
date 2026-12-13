"""Markdown report helpers (no extra dependencies)."""
import numpy as np
import pandas as pd


def df_md(df, floatfmt=3, index=False):
    if df is None or len(df) == 0:
        return "_(empty)_"
    d = df.reset_index() if index else df
    cols = list(d.columns)
    lines = ["| " + " | ".join(map(str, cols)) + " |", "|" + "|".join(["---"] * len(cols)) + "|"]
    for _, r in d.iterrows():
        cells = []
        for v in r:
            if isinstance(v, (float, np.floating)):
                if pd.isna(v):
                    cells.append("")
                elif float(v).is_integer() and abs(v) >= 100:
                    cells.append(str(int(v)))
                else:
                    cells.append(f"{v:.{floatfmt}f}")
            else:
                cells.append(str(v))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)
