"""Số liệu MẪU để xem thử (không phải số thật).
Đăng nhập chủ trang: để trống tên, mật khẩu honghai-demo
Người điền mẫu: sale / sale12345 (xem tài khoản Túi bầu + khách hàng, được nhập khách, không ra lệnh)"""
import json, os, random, datetime as dt
from build_data import cfg, publish, OUT, attach_budget
from crypto_util import part_key, pw_key, seal_json, seal, uid_of, b64

random.seed(7)
MASTER = b"demo-master-key-honghai"
A1, A2 = "act_1001", "act_1002"
P1, P2 = "pg_11", "pg_12"
# hook, giữ chân, ctr, tin nhắn/click, tỷ lệ chốt, ngân sách/ngày, ngày bắt đầu
PROFILE = {"V01": (0.34, 0.31, 0.019, 0.10, 0.16, 420000, 1), "V02": (0.27, 0.24, 0.016, 0.08, 0.12, 330000, 1),
           "V03": (0.38, 0.36, 0.011, 0.035, 0.05, 180000, 4), "V04": (0.41, 0.29, 0.014, 0.06, 0.11, 220000, 6),
           "V05": (0.17, 0.18, 0.009, 0.05, 0.06, 160000, 12)}
PAINS = {"V01": ["Túi giòn, rách"] * 5 + ["Cần mẫu thử"] * 3 + ["Chi phí cao"], "V02": ["Chi phí cao"] * 5 + ["Túi giòn, rách"] * 2 + ["Cần mẫu thử"],
         "V03": ["Chọn sai loại túi"] * 5 + ["Chi phí cao"], "V04": ["Úng rễ, nhựa tái chế"] * 5 + ["Túi giòn, rách"] * 2,
         "V05": ["Hàng rẻ kém chất lượng"] * 4 + ["Chi phí cao"] * 2}
TYPES = ["Vườn cao su"] * 5 + ["Trại cây giống"] * 3 + ["Đại lý vật tư"] * 2 + ["Vườn sầu riêng, cà phê"] * 2
REGIONS = ["Bình Phước", "Bình Dương", "Tây Ninh", "Đồng Nai", "Đắk Lắk", "Gia Lai", "Đắk Nông"]
NAMES = ["Anh Tuấn", "Chị Hoa", "Anh Phúc", "Chú Sáu", "Anh Long", "Chị Mai", "Anh Dũng", "Cô Lan", "Anh Hải", "Chị Thảo", "Anh Khoa", "Chú Tư"]
REASONS = ["Chê giá cao", "Đã có mối quen", "Chưa tới mùa ươm", "Không nghe máy", "Mua số lượng quá ít"]
START, TODAY = dt.date(2026, 11, 1), dt.date(2026, 12, 1)
SAMPLE_PLAN = {"muc_tieu": {"gia_moi_sdt": 80000, "ty_le_chot": 0.15, "hook_toi_thieu": 0.25, "giu_chan_toi_thieu": 0.2, "ctr_toi_thieu": 0.01},
               "dot": [{"ten": "Đợt mẫu tháng 11", "tu": "2026-11-01", "den": "2026-11-30", "ngan_sach": 40000000,
                        "dong": [{"ma": m, "viec": "Tin nhắn", "tu": "2026-11-01", "den": "2026-11-30", "ngan_sach_ngay": b, "ngay": 30}
                                 for m, b in (("V01", 450000), ("V02", 330000), ("V03", 180000), ("V04", 220000), ("V05", 160000))]}]}


def row(d, cid, ad, vid, spend, imp, clk, msg=0, lead=0, hook=0.3, hold=0.25):
    v3s = int(imp * hook); thru = int(v3s * hold)
    return {"d": d, "cid": cid, "ad": ad, "vid": vid, "spend": spend, "imp": imp, "reach": int(imp * .78), "clk": clk, "msg": msg,
            "lead": lead, "eng": int(imp * .03), "v3s": v3s, "p25": int(v3s * (.45 + hold)), "p50": int(v3s * (.2 + hold)),
            "p75": int(v3s * hold * .9), "p100": int(thru * .7), "thru": thru, "avgt": round(4 + hook * 12, 1)}


