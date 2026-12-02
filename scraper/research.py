"""Helpers for the scheduled Claude research task (see RESEARCH.md).

    python -m scraper.research list [N]          # print up to N companies still waiting for research (JSON)
    python -m scraper.research check results.json  # only validate a results file (used by the research task)
    python -m scraper.research add results.json    # validate researched records and store them in data/agent_cache.json
    python -m scraper.research ingest             # add every file in research/inbox/, then delete them (GitHub job)
    python -m scraper.research new                # add new employers from $NEW_EMPLOYERS (JSON list, GitHub job input)
"""
import json
import sys

from . import agent, config, excel
from .build import SHARED_DOMAINS, apply_research, blank, company_key, domain, same_company


FILL_COLUMNS = ["c_url", "adress", "postal_code", "g_stack", "size", "kp_url", "li_url"]
TARGET_PER_CITY = 30


def pending(limit=25):
    """Work list for the research task: employers to research (task "research"), then researched
    employers with empty columns (task "fill"), newest cities first."""
    cache = agent.load_cache()
    rows, verify, fill = [], [], []
    order = {city: i for i, city in enumerate(reversed(config.JOB_CITIES))}   # newest cities first
    german = {config.CITIES[c][0] for c in config.JOB_CITIES}   # the European cities have their own research runs
    for sheet, df in excel.read_city_sheets().items():
        if sheet not in german:
            continue
        for _, r in df.iterrows():
            key = f"{company_key(r['c_name'])}|{r['city']}"
            if r["agent_check"] == "pending":
                if key in cache:
                    continue
                rows.append({
                    "task": "research", "key": key, "c_name": r["c_name"], "city": r["city"],
                    "address_from_job_ad": None if blank(r["adress"]) else f"{r['adress']}, {r['postal_code'] or ''}".strip(", "),
                    "open_jobs": int(r["open_jobs"] or 0),
                    "job_titles": None if blank(r["job_titles"]) else r["job_titles"],
                    "job_links": None if blank(r["job_links"]) else r["job_links"],
                })
            elif (str(r["agent_check"]).startswith("done") and "general knowledge" in str(r.get("agent_notes"))
                  and str(r.get("source")) == "research"):
                verify.append({"task": "verify", "key": key, "c_name": r["c_name"], "city": r["city"],
                               **{c: (None if blank(r.get(c)) else r.get(c))
                                  for c in ("c_url", "adress", "postal_code", "sector", "g_role", "g_stack", "size", "kp_url", "li_url")},
                               "_order": order.get(r["city"], 99)})
            elif str(r["agent_check"]).startswith("done") and "low" not in str(r["agent_check"]):
                missing = [c for c in FILL_COLUMNS if blank(r.get(c))]
                if missing:
                    fill.append({"task": "fill", "key": key, "c_name": r["c_name"], "city": r["city"],
                                 "c_url": None if blank(r["c_url"]) else r["c_url"], "missing": missing,
                                 "_order": (order.get(r["city"], 99), -len(missing))})
    rows.sort(key=lambda x: -x["open_jobs"])
    fill.sort(key=lambda x: x.pop("_order"))
    verify.sort(key=lambda x: x.pop("_order"))
    return (rows + verify + fill)[:limit]


def targets():
    """Cities with fewer than TARGET_PER_CITY employers -> how many more to find."""
    out = {}
    for sheet, df in excel.read_city_sheets().items():
        city = next((c for c, (sh, _, _) in config.CITIES.items() if sh == sheet), None)
        if city in config.JOB_CITIES and len(df) < TARGET_PER_CITY:
            out[city] = TARGET_PER_CITY - len(df)
    return out


