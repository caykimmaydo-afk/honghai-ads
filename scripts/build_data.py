"""Lấy số liệu Meta Ads + sheet khách hàng, mã hoá theo quyền, ghi vào site/data/.

Secrets (GitHub > Settings > Secrets and variables > Actions):
  META_TOKEN     mã truy cập Meta, quyền ads_read (thêm ads_management nếu muốn bật/tắt camp từ web)
  WEB_PASSWORD   mật khẩu chủ trang (đăng nhập: để trống tên hoặc gõ admin)
  DATA_KEY       chuỗi ngẫu nhiên dài, KHÔNG BAO GIỜ đổi (đổi = mọi người xem phải duyệt lại)
  SHEET_API_URL  link Ứng dụng web Apps Script của Sheet khách hàng (templates/apps-script.gs)
  SHEET_API_KEY  chuỗi KEY đặt trong Apps Script
  LEADS_CSV_URL  (cách cũ, tuỳ chọn) link CSV công bố của Sheet
  PLAN_JSON      nội dung config/plan.json (ngân sách) – để trong Secrets cho người ngoài không đọc được
  VIDEOS_JSON    nội dung config/videos.json (danh mục + nhận xét video)
Variables (tuỳ chọn): META_ACCOUNT_IDS = act_1,act_2 ; DAYS = 120
"""
import csv, io, json, os, re, sys, datetime as dt, urllib.parse, urllib.request
from crypto_util import part_key, seal_json, owner_entry, b64

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "site", "data")
API = "https://graph.facebook.com/v21.0"
VN = dt.timezone(dt.timedelta(hours=7))
FIELDS = ",".join([
    "date_start", "campaign_id", "campaign_name", "ad_id", "ad_name", "spend", "impressions", "reach",
    "clicks", "inline_link_clicks", "actions", "video_p25_watched_actions", "video_p50_watched_actions",
    "video_p75_watched_actions", "video_p100_watched_actions", "video_thruplay_watched_actions",
    "video_avg_time_watched_actions",
])
MSG = {"onsite_conversion.messaging_conversation_started_7d"}
LEAD = {"lead", "onsite_conversion.lead_grouped", "offsite_conversion.fb_pixel_lead"}


# ---------------- Meta ----------------
def get(url):
    with urllib.request.urlopen(url, timeout=120) as r:
        return json.loads(r.read().decode())


def paged(path, params, token):
    out, url = [], f"{API}/{path}?" + urllib.parse.urlencode({**params, "access_token": token})
    while url:
        j = get(url)
        out += j.get("data", [])
        url = j.get("paging", {}).get("next")
    return out


def asum(lst, types):
    return sum(float(a["value"]) for a in (lst or []) if a.get("action_type") in types)


def first(lst):
    return float(lst[0]["value"]) if lst else 0.0


def video_code(*names):
    """Mã video từ tên QC hoặc tên camp: 'V06 | ...' hoặc 'HH_V1_MESS_...' -> V06 / V1."""
    for name in names:
        m = re.match(r"\s*([VM]\d{2})\b", name or "", re.I) or re.search(r"(?:^|[_\s|])(V\d{1,2})(?=[_\s|]|$)", name or "", re.I)
        if m:
            return m.group(1).upper()
    return "KHAC"


