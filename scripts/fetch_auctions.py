#!/usr/bin/env python3
"""每周抓取公开拍卖成交新场次（可扩展：FETCHERS 按拍卖行加抓取器）。

原则：只抓公开报道原文的价格，绝不推算；保留来源链接；
无新场次或抓取失败时静默退出 0，不提交、不刷屏。
"""
import json
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UA = {"User-Agent": "Mozilla/5.0 auction-prices-fetcher"}


def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read().decode("utf-8", "replace")


def parse_shouxi_article(html, url):
    """解析首席收藏网成交报道：品名，...，X万元落槌（含佣Y万元成交）。"""
    text = re.sub(r"<[^>]+>", " ", html)
    text = re.sub(r"\s+", " ", text)
    records = []
    for seg in re.split(r"[。；]", text):
        m = re.search(r"([\d.]+)万元落槌(?:，含佣([\d.]+)万元成交)?", seg)
        if not m:
            m2 = re.search(r"([\d,]+)美元落槌", seg)
            if m2:
                price = int(m2.group(1).replace(",", ""))
                ptype, name_part = "美元落槌", seg[:m2.start()]
                name = name_part.split("，")[0].strip(" ，、")
                if len(name) >= 4 and price > 0:
                    records.append({"lot_name": name, "price": price,
                                    "price_type": ptype})
                continue
            m2 = re.search(r"(\d+)元落槌", seg)
            if not m2:
                continue
            price, ptype = int(m2.group(1)), "落槌"
            name_part = seg[:m2.start()]
        elif m.group(2):
            price, ptype = round(float(m.group(2)) * 10000), "含佣成交"
            name_part = seg[:m.start()]
        else:
            price, ptype = round(float(m.group(1)) * 10000), "落槌"
            name_part = seg[:m.start()]
        name = name_part.split("，")[0].strip(" ，、")
        if len(name) >= 4 and price > 0:
            records.append({"lot_name": name, "price": price, "price_type": ptype})
    return records


HOUSE_MAP = {"圣佳": ("中贸圣佳", "zhongmao-shengjia"),
             "SBP": ("SBP", "sbp"), "海瑞得": ("海瑞得", "heritage"),
             "诚轩": ("北京诚轩", "chengxuan"), "泓盛": ("上海泓盛", "hongsheng"),
             "华夏": ("华夏古泉", "huaxia"), "嘉德": ("中国嘉德", "guardian"),
             "保利": ("北京保利", "poly"), "朵云轩": ("朵云轩", "duoyunxuan"),
             "西泠": ("西泠印社", "xiling"), "宜和": ("宜和拍卖", "yihe"),
             "崇源": ("上海崇源", "chongyuan"), "珍泉": ("珍泉拍卖", "zhenquan"),
             "阿城哥": ("阿城哥", "achengge"), "钱堂": ("钱堂拍卖", "qiantang")}


def fetch_shouxi_all_houses():
    """首席收藏网市场行情：所有拍卖行成交报道（标题「拍卖行：…」格式）。"""
    out = []
    try:
        index_html = get("http://coin.shouxi.com/news/market/")
    except Exception as e:
        print("shouxi index fetch failed:", e)
        return out
    links = sorted(set(re.findall(
        r'href="(http://coin\.shouxi\.com/news/market/\d+/\d+/\d+\.html)"',
        index_html)), reverse=True)
    known = set()
    for f in ROOT.glob("*/*.json"):
        try:
            known.add(json.loads(f.read_text()).get("source_url"))
        except Exception:
            pass
    for url in links[:30]:
        if url in known:
            continue
        try:
            html = get(url)
        except Exception:
            continue
        title_m = re.search(r"<title>([^<]+)</title>", html)
        title = title_m.group(1).split("-")[0].strip() if title_m else ""
        if "落槌" not in html or "：" not in title:
            continue
        prefix = title.split("：")[0].strip()
        house, dirname = HOUSE_MAP.get(prefix, (prefix, "other"))
        date_m = re.search(r"/(\d{4})/(\d{2})(\d{2})/", url)
        sale_date = (f"{date_m.group(1)}-{date_m.group(2)}-{date_m.group(3)}"
                     if date_m else "")
        records = parse_shouxi_article(html, url)
        if len(records) < 5:
            continue
        out.append({
            "house": house, "dir": dirname,
            "auction": f"{house}拍卖成交（{sale_date}）",
            "session": title, "sale_date": sale_date, "source_url": url,
            "note": "首席收藏网现场报道原文价格，落槌/含佣/美元标注，不推算不换汇。",
            "records": records})
    return out


FETCHERS = [fetch_shouxi_all_houses]


def main():
    index_path = ROOT / "index.json"
    index = json.loads(index_path.read_text())
    existing_files = {a["file"] for a in index["auctions"]}
    changed = 0
    for fetcher in FETCHERS:
        try:
            sessions = fetcher()
        except Exception as e:
            print(fetcher.__name__, "failed:", e)
            continue
        for s in sessions:
            aid = s["source_url"].rstrip("/").split("/")[-1].replace(".html","")
            fname = f"{s['dir']}/{s['sale_date']}-{aid}.json"
            if fname in existing_files:
                continue
            path = ROOT / fname
            path.parent.mkdir(parents=True, exist_ok=True)
            payload = {k: s[k] for k in
                       ("auction", "house", "session", "sale_date",
                        "source_url", "note", "records")}
            path.write_text(json.dumps(payload, ensure_ascii=False, indent=1))
            index["auctions"].append({
                "house": s["house"], "session": s["session"],
                "sale_date": s["sale_date"], "file": fname,
                "records": len(s["records"])})
            changed += 1
            print("new session:", fname, len(s["records"]))
    if changed:
        index_path.write_text(json.dumps(index, ensure_ascii=False, indent=1))
    print("changed:", changed)
    return 0


if __name__ == "__main__":
    sys.exit(main())