def validate(rec):
    """Return a list of problems with one research record (empty list = OK)."""
    problems = []
    required = (("key", "c_name", "city") if rec.get("task") == "fill"
                else ("c_name", "city", "new_name") if rec.get("task") == "rename"
                else ("key", "c_name", "city", "confidence") if rec.get("task") == "verify"
                else ("key", "c_name", "city", "eng", "de", "confidence")
                if config.CITY_COUNTRY.get(rec.get("city")) == "Germany"
                else ("key", "c_name", "city", "eng", "confidence"))   # outside Germany: desc_local instead of de
    for f in required:
        if blank(rec.get(f)):
            problems.append(f"missing {f}")
    allowed = {"size": config.SIZES, "g_role": config.G_ROLES, "confidence": ["high", "medium", "low"]}
    for f, values in allowed.items():
        if not blank(rec.get(f)) and rec[f] not in values:
            problems.append(f"{f}={rec[f]!r} not in {values}")
    if not blank(rec.get("sprach")) and any(p not in config.LANG_CODES for p in str(rec["sprach"]).split("/")):
        problems.append(f"sprach={rec['sprach']!r}: use codes from {config.LANG_CODES} joined with '/'")
    for f in ("rate", "kununu_rate"):
        if not blank(rec.get(f)):
            try:
                if not 1 <= float(str(rec[f]).replace(",", ".")) <= 5:
                    problems.append(f"{f} must be 1-5")
            except ValueError:
                problems.append(f"{f} must be a number")
    for f in ("c_url", "kp_url", "kununu_url", "li_url", "rate_url"):
        v = rec.get(f)
        if not blank(v) and not str(v).startswith("http"):
            problems.append(f"{f} must be a full URL")
    if not blank(rec.get("kp_url")) and "linkedin." in str(rec["kp_url"]):
        problems.append("kp_url must be the company's own careers page, not LinkedIn")
    if (not blank(rec.get("postal_code")) and config.CITY_COUNTRY.get(rec.get("city"), "Germany") == "Germany"
            and not str(rec["postal_code"]).isdigit()):
        problems.append("postal_code must be digits only")
    return problems


INBOX = config.ROOT / "research" / "inbox"


def check(path):
    records = json.loads(open(path, encoding="utf-8").read())
    records = [records] if isinstance(records, dict) else records
    bad = 0
    for rec in records:
        problems = validate(rec)
        if problems:
            bad += 1
            print(f"PROBLEM {rec.get('c_name')}: {'; '.join(problems)}")
    print(f"{len(records) - bad} records OK, {bad} with problems")
    return bad == 0


def ingest():
    """Move research results handed off through the repo into the cache, then delete the files."""
    files = sorted(INBOX.glob("*.json")) if INBOX.exists() else []
    for f in files:
        print(f"[research] ingesting {f.name}")
        records = json.loads(f.read_text(encoding="utf-8"))
        records = [records] if isinstance(records, dict) else records
        direct = [r for r in records if r.get("task") in ("fill", "new", "verify", "rename")]
        cached = [r for r in records if r.get("task") not in ("fill", "new", "verify", "rename")]
        if cached:
            tmp = f.with_suffix(".research.tmp")
            tmp.write_text(json.dumps(cached, ensure_ascii=False), encoding="utf-8")
            add(tmp)
            tmp.unlink()
        if direct:
            add_new_employers(direct)
        f.unlink()
    return len(files)


def match_existing_overwrite(frames, sheet, rec):
    """task "verify": correct a row that was filled from general knowledge. Values the research
    confirmed or corrected overwrite the row; null means "could not verify" and leaves it as is."""
    if sheet is None:
        return False
    df = frames[sheet]
    key = company_key(rec["c_name"])
    hit = next((i for i in df.index if same_company(company_key(df.at[i, "c_name"]), key)), None)
    if hit is None:
        return False
    for col in ("c_url", "adress", "postal_code", "sector", "g_role", "g_stack", "size", "kp_url", "kununu_url", "kununu_rate", "li_url", "eng", "de", "sprach"):
        if not blank(rec.get(col)) and rec[col] != df.at[hit, col]:
            df.at[hit, col] = rec[col]
            if col == "adress":
                df.at[hit, "lat"], df.at[hit, "lon"] = None, None
    df.at[hit, "agent_check"] = f"done ({rec.get('confidence', '?')})"
    df.at[hit, "agent_notes"] = rec.get("notes") or "Verified on official pages."
    frames[sheet] = df
    return True


