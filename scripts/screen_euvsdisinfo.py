"""List EUvsDisinfo debunks worth screening by hand for physical-change claims.

Input: ``euvsdisinfo_base.csv`` from Leite et al. (2024), Zenodo record
10514307 (CC BY 4.0). That file lists debunk IDs, keywords and the URLs of
cited articles; it does not contain the claim texts, which are read on
euvsdisinfo.eu during hand screening.

Output: one row per debunk with a physical-event keyword, for the screening
sheet (protocol section 2). Nothing here decides inclusion.

Usage: python scripts/screen_euvsdisinfo.py path/to/euvsdisinfo_base.csv out.csv
"""

import sys

import pandas as pd

KEYWORDS = (
    "Military", "Chemical weapons/attack", "war crimes", "War crimes", "MH17",
    "Kakhovka dam", "Terrorism", "Nuclear issues", "Military exercise",
    "Lithuanian military", "Syrian War",
)


def main(src: str, out: str) -> None:
    d = pd.read_csv(src)
    deb = d.groupby("debunk_id").agg(
        keywords=("keywords", "first"),
        debunk_date=("debunk_date", "first"),
        n_articles=("article_url", "size"),
        n_disinfo=("class", lambda c: int((c == "disinformation").sum())),
    ).reset_index()
    kw = deb.keywords.fillna("").str.split(",").apply(lambda ks: [k.strip() for k in ks])
    deb["matched"] = kw.apply(lambda ks: ";".join(k for k in ks if k in KEYWORDS))
    deb = deb[deb.matched != ""].copy()
    deb["date"] = pd.to_datetime(deb.debunk_date, format="%d-%m-%Y", errors="coerce")
    deb = deb[deb.date >= "2014-10-03"].sort_values("date")
    # Provisional: the protocol splits by EVENT date, set by hand during screening
    deb["set_provisional"] = (deb.date >= "2025-01-01").map({True: "held_out", False: "dev"})
    # Columns filled in by hand during screening
    for col in ("physical_change", "place", "window", "change_type", "include", "note"):
        deb[col] = ""
    deb.drop(columns=["debunk_date"]).to_csv(out, index=False)
    print(f"{len(deb)} debunks to screen; by set:\n{deb.set_provisional.value_counts().to_string()}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
