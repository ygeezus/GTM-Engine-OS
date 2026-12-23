#!/usr/bin/env python3
"""jev-company-classifier — decide whether each company matches a target type (default:
creative agency, and which type) with TypeSafe Jev. Jev answers narrow questions. Code
makes the verdict.

Flow per company (one Jev request per company, never batched):
  1. Site status rules (code). A parked or for-sale site -> insufficient_data, no call.
     A dead, blocked, thin or redirected site drops the page text. The company data
     still decides (an unreadable site is not evidence against the company).
     No page text and no usable description -> insufficient_data, no call.
  2. One request:
       - per source (company_data, site): is_agency, sells_services_to_clients and
         says_what_customer_gets (evidence presence)
       - shared: wrong_company_or_parked (site only), sells_own_product
       - one contrastive type Choice with `other` and `cannot_tell`
       - one Noul per creative service (multi-service shops)
  3. compose_answers() in code. Each source gets its own gate verdict. The company
     data is primary. The website corroborates. A disagreement is a `conflict` and
     the row also goes to <output>_conflicts.csv. Missing evidence -> review, never
     not_fit. Thresholds come from the target JSON.

Fixes for the 4 bugs in the first version:
  1. Rows without a domain re-ran every time -> jev_runner.row_key().
  2. A missing answer counted as 0.0 -> jev_runner validates every answer by type
     and fails the row. A failed row is never cached.
  3. The wrong-company gate ran after the IN bands -> it is the first rule here.
  4. No 429 retry -> jev_client retries 408/429/5xx/529.

Usage:
  classify.py --input leads.csv --output out.csv --mock --sample 10
  classify.py --input leads.csv --output out.csv --dry-run
  classify.py --input leads.csv --output out.csv --sample 25          # live, needs TYPESAFE_API_KEY
"""
from __future__ import annotations

import argparse
import json
import logging
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import jev_runner as jr  # noqa: E402

log = logging.getLogger("jev")
SKILL = Path(__file__).resolve().parents[1]
DEFAULT_TARGET = SKILL / "targets" / "agency.json"
TYPE_QID = "agency_type"
SERVICE_PREFIX = "offers__"
SOURCES = ("company_data", "site")
DECISIVE = ("agency", "not_agency")


# ── target config ─────────────────────────────────────────────────────────────
def upstream_site_enum(t: dict) -> list[str]:
    """The site_status enum that /company-icp-classifier writes. Empty if not found."""
    path = jr.jc.REPO / t["code_gates"].get("upstream_enum_file", "")
    if not path.is_file():
        return []
    m = re.search(r'"site_status":\s*\{"type":\s*"string",\s*"enum":\s*\[([^\]]*)\]', path.read_text())
    return re.findall(r'"([a-z_]+)"', m.group(1)) if m else []


def load_target(path: Path) -> dict:
    t = json.loads(path.read_text())
    for k in ("name", "version", "thresholds", "source_gates", "shared_gates", "type_question",
              "service_nouls", "state_fields", "code_gates"):
        if k not in t:
            raise SystemExit(f"target {path} is missing '{k}'")
    opts = t["type_question"]["options"]
    for esc in ("other", "cannot_tell"):
        if esc not in opts:
            raise SystemExit(f"target type_question needs the escape option '{esc}'")
    if len(opts) > 240:
        raise SystemExit("type_question has more than 240 options (Jev is reliable up to about 240)")
    for s in t["service_nouls"]["services"]:
        if s not in opts:
            raise SystemExit(f"service '{s}' is not a type_question option")
    th = t["thresholds"]
    if not 0 <= th["no"] < th["hit"] <= 1:
        raise SystemExit("thresholds: need 0 <= no < hit <= 1")
    rules = t["code_gates"]["site_status_rules"]
    bad = [v for v in rules.values() if v not in ("code_gate", "drop_page", "use_page")]
    if bad:
        raise SystemExit(f"site_status_rules: unknown actions {bad}")
    missing = [s for s in upstream_site_enum(t) if s not in rules]
    if missing:
        raise SystemExit(f"site_status_rules has no rule for upstream enum values {missing} (M2 drift check)")
    return t