def main():
    # Bản mẫu chỉ dùng V01–V05 (bài đăng công khai) và ngân sách mẫu, không lộ kế hoạch thật
    videos = [{k: x[k] for k in ("ma", "ten", "pha", "goc", "van_de", "uu_dai", "trang_thai")} for x in cfg("videos.json")["videos"] if x["ma"] in PROFILE]
    rows, leads, camps = [], [], []
    n = (TODAY - START).days + 1
    for vid, (hook, hold, ctr, msgr, close, bud, d0) in PROFILE.items():
        v = next(x for x in videos if x["ma"] == vid)
        cid = "c_" + vid
        stop = 24 if vid == "V05" else n
        camps.append({"id": cid, "name": f"{vid} | {v['pha'].upper()} | {v['ten'][:38]}", "status": "PAUSED" if vid == "V05" else "ACTIVE",
                      "objective": "OUTCOME_ENGAGEMENT", "budget": int(bud * (1.35 if vid == "V01" else 1) // 10000 * 10000),
                      "lifetime": 0, "start": (START + dt.timedelta(days=d0 - 1)).isoformat(), "page": P1, "last": ""})
        for i in range(d0 - 1, stop):
            day = START + dt.timedelta(days=i)
            part = 0.62 if day == TODAY else 1
            spend = round(bud * (1.35 if vid == "V01" and i >= 14 else 1) * random.uniform(.85, 1.1) * part)
            imp = int(spend / random.uniform(38, 52))
            fat = 1 - .008 * max(0, i - d0)
            h = hook * fat * random.uniform(.9, 1.1)
            clk = int(imp * ctr * random.uniform(.85, 1.15))
            msg = int(clk * msgr * random.uniform(.8, 1.2))
            rows.append(row(day.isoformat(), cid, f"{vid} | {v['ten'][:40]}", vid, spend, imp, clk, msg, 0, h, hold * random.uniform(.9, 1.1)))
            for _ in range(sum(random.random() < .45 for _ in range(msg))):
                age = (TODAY - day).days; r = random.random()
                st = "Mới" if age <= 1 and r < .6 else "Chốt" if r < close else "Báo giá" if r < close + .08 else "Gửi mẫu" if r < close + .18 else "Đã gọi" if r < .62 else "Rớt"
                leads.append({"date": day.isoformat(), "name": random.choice(NAMES), "phone": "09" + "".join(random.choice("0123456789") for _ in range(8)),
                              "id": f"d{len(leads):05d}", "vid": vid, "type": random.choice(TYPES), "pain": random.choice(PAINS[vid]), "status": st,
                              "revenue": random.choice([4, 6, 9, 12, 18, 30]) * 1_000_000 if st == "Chốt" else 0,
                              "reason": random.choice(REASONS) if st == "Rớt" else "", "region": random.choice(REGIONS), "note": ""})
    rows2, camps2 = [], [
        {"id": "c_dl", "name": "Tuyển đại lý vật tư | Lead form", "status": "ACTIVE", "objective": "OUTCOME_LEADS", "budget": 250000, "lifetime": 0, "start": "2026-11-08", "page": P2, "last": ""},
        {"id": "c_nd", "name": "Nhận diện thương hiệu | Tiếp cận Đông Nam Bộ", "status": "ACTIVE", "objective": "OUTCOME_AWARENESS", "budget": 120000, "lifetime": 0, "start": "2026-11-01", "page": P2, "last": ""}]
    for i in range(n):
        day = (START + dt.timedelta(days=i)).isoformat(); part = .62 if i == n - 1 else 1
        if i >= 7:
            s = round(250000 * random.uniform(.85, 1.1) * part); imp = int(s / random.uniform(55, 70)); clk = int(imp * .012)
            rows2.append(row(day, "c_dl", "Đại lý | Form đăng ký", "KHAC", s, imp, clk, 0, random.randint(1, 5)))
        s = round(120000 * random.uniform(.9, 1.05) * part); imp = int(s / random.uniform(9, 13))
        rows2.append(row(day, "c_nd", "Nhận diện | Xưởng Hồng Hải", "KHAC", s, imp, int(imp * .004)))
    for cs, rs in ((camps, rows), (camps2, rows2)):
        for c in cs:
            c["last"] = max((r["d"] for r in rs if r["cid"] == c["id"] and r["spend"]), default="")
    index = {"bms": {"bm_1": "Hồng Hải PE"}, "accounts": [{"id": A1, "name": "Hồng Hải – Túi bầu ươm", "bm": "bm_1", "cur": "VND"},
             {"id": A2, "name": "Hồng Hải – Đại lý & thương hiệu", "bm": "bm_1", "cur": "VND"}], "pages": {P1: "Túi Bầu Ươm Hồng Hải", P2: "Hồng Hải PE Official"}}
    # Ngân sách tuần mẫu, đúng khuôn bảng Google Sheet của chủ xưởng
    names = {c["id"]: c["name"] for c in camps}
    wk1 = {"title": "TUẦN : 23/11 - 29/11", "sheet": "Ngân sách", "rows": [
        {"name": names["c_V01"].split(" | ")[2], "id": "c_V01", "dang": "Video", "hinhthuc": "Tin nhắn", "status": "Đang chạy", "days": [550000] * 7},
        {"name": "V02 | Gọi tên vườn cao su", "dang": "Video", "hinhthuc": "Tin nhắn", "status": "Đang chạy", "days": [330000] * 7},
        {"name": "V04 | Úng rễ", "dang": "Video", "hinhthuc": "Tin nhắn", "status": "Đang chạy", "days": [200000] * 7},
        {"name": "V05 | Rẻ hơn 2k/kg", "dang": "Video", "hinhthuc": "Tin nhắn", "status": "Tắt", "days": [0] * 7, "notes": ["Tắt hôm 24/11"] + [""] * 6},
        {"name": "Tuyển đại lý vật tư", "dang": "Video", "hinhthuc": "Form", "status": "Đang chạy", "days": [250000] * 7}]}
    wk2 = {"title": "TUẦN : 30/11 - 6/12", "sheet": "Ngân sách", "rows": [
        {"name": "V06 | Thử 50 mẫu 0 đồng", "dang": "Video", "hinhthuc": "Tin nhắn", "status": "Đang chạy", "days": [0, 0, 150000, 150000, 150000, 150000, 0]},
        {"name": "V07 | 3 lỗi túi bầu", "dang": "Video", "hinhthuc": "Tin nhắn", "status": "Đang chạy", "days": [0, 0, 150000, 150000, 150000, 150000, 0]}]}
    budget = attach_budget([wk1, wk2], camps + camps2, rows + rows2, TODAY)
    crm = {"leads": leads, "videos": videos, "plan": SAMPLE_PLAN, "budget": budget}
    publish(index, {A1: {"camps": camps, "rows": rows}, A2: {"camps": camps2, "rows": rows2}}, crm, "honghai-demo", MASTER, "16:00 01/12/2026", demo=True, fill={"url": "demo", "key": "demo"})
    # người xem mẫu, tạo đúng như web làm khi chủ trang bấm Duyệt
    K = lambda x: part_key(MASTER, x)
    salt = os.urandom(16); k = pw_key("sale12345", salt)
    perm = {"accts": [A1], "crm": True, "cmd": False, "fill": True}
    payload = {"role": "viewer", "name": "Sale Bình Phước", "perm": perm, "keys": {"idx": b64(K("idx")), "crm": b64(K("crm")), "acct:" + A1: b64(K("acct:" + A1))}, "fill": {"url": "demo", "key": "demo"}}
    kr = json.load(open(f"{OUT}/keyring.json"))
    kr["viewers"] = [{"uid": uid_of("sale"), "u": "sale", "name": "Sale Bình Phước", "salt": b64(salt), "perm": perm,
                      "approved": "2026-11-20", **seal_json(k, payload), "adm": seal(K("adm"), k)}]
    json.dump(kr, open(f"{OUT}/keyring.json", "w"))
    site = cfg("site.json") or {}
    json.dump({"repo": site.get("github_repo", ""), "fb_app_id": "", "updated": "16:00 01/12/2026", "demo": True}, open(f"{OUT}/site.json", "w"))
    print(len(rows) + len(rows2), "dòng,", len(leads), "khách")


if __name__ == "__main__":
    main()
