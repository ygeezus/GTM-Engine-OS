"""Import any public roster / directory export (state licensing boards, association member lists, vendor lists)
into the TAM's source format, so 02_dedupe.py can merge it.

Every source column is kept (prefixed raw_). --map renames the fields dedupe and scoring use:
company_name, address, city, state, zip, phone, domain, company_linkedin, registered (date the firm registered;
its year becomes registered_year, an archive-age clue in 05_score.py).

Known rosters (record new ones in markets/<market>.json -> directories):
  TX TBPELS engineering firms (daily, free): https://tbpedownloads.s3-us-west-2.amazonaws.com/roster_firm.zip
    --map company_name=firm_name,address=firm_address1,city=firm_city,state=firm_state,zip=firm_zip,
          phone=firm_phone,registered=create_date

Usage:
  python3 10_roster_import.py --in firm_roster.csv --out out/<market>/src_tx_tbpels.csv --source tx_tbpels --map ...
"""
from __future__ import annotations

import argparse
import logging
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from tam_lib import read_csv, write_csv  # noqa: E402

log = logging.getLogger("roster_import")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--source", required=True)
    ap.add_argument("--map", required=True, help="ours=theirs,ours=theirs,...")
    a = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    mp = dict(x.split("=", 1) for x in a.map.replace(" ", "").split(",") if "=" in x)
    out = []
    for r in read_csv(a.inp):
        row = {"source": a.source, **{k: (r.get(v) or "").strip() for k, v in mp.items()}}
        m = re.search(r"(19|20)\d{2}", row.get("registered", ""))
        row["registered_year"] = m.group(0) if m else ""
        row.update({f"raw_{k}": v for k, v in r.items()})
        if row.get("company_name"):
            out.append(row)
    write_csv(a.out, out)
    log.info("%d rows -> %s", len(out), a.out)


if __name__ == "__main__":
    main()