def fields_ref(src: str, present: set[str]) -> str:
    """Backticked field paths a question may read. company_data = third-party fields only.
    site = the page text and the website profile (N2)."""
    if src == "site":
        refs = (["`page.text`"] if "page_text" in present else []) + (["`page.profile`"] if "page_profile" in present else [])
        return " or ".join(refs) or "`page`"
    if src == "company_data":
        refs = [f"`company.{k}`" for k in ("description", "specialties") if k in present]
        return " or ".join(refs) or "`company`"
    parts = []
    if any(k in present for k in ("description", "specialties")):
        parts.append(fields_ref("company_data", present))
    if "page_text" in present or "page_profile" in present:
        parts.append(fields_ref("site", present))
    return " or ".join(parts) or "`company`"


def _fill(obj, fields: str, company: str):
    if isinstance(obj, str):
        return obj.replace("{fields}", fields).replace("{company}", company)
    if isinstance(obj, dict):
        return {k: _fill(v, fields, company) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_fill(v, fields, company) for v in obj]
    return obj


def build_questions(t: dict, sources: list[str], present: set[str]) -> dict:
    """The question pack for one company. The wording names only the fields that exist
    (m10). Code-only fields (class) are never sent."""
    company = "`company.name`" if "name" in present else "`company.domain`"
    qs: dict = {}
    for src in sources:
        f = fields_ref(src, present)
        for gid, g in t["source_gates"].items():
            if gid.startswith("_"):
                continue
            qs[f"{gid}__{src}"] = {"type": "noul", "instructions": _fill(g["instructions"], f, company),
                                   "criteria": _fill(g["criteria"], f, company)}
    allf = fields_ref("all", present)
    for gid, g in t["shared_gates"].items():
        if g.get("needs") == "page_text" and "page_text" not in present:
            continue
        qs[gid] = {"type": "noul", "instructions": _fill(g["instructions"], allf, company),
                   "criteria": _fill(g["criteria"], allf, company)}
    crit = {opt: {k: v for k, v in o.items() if k in ("what", "not_for", "examples")}
            for opt, o in t["type_question"]["options"].items()}
    qs[TYPE_QID] = {"type": "choice", "instructions": _fill(t["type_question"]["instructions"], allf, company),
                    "criteria": crit}
    sn = t["service_nouls"]
    for s in sn["services"]:
        what = t["type_question"]["options"][s]["what"]
        instr = {k: _fill(v.replace("{what}", what), allf, company) for k, v in sn["instructions_template"].items()}
        qs[SERVICE_PREFIX + s] = {"type": "noul", "instructions": instr, "criteria": sn["criteria"]}
    return qs


def questions_hash(t: dict) -> str:
    return jr.stable_hash({"t": {k: t[k] for k in ("source_gates", "shared_gates", "type_question", "service_nouls")},
                           "version": t["version"]})


# ── state ─────────────────────────────────────────────────────────────────────
def site_status(unit: jr.Unit, t: dict, pages: dict) -> str:
    s = unit.get(t["code_gates"]["site_status_columns"]).lower()
    return s or jr.site_status_from_pages(pages.get(unit.domain))