def fetch_account(acc, token, days):
    since = (dt.date.today() - dt.timedelta(days=days)).isoformat()
    camps = paged(f"{acc}/campaigns", {"fields": "id,name,status,effective_status,objective,daily_budget,lifetime_budget,start_time,stop_time", "limit": 200}, token)
    adsets = paged(f"{acc}/adsets", {"fields": "campaign_id,promoted_object", "limit": 500}, token)
    page_of = {}
    for s in adsets:
        pid = (s.get("promoted_object") or {}).get("page_id")
        if pid:
            page_of.setdefault(s["campaign_id"], pid)
    rows = []
    for r in paged(f"{acc}/insights", {"level": "ad", "time_increment": 1, "fields": FIELDS, "limit": 500,
                                       "time_range": json.dumps({"since": since, "until": dt.date.today().isoformat()})}, token):
        a = r.get("actions")
        rows.append({
            "d": r["date_start"], "cid": r.get("campaign_id"), "ad": r.get("ad_name", ""), "vid": video_code(r.get("ad_name"), r.get("campaign_name")),
            "spend": round(float(r.get("spend", 0))), "imp": int(r.get("impressions", 0)), "reach": int(r.get("reach", 0)),
            "clk": int(r.get("inline_link_clicks", 0) or 0), "msg": int(asum(a, MSG)), "lead": int(asum(a, LEAD)),
            "eng": int(asum(a, {"post_engagement"})), "v3s": int(asum(a, {"video_view"})),
            "p25": int(first(r.get("video_p25_watched_actions"))), "p50": int(first(r.get("video_p50_watched_actions"))),
            "p75": int(first(r.get("video_p75_watched_actions"))), "p100": int(first(r.get("video_p100_watched_actions"))),
            "thru": int(first(r.get("video_thruplay_watched_actions"))),
            "avgt": round(first(r.get("video_avg_time_watched_actions")), 1),
        })
    last = {}
    for x in rows:
        if x["spend"] > 0 and x["d"] > last.get(x["cid"], ""):
            last[x["cid"]] = x["d"]
    cs = [{"id": c["id"], "name": c["name"], "status": c.get("effective_status") or c.get("status"),
           "objective": c.get("objective", ""), "budget": int(c.get("daily_budget") or 0),
           "lifetime": int(c.get("lifetime_budget") or 0), "start": (c.get("start_time") or "")[:10],
           "page": page_of.get(c["id"], ""), "last": last.get(c["id"], "")} for c in camps]
    return cs, rows, set(page_of.values())


def fetch_meta(token, days):
    ids = [x.strip() for x in os.environ.get("META_ACCOUNT_IDS", "").split(",") if x.strip()]
    accs = paged("me/adaccounts", {"fields": "id,name,currency,business{id,name}", "limit": 100}, token)
    if ids:
        accs = [a for a in accs if a["id"] in ids]
    index = {"bms": {}, "accounts": [], "pages": {}}
    data = {}
    for a in accs:
        bm = a.get("business") or {"id": "none", "name": "Tài khoản cá nhân"}
        index["bms"][bm["id"]] = bm["name"]
        index["accounts"].append({"id": a["id"], "name": a["name"], "bm": bm["id"], "cur": a.get("currency", "VND")})
        camps, rows, pages = fetch_account(a["id"], token, days)
        data[a["id"]] = {"camps": camps, "rows": rows}
        for p in pages:
            if p not in index["pages"]:
                try:
                    index["pages"][p] = get(f"{API}/{p}?fields=name&access_token={token}").get("name", p)
                except Exception:
                    index["pages"][p] = p
    return index, data


# ---------------- Sheet khách hàng ----------------
COLS = {"id": ["id"], "date": ["ngày nhận", "ngay nhan", "ngày"], "name": ["tên khách", "ten khach", "tên"], "phone": ["sđt", "sdt", "số điện thoại"],
        "vid": ["mã video", "ma video"], "type": ["loại khách", "loai khach"], "pain": ["vấn đề khách", "van de khach", "vấn đề"],
        "status": ["trạng thái", "trang thai"], "revenue": ["doanh thu"], "reason": ["lý do rớt", "ly do rot"],
        "region": ["khu vực", "khu vuc", "tỉnh"], "note": ["ghi chú", "ghi chu"]}


def pdate(s):
    for f in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y", "%d/%m/%y"):
        try:
            return dt.datetime.strptime(s.strip(), f).date().isoformat()
        except ValueError:
            pass
    return s.strip()


def fetch_leads(url, api=None, key=None):
    if api and key:
        j = get(api + ("&" if "?" in api else "?") + urllib.parse.urlencode({"key": key}))
        if "error" in j:
            sys.exit("Apps Script báo lỗi: " + j["error"])
        rd = j["rows"]
        names = list(rd[0].keys()) if rd else []
    elif url:
        with urllib.request.urlopen(url, timeout=60) as r:
            rd = list(csv.DictReader(io.StringIO(r.read().decode("utf-8-sig"))))
        names = list(rd[0].keys()) if rd else []
    else:
        return []
    hdr = {h.strip().lower(): h for h in names}
    col = {k: next((hdr[a] for a in alts if a in hdr), None) for k, alts in COLS.items()}
    out = []
    for row in rd:
        g = lambda k: (row.get(col[k]) or "").strip() if col[k] else ""
        if not g("phone") and not g("name"):
            continue
        rev = re.sub(r"[^\d]", "", g("revenue"))
        out.append({"id": g("id"), "date": pdate(g("date")), "name": g("name"), "phone": g("phone"), "vid": (g("vid") or "KHAC").upper(),
                    "type": g("type") or "Chưa rõ", "pain": g("pain") or "Chưa hỏi", "status": g("status") or "Mới",
                    "revenue": int(rev) if rev else 0, "reason": g("reason"), "region": g("region"), "note": g("note")})
    return out