def add_new_employers(records):
    """Add employers found by research (not from a job ad) as new rows; existing ones only get empty cells filled."""
    from datetime import date
    import pandas as pd
    frames = excel.read_city_sheets()
    sheet_of = {city: sheet for city, (sheet, _, _) in config.CITIES.items()}
    added = filled = skipped = 0
    for rec in records:
        rec.setdefault("key", f"{company_key(rec.get('c_name'))}|{rec.get('city')}")
        to_research = bool(rec.pop("pending", False))      # only name + city known: the research task fills the rest
        problems = [] if to_research and rec.get("c_name") else validate(rec)
        task = rec.pop("task", None)
        is_fill = task == "fill"
        if task == "rename":                          # fix a typo in a name: {"task": "rename", "c_name": old, "city", "new_name"}
            df = frames.get(sheet_of.get(rec.get("city")))
            hit = None if df is None else next((i for i in df.index if str(df.at[i, "c_name"]).strip() == rec["c_name"].strip()), None)
            if hit is None:
                skipped += 1
                print(f"SKIPPED rename {rec.get('c_name')}: not found in {rec.get('city')}")
            else:
                df.at[hit, "c_name"] = rec["new_name"].strip()
                filled += 1
            continue
        if task == "verify" and match_existing_overwrite(frames, sheet_of.get(rec.get("city")), rec):
            filled += 1
            continue
        rec.pop("missing", None)
        sheet = sheet_of.get(rec.get("city"))
        if problems or sheet is None:
            skipped += 1
            print(f"SKIPPED {rec.get('c_name')}: {'; '.join(problems) or 'unknown city'}")
            continue
        df = frames[sheet]
        key, dom = company_key(rec["c_name"]), domain(rec.get("c_url"))
        def same(i):
            other = domain(df.at[i, "c_url"])
            if dom and other and dom != other:          # different websites: different employers (TU Graz vs Uni Graz)
                return False
            return (same_company(company_key(df.at[i, "c_name"]), key)
                    or bool(dom and other == dom and dom not in SHARED_DOMAINS))
        match = next((i for i in df.index if same(i)), None)
        if match is None:
            max_id = pd.to_numeric(df["id"], errors="coerce").max()
            row = {c: None for c in df.columns}
            row.update(id=(0 if pd.isna(max_id) else int(max_id)) + 1, c_name=rec["c_name"], city=rec["city"],
                       open_jobs=0, first_seen=date.today().isoformat(), source="research")
            df.loc[len(df)] = row
            match = len(df) - 1
            added += 1
        else:
            filled += 1
            if to_research:
                continue                                    # already in the workbook
        if to_research:
            df.at[match, "agent_check"] = "pending"
            df.at[match, "agent_notes"] = rec.get("notes")
            frames[sheet] = df
            continue
        if rec.get("adress") and not blank(df.at[match, "adress"]) and df.at[match, "source"] != "research":
            rec = {k: v for k, v in rec.items() if k not in ("adress", "postal_code")}   # keep known address
        if is_fill and not blank(df.at[match, "adress"]):
            rec = {k: v for k, v in rec.items() if k not in ("adress", "postal_code")}   # gap filling never moves an office
        before = (df.at[match, "agent_check"], df.at[match, "agent_notes"])
        apply_research(df, match, {k: v for k, v in rec.items() if not (is_fill and k == "c_name")})
        if is_fill:                                   # keep the original verdict, add the new note
            df.at[match, "agent_check"] = before[0]
            df.at[match, "agent_notes"] = " ".join(str(x) for x in (before[1], rec.get("notes")) if not blank(x)) or None
        frames[sheet] = df
    excel.write_city_sheets(frames)
    print(f"[research] {added} new employers added, {filled} existing ones filled, {skipped} skipped")
    return skipped == 0


def add(path):
    records = json.loads(open(path, encoding="utf-8").read())
    if isinstance(records, dict):
        records = [records]
    cache = agent.load_cache()
    ok, bad = 0, 0
    for rec in records:
        problems = validate(rec)
        if problems:
            bad += 1
            print(f"SKIPPED {rec.get('c_name')}: {'; '.join(problems)}")
            continue
        if not blank(rec.get("kununu_rate")):
            rec["kununu_rate"] = float(str(rec["kununu_rate"]).replace(",", "."))
        cache[rec.pop("key")] = rec
        ok += 1
    agent.save_cache(cache)
    print(f"stored {ok} records, skipped {bad}")
    return bad == 0


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "list"
    if cmd == "list":
        print(json.dumps(pending(int(sys.argv[2]) if len(sys.argv) > 2 else 25), ensure_ascii=False, indent=1))
    elif cmd == "names":      # names already in each city, so research doesn't add duplicates
        out = {}
        for sheet, df in excel.read_city_sheets().items():
            city = next((c for c, (sh, _, _) in config.CITIES.items() if sh == sheet), sheet)
            out[city] = sorted(str(n) for n in df["c_name"].dropna())
        print(json.dumps(out, ensure_ascii=False, indent=1))
    elif cmd == "targets":
        print(json.dumps(targets(), ensure_ascii=False, indent=1))
    elif cmd == "check":
        sys.exit(0 if check(sys.argv[2]) else 1)
    elif cmd == "add":
        sys.exit(0 if add(sys.argv[2]) else 1)
    elif cmd == "new":
        import os
        spec = os.environ.get("NEW_EMPLOYERS", "").strip()
        sys.exit(0 if not spec or add_new_employers(json.loads(spec)) else 1)
    elif cmd == "ingest":
        print(f"{ingest()} file(s) ingested")
    else:
        sys.exit(__doc__)
