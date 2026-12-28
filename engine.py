"""Transparent screening, not calibrated probability of winning."""
import re
import json
import math
import hashlib

DEFAULT_PROMPTS = ["Post-tensioned slab", "Concrete building", "Thailand — within BCI subscription scope"]
FIELDS = {
    "id": ["project id", "project number", "bci id", "id", "รหัสโครงการ"],
    "name": ["project name", "project", "name", "ชื่อโครงการ"],
    "country": ["country", "ประเทศ"],
    "location": ["location", "province", "city", "address", "ที่ตั้ง", "จังหวัด"],
    "category": ["category", "project category", "sector", "ประเภทโครงการ"],
    "stage": ["stage", "project stage", "status", "สถานะโครงการ"],
    "description": ["description", "project description", "details", "รายละเอียดโครงการ"],
    "structure": ["structure", "structural system", "construction type", "building material"],
    "floors": ["floors", "number of floors", "storeys", "จำนวนชั้น"],
    "area": ["floor area", "gross floor area", "gfa", "พื้นที่อาคาร"],
    "value": ["project value", "value", "estimated value", "มูลค่าโครงการ"],
    "developer": ["developer", "owner", "client", "เจ้าของโครงการ"],
    "contractor": ["contractor", "main contractor", "ผู้รับเหมา"],
    "consultant": ["consultant", "structural engineer", "engineer", "วิศวกร"],
    "architect": ["architect", "สถาปนิก"],
    "url": ["url", "project url", "link"],
}
def clean(v):
    if v is None or (isinstance(v, float) and math.isnan(v)): return ""
    return str(v).strip()[:4000]
def key(v): return re.sub(r"[^\w]+", " ", clean(v).lower()).strip()
def normalize(record, mapping=None):
    aliases = {key(k):v for k,v in record.items()}
    out = {}
    for field, choices in FIELDS.items():
        if mapping and mapping.get(field):
            out[field] = clean(record.get(mapping[field], ""))
        else:
            out[field] = next((clean(aliases[key(c)]) for c in choices if key(c) in aliases and clean(aliases[key(c)])), "")
    if not out["id"]:
        out["id"] = "local-" + hashlib.sha256("|".join([out["name"],out["location"]]).encode()).hexdigest()[:16]
    return out
def scope(p, attested_thailand=False):
    c = key(p["country"])
    if c: return c in {"thailand","th","tha","ประเทศไทย","ไทย"}
    # A user's explicit certification is required when country is absent.
    return bool(attested_thailand)
def dedup(rows):
    out = {}
    for p in rows:
        if not p["name"]: continue
        old = out.get(p["id"], {})
        out[p["id"]] = {k: v or old.get(k, "") for k,v in p.items()}
    return list(out.values())
def has(pattern, s): return bool(re.search(pattern,s,re.I))
def score(p):
    structural = " ".join(p[k] for k in ["description","structure","category","name"])
    stage=p["stage"]
    pt = has(r"post[ -]?tension|โพสต์เทนชั่น|พื้นอัดแรง|พื้นโพส",structural)
    concrete = has(r"reinforced concrete|concrete|คอนกรีต|\brc\b",structural)
    steel = has(r"steel frame|steel structure|โครงสร้างเหล็ก",structural)
    building = has(r"building|condo|hotel|hospital|office|mall|apartment|residential|commercial|school|parking|อาคาร|โรงแรม|โรงพยาบาล|คอนโด|ห้าง",structural)
    low = has(r"single[ -]stor|one[ -]stor|warehouse|คลังสินค้า|สะพาน|bridge|road|ถนน",structural)
    late = has(r"completed|cancelled|canceled|on hold|เสร็จ|ยกเลิก",stage)
    review = has(r"design|planning|concept|pre[ -]?tender|ออกแบบ|วางแผน",stage)
    tender = has(r"tender|bidding|ประมูล",stage)
    construction = has(r"construction|ก่อสร้าง",stage)
    n = re.match(r"^\s*(\d+)(?:\.0+)?\s*$",p["floors"])
    floors = int(n.group(1)) if n else None
    fit = 45 if pt else (32 if concrete and building else 19 if building else 8)
    if steel and not concrete and not pt: fit = min(fit,12)
    if low and not pt: fit = min(fit,12)
    scale = 15 if floors and floors >= 10 else 10 if floors and floors >= 4 else 3 if floors is None else 1
    timing = 25 if review else 21 if tender else 9 if construction else 0 if late else 8
    if late: timing = 0
    contacts = 15 if p["developer"] and (p["contractor"] or p["consultant"]) else 8 if any(p[k] for k in ["developer","contractor","consultant","architect"]) else 0
    reasons = ["PT mentioned" if pt else "PT not confirmed", "Concrete mentioned" if concrete else "Concrete not confirmed", f"Stage: {stage or 'unknown'}", f"Floors: {floors if floors is not None else 'unknown'}"]
    if steel and not concrete and not pt: reasons.append("Steel structure indicated")
    if late: reasons.append("Inactive/late stage")
    blockers = late or (steel and not concrete and not pt)
    base = fit+scale+timing+contacts
    if blockers: base=min(base,39)
    if not pt and not concrete: base=min(base,75)
    return dict(base_score=base, fit=fit, scale=scale, timing=timing, contacts=contacts, evidence="; ".join(reasons), blocked=blockers)
def priority(n): return "High" if n>=75 else "Medium" if n>=50 else "Low"
def merge_ai(p, base, result):
    # AI modifies up to +/- 15 points; project scope and inactive blockers remain hard constraints.
    a=result.get("adjustment")
    if type(a) is not int or not -15<=a<=15: raise ValueError("Invalid adjustment")
    for field in ["reason","next_action","uncertainty"]:
        if not isinstance(result.get(field),str) or not result[field].strip(): raise ValueError("Missing AI explanation")
    total=max(0,min(100,base["base_score"]+a))
    if base["blocked"]: total=min(total,39)
    return dict(score=total, priority=priority(total), ai_status="Reviewed", ai_reason=result["reason"][:1500], next_action=result["next_action"][:1000], uncertainty=result["uncertainty"][:1000])
def baseline_result(p):
    b=score(p); n=b["base_score"]
    return {**p,**b,"score":n,"priority":priority(n),"ai_status":"Not reviewed","ai_reason":"","next_action":"Verify structural system and stage before contact" if not b["blocked"] else "Review exclusion before contact","uncertainty":"Rule-based estimate; no win-probability calibration"}
def ai_input(p, prompts, base):
    # Exclude all contact names and any secrets. Project descriptions may still contain incidental personal data.
    fields=["name","country","location","category","stage","description","structure","floors","area","value"]
    return json.dumps({"project":{k:p[k] for k in fields}, "criteria":prompts,"baseline":{k:base[k] for k in ["base_score","fit","scale","timing","contacts","evidence"]}},ensure_ascii=False)