# ---------------- Ngân sách tuần (Google Sheet, mẫu "TUẦN : 30/11 - 6/12") ----------------
def _norm(x):
    import unicodedata
    x = unicodedata.normalize("NFD", str(x or "").lower().replace("đ", "d"))
    return re.sub(r"\s+", " ", "".join(c for c in x if unicodedata.category(c) != "Mn")).strip()


def week_monday(title, today=None):
    """'TUẦN : 10/9 - 13/9' -> thứ 2 của tuần chứa ngày đầu. Năm lấy năm gần hôm nay nhất."""
    today = today or dt.date.today()
    m = re.search(r"(\d{1,2})\s*/\s*(\d{1,2})(?:\s*/\s*(\d{2,4}))?", title or "")
    if not m:
        return None
    d, mo, y = int(m.group(1)), int(m.group(2)), m.group(3)
    try:
        if y:
            day = dt.date(int(y) + (2000 if len(y) == 2 else 0), mo, d)
        else:
            day = min((dt.date(yy, mo, d) for yy in (today.year - 1, today.year, today.year + 1)), key=lambda x: abs((x - today).days))
    except ValueError:
        return None
    return day - dt.timedelta(days=day.weekday())


def attach_budget(weeks, camps, rows, today=None):
    """Khớp từng dòng ngân sách với camp trên Meta (ID camp > mã CD10/V06 > tên), tính chi thật từng ngày."""
    by_cid = {}
    for r in rows:
        by_cid.setdefault(r["cid"], {}).setdefault(r["d"], 0)
        by_cid[r["cid"]][r["d"]] += r["spend"]
    vid_cids = {}
    for r in rows:
        vid_cids.setdefault(r["vid"], set()).add(r["cid"])
    out = []
    for w in weeks:
        mon = week_monday(w.get("title"), today)
        if not mon:
            continue
        days = [(mon + dt.timedelta(days=i)).isoformat() for i in range(7)]
        wk = {"title": w["title"], "mon": days[0], "days": days, "rows": [], "actual": [0] * 7,
              "sheet": w.get("sheet"), "actRow": w.get("actRow"), "actCol": w.get("actCol"), "dayCols": w.get("dayCols")}
        seen = set()
        for b in w.get("rows", []):
            code = b.get("code") or (re.match(r"\s*([A-Za-z]{1,3}\d{1,3})\b", b["name"]) or re.search(r"(?:^|_)(V\d{1,2})(?=_|$)", b["name"]) or [None, ""])[1].upper()
            cids = []
            if b.get("id") and any(c["id"] == b["id"] for c in camps):
                cids, how = [b["id"]], "ID camp"
            elif code:
                cids = [c["id"] for c in camps if _norm(c["name"]) == _norm(b["name"])] or \
                       [c["id"] for c in camps if re.search(r"(?:^|[_\s|])" + re.escape(code) + r"(?=[_\s|]|$)", c["name"], re.I)] or sorted(vid_cids.get(code, []))
                how = "mã " + code
            if not cids:
                n = _norm(b["name"])
                cids = [c["id"] for c in camps if n and (n in _norm(c["name"]) or _norm(c["name"]) in n)]
                how = "tên camp"
            act = [sum(by_cid.get(c, {}).get(d, 0) for c in cids) for d in days]
            for c in cids:
                if c not in seen:
                    seen.add(c)
                    wk["actual"] = [x + by_cid.get(c, {}).get(d, 0) for x, d in zip(wk["actual"], days)]
            wk["rows"].append({**{k: b.get(k, "") for k in ("name", "id", "link", "dang", "hinhthuc", "status")}, "code": code,
                               "plan": b.get("days", [0] * 7), "notes": b.get("notes", [""] * 7), "cids": cids,
                               "match": how if cids else "", "actual": act})
        out.append(wk)
    return sorted(out, key=lambda x: x["mon"], reverse=True)