def build_state(unit: jr.Unit, t: dict, pages: dict, text_cap: int, use_page: bool) -> tuple[dict, dict]:
    """(state, sizes). The site source (page text + website profile) is used only when
    the site-status rule allows it. company holds third-party fields only (N2)."""
    sf = t["state_fields"]
    text, profile = "", {}
    if use_page:
        text = unit.get(sf["page.text"]) or jr.homepage_text(pages.get(unit.domain) or {}, text_cap)
        text = jr.truncate(text, text_cap)
        for k, cap in (("summary", 1500), ("specialties", 500), ("primary_offering", 300)):
            v = jr.truncate(unit.get(sf.get(f"page.profile.{k}", [])), cap)
            if v:
                profile[k] = v
    company = {
        "name": unit.get(sf["company.name"]),
        "domain": unit.domain,
        "industry_label": unit.get(sf["company.industry_label"]),
        "size_band": jr.size_band(unit.get(sf["company.size_band"])),
        "country": unit.get(sf["company.country"]),
        "description": jr.truncate(unit.get(sf["company.description"]), 1500),
        "specialties": jr.truncate(unit.get(sf["company.specialties"]), 500),
    }
    state: dict = {"company": {k: v for k, v in company.items() if v}}
    page = {}
    if text:
        page["text"] = text
    if profile:
        page["profile"] = profile
    if page:
        state["page"] = page
    sizes = {"text": len(text), "cd": len(company["description"]) + len(company["specialties"]),
             "profile": len(profile.get("summary", "")) + len(profile.get("primary_offering", ""))}
    return state, sizes


# ── composition (code only) ───────────────────────────────────────────────────
def _p(answers: dict, qid: str) -> float | None:
    """Noul probability, or None when not asked or not valid. None is never 0.0."""
    a = answers.get(qid)
    if not isinstance(a, dict):
        return None
    v = a.get("noul")
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def source_verdict(ia: float, sv: float, ev: float, hit: float, no: float) -> str:
    """One source's gate verdict: agency | not_agency | unclear | no_evidence."""
    # N3: the evidence test runs first. A text that says nothing is never a "no",
    # even when is_agency is low.
    if ev <= no:
        return "no_evidence"
    if ia >= hit and sv >= hit:
        return "agency"
    if ia <= no:
        return "not_agency"
    if sv <= no and ev >= hit:
        return "not_agency"  # the text says what the customer gets, and it is not client work
    return "unclear"


def combine_sources(cd: str | None, site: str | None) -> tuple[str, str]:
    """(combined gate verdict, source_agreement). target_fit.md rule: company data is
    primary. The website decides only when the company data is not decisive."""
    cd_dec = cd in DECISIVE
    site_dec = site in DECISIVE
    if cd_dec and site_dec:
        return cd, ("both_agree" if cd == site else "conflict")
    if cd_dec:
        return cd, "company_data_only"
    if site_dec:
        return site, "website_only"
    both = [v for v in (cd, site) if v]
    return ("no_evidence" if both and all(v == "no_evidence" for v in both) else "unclear"), "neither"


