#!/usr/bin/env python3
"""生成飞书投放日报可视化HTML看板 v2 - 含筛选器"""
import json, os
from datetime import datetime, timezone

TZ = timezone.utc

def load_data():
    cache_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cache")
    tables = {
        "by_month_channel": "tblbWqKXFwVmGhUp.json",
        "by_day_summary": "tblQUu7osfaj8xnI.json",
        "by_day_city": "tbldT0EsjVAFxVNm.json",
        "by_month_city": "tblDmqtkRB7FFtdP.json",
        "by_day_city_channel": "tbllWFyN1MFSGYu4.json",
    }
    data = {}
    for key, fname in tables.items():
        with open(os.path.join(cache_dir, fname), encoding="utf-8") as f:
            data[key] = json.load(f)["records"]
    return data

def sf(v, default=0.0):
    if v is None: return default
    if isinstance(v, (int, float)): return float(v)
    if isinstance(v, list): return sf(v[0] if v else default, default)
    if isinstance(v, str):
        try: return float(v.replace(",",""))
        except: return default
    if isinstance(v, dict) and "value" in v: return sf(v["value"], default)
    return default

def ss(v, default=""):
    if v is None: return default
    if isinstance(v, str): return v
    if isinstance(v, list) and v:
        item = v[0]
        if isinstance(item, dict): return item.get("text", str(item))
        return str(item)
    return str(v)

def parse_dt(v):
    if v is None: return ""
    if isinstance(v, (int, float)):
        try: return datetime.fromtimestamp(v/1000, TZ).strftime("%Y-%m-%d")
        except: return ""
    if isinstance(v, str): return v[:10]
    return ""

def month_num(date_str):
    """从 YYYY-MM-DD 返回月份数字 1-12"""
    if not date_str: return 0
    return int(date_str[5:7])

def month_name(date_str):
    """从 YYYY-MM-DD 返回 'n月' 字符串"""
    m = month_num(date_str)
    return f"{m}月" if m else ""

def quarter_of(month):
    """返回季度: Q1/Q2/Q3/Q4"""
    if 1 <= month <= 3: return "Q1"
    if 4 <= month <= 6: return "Q2"
    if 7 <= month <= 9: return "Q3"
    if 10 <= month <= 12: return "Q4"
    return ""

MONTH_ORDER = ["1月","2月","3月","4月","5月","6月","7月","8月","9月","10月","11月","12月"]