def sync_budget(api, key, index, data):
    """Đọc ngân sách tuần từ Sheet, khớp với Meta, ghi lại dòng THỰC TẾ CHẠY cho các tuần đã bắt đầu."""
    if not (api and key):
        return []
    j = get(api + ("&" if "?" in api else "?") + urllib.parse.urlencode({"key": key, "type": "budget"}))
    if "error" in j:
        print("Không đọc được ngân sách:", j["error"])
        return []
    camps = [c for d in data.values() for c in d["camps"]]
    rows = [r for d in data.values() for r in d["rows"]]
    weeks = attach_budget(j.get("weeks", []), camps, rows)
    today = dt.date.today().isoformat()
    upd = [{"sheet": w["sheet"], "actRow": w["actRow"], "actCol": w["actCol"], "dayCols": w["dayCols"],
            "total": sum(w["actual"]), "days": w["actual"]} for w in weeks if w["mon"] <= today and w.get("actRow")]
    if upd:
        req = urllib.request.Request(api, data=json.dumps({"key": key, "action": "actual", "weeks": upd}).encode(), method="POST")
        try:
            urllib.request.urlopen(req, timeout=60).read()
        except Exception as e:
            print("Không ghi được THỰC TẾ CHẠY:", e)
    return weeks


# ---------------- Ghi file đã mã hoá ----------------
SECRET_CFG = {"videos.json": "VIDEOS_JSON", "plan.json": "PLAN_JSON"}


def cfg(name):
    """Đọc cấu hình. Ngân sách và danh mục video nằm trong GitHub Secrets (repo công khai), máy local thì đọc file."""
    v = os.environ.get(SECRET_CFG.get(name, ""), "").strip()
    if v:
        return json.loads(v)
    p = os.path.join(ROOT, "config", name)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None


def publish(index, data, crm, owner_pw, master: bytes, updated: str, demo=False, fill=None):
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        if f.endswith(".json"):
            os.remove(os.path.join(OUT, f))
    K = lambda n: part_key(master, n)
    index = {**index, "updated": updated, "demo": demo}
    json.dump({"v": 2, **seal_json(K("idx"), index)}, open(f"{OUT}/index.enc.json", "w"))
    for acc, d in data.items():
        json.dump(seal_json(K("acct:" + acc), d), open(f"{OUT}/{acc}.enc.json", "w"))
    json.dump(seal_json(K("crm"), crm), open(f"{OUT}/crm.enc.json", "w"))
    keys = {"idx": b64(K("idx")), "crm": b64(K("crm")), "adm": b64(K("adm")), **{"acct:" + a: b64(K("acct:" + a)) for a in data}}
    owner = owner_entry(owner_pw, {"role": "owner", "name": "Chủ trang", "perm": {"accts": "*", "crm": True, "cmd": True, "fill": bool(fill)}, "keys": keys, "fill": fill})
    viewers = (cfg("viewers.json") or {}).get("viewers", [])
    json.dump({"owner": owner, "viewers": viewers}, open(f"{OUT}/keyring.json", "w"))
    site = cfg("site.json") or {}
    json.dump({"repo": site.get("github_repo", ""), "fb_app_id": site.get("fb_app_id", ""), "updated": updated},
              open(f"{OUT}/site.json", "w"), ensure_ascii=False)


def main():
    token, pw, master = (os.environ.get(k) for k in ("META_TOKEN", "WEB_PASSWORD", "DATA_KEY"))
    if not (token and pw and master):
        sys.exit("Thiếu META_TOKEN, WEB_PASSWORD hoặc DATA_KEY trong Secrets.")
    index, data = fetch_meta(token, int(os.environ.get("DAYS") or 120))
    api, key = os.environ.get("SHEET_API_URL"), os.environ.get("SHEET_API_KEY")
    crm = {"leads": fetch_leads(os.environ.get("LEADS_CSV_URL"), api, key), "videos": cfg("videos.json")["videos"], "plan": cfg("plan.json"),
           "budget": sync_budget(api, key, index, data)}
    now = dt.datetime.now(VN).strftime("%H:%M %d/%m/%Y")
    publish(index, data, crm, pw, master.encode(), now, fill={"url": api, "key": key} if api and key else None)
    print(f"OK {now}: {len(data)} tài khoản, {sum(len(d['rows']) for d in data.values())} dòng, {len(crm['leads'])} khách")


if __name__ == "__main__":
    main()