def compose_answers(answers: dict, t: dict, thresholds: dict | None = None) -> dict:
    """Raw answers -> verdict. First matching rule wins. Pure, so bench.py can re-run it
    with other thresholds and no new Jev calls."""
    th = {**t["thresholds"], **(thresholds or {})}
    hit, no = th["hit"], th["no"]
    opts = t["type_question"]["options"]
    services = t["service_nouls"]["services"]
    gate_ids = [g for g in t["source_gates"] if not g.startswith("_")]

    per: dict[str, dict] = {}
    for src in SOURCES:
        vals = {g: _p(answers, f"{g}__{src}") for g in gate_ids}
        if all(v is None for v in vals.values()):
            continue
        if any(v is None for v in vals.values()):
            return _failed("missing_gate_answer", f"a {src} gate answer is missing")
        v = source_verdict(vals["is_agency"], vals["sells_services_to_clients"], vals["says_what_customer_gets"], hit, no)
        per[src] = {"verdict": v, "gate": min(vals["is_agency"], vals["sells_services_to_clients"]), **vals}
    if not per:
        return _failed("missing_gate_answer", "no gate answers")
    own = _p(answers, "sells_own_product")
    if own is None:
        return _failed("missing_gate_answer", "sells_own_product is missing")
    wrong = _p(answers, "wrong_company_or_parked")
    svc = {s: _p(answers, SERVICE_PREFIX + s) for s in services}
    if any(v is None for v in svc.values()):
        return _failed("missing_service_answer", "a service answer is missing")
    ta = answers.get(TYPE_QID)
    if not isinstance(ta, dict) or ta.get("choice") not in opts:
        return _failed("missing_type_answer", "the type Choice answer is missing or invalid")

    # A site about another company is not evidence (rule 1 runs before any fit rule).
    site_bad = wrong is not None and wrong >= th["wrong_company_hit"]
    cd_v = per.get("company_data", {}).get("verdict")
    site_v = None if site_bad else per.get("site", {}).get("verdict")
    combined, agreement = combine_sources(cd_v, site_v)
    decider = "company_data" if agreement in ("both_agree", "conflict", "company_data_only") else (
        "site" if agreement == "website_only" else "")
    gate = per[decider]["gate"] if decider else max(x["gate"] for x in per.values())

    tchoice = ta["choice"]
    tconf = float(ta.get("confidence") or 0.0)
    tprobs = ta.get("probabilities") or {}
    tclass = (opts.get(tchoice) or {}).get("class", "")
    top2 = sorted(tprobs.items(), key=lambda kv: -float(kv[1] or 0))[:2]
    creative_hits = sorted((s for s, v in svc.items() if v >= hit), key=lambda s: -svc[s])
    creative_max = max(svc.values()) if svc else 0.0
    near = tchoice if tclass == "not_agency" and tconf >= th["type_confidence"] else ""

    def out(verdict: str, label: str, band: str, why: str, agency_type: str = "", near_miss: str = "") -> dict:
        src_txt = ", ".join(f"{s} {d['verdict']} {d['gate']:.2f}" for s, d in per.items())
        return {
            "jev_verdict": verdict, "jev_label": label, "jev_band": band,
            "jev_agency_type": agency_type, "jev_agency_type_confidence": round(tconf, 3),
            "jev_type_choice": tchoice,
            "jev_type_top2": "; ".join(f"{k} {float(v):.2f}" for k, v in top2),
            "jev_services": "; ".join(f"{s} {svc[s]:.2f}" for s in creative_hits),
            "jev_near_miss": near_miss, "jev_agency_gate": round(gate, 3),
            "jev_source_agreement": agreement, "jev_conflict": agreement == "conflict",
            "jev_company_data_verdict": per.get("company_data", {}).get("verdict", "not_asked"),
            "jev_site_verdict": ("ignored_wrong_company" if site_bad and "site" in per
                                 else per.get("site", {}).get("verdict", "not_asked")),
            "jev_reason": (f"{why} | sources: {src_txt} -> {agreement} | own_product {own:.2f}"
                           + (f" | wrong_company {wrong:.2f}" if wrong is not None else "")
                           + f" | type {tchoice} {tconf:.2f} | top creative service {creative_max:.2f}"),
        }

    # Rules 1-2: wrong company or parked page.
    if site_bad:
        if cd_v == "agency":
            return out("review", "review", "wrong_company_site_cd_agency",
                       "site is about another company. Company data says agency")
        return out("not_fit", "wrong_company_or_parked", "wrong_company", "page is parked or about another company",
                   near_miss="wrong_company_or_parked")
    if wrong is not None and no < wrong < th["wrong_company_hit"]:
        return out("review", "review", "wrong_company_uncertain", "page may be about another company")
    # Rule 3: not an agency.
    if combined == "not_agency":
        return out("not_fit", "not_agency", "gate_out", "not a client-services agency", near_miss=near or "not_agency")
    # Rule 4: no source is decisive.
    if combined in ("unclear", "no_evidence"):
        band = "no_evidence" if combined == "no_evidence" else "gate_uncertain"
        return out("review", "review", band, "no source shows enough evidence to decide")
    # combined == agency from here.
    if own >= hit:
        return out("review", "review", "agency_sells_own_product", "agency gate yes, but it also sells its own product")
    # Opt-in per target (composition.type_decides_not_fit_confidence):
    # a confident non-creative or non-agency type with no creative service hit is not_fit, not review.
    tdc = (t.get("composition") or {}).get("type_decides_not_fit_confidence")
    type_decides = bool(tdc) and tconf >= float(tdc) and not creative_hits
    if tclass == "not_agency" and tconf >= th["type_disagree_confidence"]:
        if type_decides:
            return out("not_fit", "not_agency", "type_not_agency", f"gate says agency, type says {tchoice}",
                       near_miss=tchoice)
        return out("review", "review", "gate_type_disagree", f"gate says agency, type says {tchoice}")
    if creative_hits:
        if tclass == "creative" and tconf >= th["type_confidence"]:
            return out("fit", "creative_agency", "creative_typed", "creative agency", agency_type=tchoice)
        if tclass == "non_creative_agency" and tconf >= th["type_confidence"]:
            return out("fit", "creative_agency_multi_service", "creative_multi_service",
                       "multi-service agency with a main creative service", agency_type=tchoice)
        return out("fit", "agency_type_unclear", "creative_type_unclear", "agency, type unclear", agency_type="unclear")
    if type_decides and tclass in ("non_creative_agency", "not_agency"):
        return out("not_fit", "non_creative_agency", "type_non_creative",
                   f"type says {tchoice}, no creative service is a main service",
                   agency_type=tchoice if tclass == "non_creative_agency" else "", near_miss=tchoice)
    if creative_max > no:
        return out("review", "review", "creative_focus_uncertain", "creative service focus in the middle band")
    if tclass == "creative" and tconf >= th["type_confidence"]:
        return out("review", "review", "type_service_disagree", "type says creative, service questions say no")
    return out("not_fit", "non_creative_agency", "no_creative_service", "agency with no creative production",
               agency_type=tchoice if tclass == "non_creative_agency" else "", near_miss="non_creative_agency")