def main():
    data = load_data()

    # ── 1. 整体日趋势 ──────────────────────────────────────────────
    daily_summary = []
    for r in data["by_day_summary"]:
        f = r.get("fields", {})
        date = parse_dt(f.get("日期"))
        if not date or date < "2026-01-01": continue
        daily_summary.append({
            "date": date,
            "month": month_name(date),
            "spend": sf(f.get("实际消费")),
            "leads": sf(f.get("线索数")),
            "valid_leads": sf(f.get("有效线索")),
            "lead_cost": sf(f.get("线索成本")),
            "valid_cost": sf(f.get("当前有效线索成本")),
        })
    daily_summary.sort(key=lambda x: x["date"])

    # ── 2. 分城市日数据（用于城市筛选） ────────────────────────────
    daily_city = []
    for r in data["by_day_city"]:
        f = r.get("fields", {})
        date = parse_dt(f.get("日期"))
        city = ss(f.get("城市"))
        if not date or not city: continue
        daily_city.append({
            "date": date, "city": city,
            "month": month_name(date),
            "spend": sf(f.get("实际消费")),
            "leads": sf(f.get("线索数")),
            "valid_leads": sf(f.get("有效线索")),
        })
    daily_city.sort(key=lambda x: x["date"])

    # ── 3. 分渠道日数据（用于渠道筛选） ──────────────────────────
    daily_channel = []
    for r in data["by_day_city_channel"]:
        f = r.get("fields", {})
        date = parse_dt(f.get("日期")) or ss(f.get("日期"))[:10]
        channel = ss(f.get("渠道"))
        if not date or not channel: continue
        daily_channel.append({
            "date": date, "channel": channel,
            "month": month_name(date),
            "spend": sf(f.get("实际消费")),
            "leads": sf(f.get("线索数")),
            "valid_leads": sf(f.get("有效线索")),
        })
    daily_channel.sort(key=lambda x: x["date"])

    # ── 4. 渠道月度聚合 ───────────────────────────────────────────
    ch_month = {}  # {channel: {month: {spend, leads, valid_leads}}}
    for r in data["by_month_channel"]:
        f = r.get("fields", {})
        ch = ss(f.get("渠道"))
        m = ss(f.get("月份"))  # "YYYY-MM" or "2026-02"
        if not ch or not m: continue
        # 转换 YYYY-MM -> n月
        m = m[-2:]
        m = f"{int(m)}月"
        if ch not in ch_month: ch_month[ch] = {}
        if m not in ch_month[ch]: ch_month[ch][m] = {"spend":0,"leads":0,"valid_leads":0}
        ch_month[ch][m]["spend"] += sf(f.get("实际消费"))
        ch_month[ch][m]["leads"] += sf(f.get("线索数"))
        ch_month[ch][m]["valid_leads"] += sf(f.get("有效线索"))

    # ── 5. 城市月度对比表（ByMonth_city）──────────────────────────
    city_monthly = []
    for r in data["by_month_city"]:
        f = r.get("fields", {})
        city = ss(f.get("城市"))
        if not city: continue
        row = {"city": city}
        for m in ["1月","2月","3月"]:
            row[m+"_spend"] = sf(f.get(m+"消耗"))
            row[m+"_valid"] = sf(f.get(m+"有效线索") or f.get(m+"有效"))
        # 4月从日数据汇总
        city4 = [d for d in daily_city if d["city"]==city and d["month"]=="4月"]
        row["4月_spend"] = sum(d["spend"] for d in city4)
        row["4月_valid"] = sum(d["valid_leads"] for d in city4)
        city_monthly.append(row)

    # ── 6. 派生列表 ──────────────────────────────────────────────
    all_months = sorted(set(r["month"] for r in daily_summary), key=lambda m: int(m[:-1]))
    all_channels = sorted(ch_month.keys(), key=lambda c: sum(ch_month[c].get(m,{}).get("spend",0) for m in all_months), reverse=True)
    all_cities = sorted(set(r["city"] for r in daily_city))
    all_quarters = ["Q1","Q2","Q3","Q4"]

    # 季度月份映射
    QUARTER_MONTHS = {
        "Q1": ["1月","2月","3月"],
        "Q2": ["4月","5月","6月"],
        "Q3": ["7月","8月","9月"],
        "Q4": ["10月","11月","12月"],
    }

    # 默认季度：当前最大数据所在季度
    default_month = all_months[-1] if all_months else "4月"
    default_q = ""
    m_num = int(default_month[:-1])
    for q, months in QUARTER_MONTHS.items():
        if f"{m_num}月" in months: default_q = q; break
    if not default_q: default_q = "Q1"

    # ── 7. 默认KPI（按默认季度计算） ──────────────────────────────
    q_months = QUARTER_MONTHS.get(default_q, ["1月","2月","3月"])
    q_data = [r for r in daily_summary if r["month"] in q_months]
    ts = sum(r["spend"] for r in q_data)
    tl = sum(r["leads"] for r in q_data)
    tv = sum(r["valid_leads"] for r in q_data)
    lc = ts/tl if tl>0 else 0
    vc = ts/tv if tv>0 else 0

    update_time = datetime.now(TZ).strftime("%Y-%m-%d %H:%M:%S")

    # ── 8. 序列化 JSON ────────────────────────────────────────────
    def js(d): return json.dumps(d, ensure_ascii=False)

    tpl_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dashboard_tpl.html")
    with open(tpl_path, encoding="utf-8") as f:
        tpl = f.read()

    replacements = {
        "__UPDATE_TIME__": update_time,
        "__DATE__": update_time[:10],
        "__KPI_SPEND__": "{:.1f}".format(ts/10000),
        "__KPI_LEADS__": "{:,}".format(int(tl)),
        "__KPI_VALID__": "{:,}".format(int(tv)),
        "__KPI_LC__": "{:.0f}".format(lc),
        "__KPI_VC__": "{:.0f}".format(vc),
        "__DEFAULT_Q__": default_q,
        "__JS_MONTHS__": js(all_months),
        "__JS_CHANNELS__": js(all_channels),
        "__JS_CITIES__": js(all_cities),
        "__JS_Q_MONTHS__": js(QUARTER_MONTHS),
        "__JS_DAILY__": js(daily_summary),
        "__JS_DAILY_CITY__": js(daily_city),
        "__JS_DAILY_CH__": js(daily_channel),
        "__JS_CH_MONTH__": js(ch_month),
        "__JS_CITY_MONTHLY__": js(city_monthly),
        "__JS_Q_LIST__": js(all_quarters),
    }

    html = tpl
    for k, v in replacements.items():
        html = html.replace(k, v)

    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dashboard.html")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)
    print("HTML看板已生成:", out_path)

if __name__ == "__main__":
    main()