def _failed(band: str, why: str) -> dict:
    return {"jev_verdict": "failed", "jev_label": "", "jev_band": band,
            "jev_reason": f"{why}. The row is retried, never read as no"}


# ── CLI ───────────────────────────────────────────────────────────────────────
OUTPUT_COLS = ["jev_verdict", "jev_label", "jev_band", "jev_agency_type", "jev_agency_type_confidence",
               "jev_type_choice", "jev_type_top2", "jev_services", "jev_near_miss", "jev_agency_gate",
               "jev_source_agreement", "jev_conflict", "jev_company_data_verdict", "jev_site_verdict",
               "jev_reason", "jev_evidence_basis", "jev_site_status"]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    jr.add_common_args(ap)
    ap.add_argument("--target", type=Path, default=DEFAULT_TARGET, help="target JSON (default targets/agency.json)")
    ap.add_argument("--pages-store", type=Path, default=jr.PAGES_STORE,
                    help="read-only scrape store for homepage text when the CSV has no text column")
    args = ap.parse_args()
    jr.setup_logging(args.verbose)

    t = load_target(args.target)
    th = t["thresholds"]
    rules = t["code_gates"]["site_status_rules"]
    qhash = questions_hash(t)
    rows, fields = jr.read_csv(args.input)
    all_units = jr.group_units(rows)
    units = all_units[: args.sample] if args.sample else all_units
    pages = jr.load_pages({u.domain for u in units if u.domain}, args.pages_store)
    log.info("target=%s@%s model=%s companies=%d of %d (rows %d) pages_from_store=%d",
             t["name"], t["version"], args.model, len(units), len(all_units), len(rows), len(pages))

    service_qids = [SERVICE_PREFIX + s for s in t["service_nouls"]["services"]]
    gate_qids = [f"{g}__{s}" for s in SOURCES for g in t["source_gates"] if not g.startswith("_")]
    p_cols = [f"jev_p_{q}" for q in gate_qids + list(t["shared_gates"]) + service_qids]
    ctx: dict[str, dict] = {}
    tag = f"{t['name']}@{t['version']}"

    def prepare(u: jr.Unit) -> jr.Prepared:
        status = site_status(u, t, pages)
        action = rules.get(status, "use_page")
        state, sizes = build_state(u, t, pages, args.text_cap, use_page=action == "use_page")
        has_text = sizes["text"] >= th["min_text_chars"]
        has_profile = sizes["profile"] >= th["min_description_chars"]
        # N11: third-party specialties count toward the description minimum.
        has_desc = sizes["cd"] >= th["min_description_chars"]
        has_site = has_text or has_profile
        basis = ("company_data_and_website" if has_site and has_desc else "website_only" if has_site
                 else "company_data_only" if has_desc else "none")
        ctx[u.key] = {"jev_evidence_basis": basis, "jev_site_status": status}
        base = {**ctx[u.key], "jev_target": tag, "jev_questions_hash": qhash}
        if action == "code_gate":
            return jr.Prepared(code_result={**base, "jev_verdict": "insufficient_data", "jev_label": "parked_site",
                                            "jev_band": "code_parked_site",
                                            "jev_reason": f"site status '{status}' (code gate, no Jev call). "
                                                          "List Hygiene #3 removes it"})
        if basis == "none":
            return jr.Prepared(code_result={**base, "jev_verdict": "insufficient_data", "jev_label": "no_text",
                                            "jev_band": "code_no_text",
                                            "jev_reason": f"no usable page text (site status '{status}') and no "
                                                          "usable description (code gate, no Jev call)"})
        page = state.get("page", {})
        if not has_text:
            page.pop("text", None)
        if not has_profile:
            page.pop("profile", None)
        if not page:
            state.pop("page", None)
        if not has_desc:
            state["company"].pop("description", None)
            state["company"].pop("specialties", None)
        present = (set(state["company"]) | ({"page_text"} if has_text else set())
                   | ({"page_profile"} if has_profile else set()))
        sources = (["company_data"] if has_desc else []) + (["site"] if has_site else [])
        qs = build_questions(t, sources, present)
        return jr.Prepared(state=state, questions=qs, required=list(qs))

    def compose(u: jr.Unit, answers: dict) -> dict:
        res = compose_answers(answers, t)
        probs = {}
        for q in gate_qids + list(t["shared_gates"]) + service_qids:
            v = _p(answers, q)
            probs[f"jev_p_{q}"] = round(v, 4) if v is not None else ""
        return {**ctx.get(u.key, {}), **res, **probs, "jev_target": tag,
                "jev_questions_hash": qhash, "jev_answers_json": json.dumps(answers, separators=(",", ":"))}

    def fail_columns(u: jr.Unit, err: str) -> dict:
        return {**ctx.get(u.key, {}), "jev_verdict": "failed", "jev_label": "", "jev_band": "call_failed",
                "jev_error": err[:300], "jev_target": tag, "jev_questions_hash": qhash}

    skill_cols = OUTPUT_COLS + p_cols + ["jev_target", "jev_questions_hash", "jev_model", "jev_source",
                                         "jev_input_tokens", "jev_error", "jev_answers_json"]
    out_rows = jr.run(args, units=units, prepare=prepare, compose=compose, questions_hash=qhash,
                      fail_columns=fail_columns, total_units=len(all_units), output_columns=skill_cols)
    if out_rows is None:
        return 0
    cols = fields + [c for c in skill_cols if c not in fields]
    jr.write_csv(args.output, cols, out_rows)
    conflicts = [r for r in out_rows if str(r.get("jev_conflict")) == "True"]
    cpath = args.output.with_name(args.output.stem + "_conflicts.csv")
    jr.write_csv(cpath, cols, conflicts)
    per_company: dict[str, dict] = {}
    for r in out_rows:
        per_company.setdefault(jr.row_key(r), r)
    log.info("verdicts (companies): %s", dict(Counter(r.get("jev_verdict") for r in per_company.values())))
    log.info("labels (companies): %s", dict(Counter(r.get("jev_label") for r in per_company.values())))
    log.info("source agreement (companies): %s",
             dict(Counter(r.get("jev_source_agreement", "") for r in per_company.values())))
    log.info("wrote %d rows -> %s (conflicts: %d rows -> %s)", len(out_rows), args.output, len(conflicts), cpath)
    return 1 if any(r.get("jev_verdict") == "failed" for r in per_company.values()) else 0


if __name__ == "__main__":
    raise SystemExit(main())
