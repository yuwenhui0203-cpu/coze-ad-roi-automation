## 04A存在异常：异常月份下钻分析
import json
from collections import defaultdict

async def main(args):

    try:
        raw_all     = args.params.clean_data
        raw_anomaly = args.params.anomalies
    except:
        raw_all     = args.get("params", {}).get("clean_data", "")
        raw_anomaly = args.get("params", {}).get("anomalies", "")

    if not raw_all or not raw_anomaly:
        return {"breakdown": "[]", "diagnosis": "[]"}

    try:
        all_records     = json.loads(raw_all)     if isinstance(raw_all, str)     else raw_all
        anomaly_records = json.loads(raw_anomaly) if isinstance(raw_anomaly, str) else raw_anomaly
    except:
        return {"breakdown": "[]", "diagnosis": "[]"}

    # ── 2. 锁定异常月份 ───────────────────────────────────────────
    anomaly_months = {r["month"] for r in anomaly_records}

    # ── 3. 过滤异常月份明细，按 month+channel 分组 ────────────────
    grouped = defaultdict(lambda: {
        "spend": 0.0, "impressions": 0,
        "clicks": 0, "conversions": 0, "revenue": 0.0
    })

    for row in all_records:
        month   = str(row.get("date", ""))[:7]
        if month not in anomaly_months:
            continue
        channel = str(row.get("channel", "")).strip().lower()
        key = (month, channel)
        grouped[key]["spend"]       += float(row.get("spend", 0))
        grouped[key]["impressions"] += int(row.get("impressions", 0))
        grouped[key]["clicks"]      += int(row.get("clicks", 0))
        grouped[key]["conversions"] += int(row.get("conversions", 0))
        grouped[key]["revenue"]     += float(row.get("revenue", 0))

    # ── 4. 月度总计（用于贡献度）─────────────────────────────────
    month_totals = defaultdict(lambda: {"revenue": 0.0, "spend": 0.0})
    for (month, channel), m in grouped.items():
        month_totals[month]["revenue"] += m["revenue"]
        month_totals[month]["spend"]   += m["spend"]

    breakdown = []
    for (month, channel), m in sorted(grouped.items()):
        spend       = m["spend"]
        impressions = m["impressions"]
        clicks      = m["clicks"]
        conversions = m["conversions"]
        revenue     = m["revenue"]

        roi          = round((revenue - spend) / spend, 4)      if spend       else 0.0
        ctr          = round(clicks / impressions, 6)            if impressions else 0.0
        cvr          = round(conversions / clicks, 6)            if clicks      else 0.0
        cpm          = round((spend / impressions) * 1000, 4)    if impressions else 0.0
        month_profit = month_totals[month]["revenue"] - month_totals[month]["spend"]
        contribution = round((revenue - spend) / month_profit, 4) if month_profit != 0 else 0.0

        breakdown.append({
            "month":        month,
            "channel":      channel,
            "spend":        round(spend, 4),
            "impressions":  impressions,
            "clicks":       clicks,
            "conversions":  conversions,
            "revenue":      round(revenue, 4),
            "roi":          roi,
            "ctr":          ctr,
            "cvr":          cvr,
            "cpm":          round(cpm, 4),
            "contribution": contribution,
        })

    # ── 5. 正常月份基线（按渠道）─────────────────────────────────
    normal_baseline = defaultdict(lambda: {"ctr": [], "cvr": [], "cpm": [], "roi": []})
    for row in all_records:
        month   = str(row.get("date", ""))[:7]
        channel = str(row.get("channel", "")).strip().lower()
        if month in anomaly_months:
            continue
        normal_baseline[channel]["ctr"].append(float(row.get("ctr", 0)))
        normal_baseline[channel]["cvr"].append(float(row.get("cvr", 0)))
        normal_baseline[channel]["cpm"].append(float(row.get("cpm", 0)))
        normal_baseline[channel]["roi"].append(float(row.get("roi", 0)))

    def avg(lst):
        return round(sum(lst) / len(lst), 6) if lst else 0.0

    # ── 6. 诊断（区分方向）───────────────────────────────────────
    DELTA = 0.20

    diagnosis = []
    for b in breakdown:
        channel  = b["channel"]
        base     = normal_baseline.get(channel, {})
        base_ctr = avg(base.get("ctr", []))
        base_cvr = avg(base.get("cvr", []))
        base_cpm = avg(base.get("cpm", []))
        base_roi = avg(base.get("roi", []))

        flags = []

        # CTR：下降是负面，上升是正面
        if base_ctr:
            delta = (b["ctr"] - base_ctr) / base_ctr
            if delta < -DELTA:
                flags.append("CTR下降（流量质量变差）")
            elif delta > DELTA:
                flags.append("CTR上升（流量质量变好）")

        # CVR：下降是负面，上升是正面
        if base_cvr:
            delta = (b["cvr"] - base_cvr) / base_cvr
            if delta < -DELTA:
                flags.append("CVR下降（转化变差）")
            elif delta > DELTA:
                flags.append("CVR上升（转化变好）")

        # CPM：上升是负面（成本变贵），下降是正面
        if base_cpm:
            delta = (b["cpm"] - base_cpm) / base_cpm
            if delta > DELTA:
                flags.append("CPM上升（成本变贵）")
            elif delta < -DELTA:
                flags.append("CPM下降（成本变便宜）")

        diagnosis.append({
            "month":    b["month"],
            "channel":  channel,
            "roi":      b["roi"],
            "flags":    flags if flags else ["指标正常"],
            "baseline": {
                "ctr": base_ctr,
                "cvr": base_cvr,
                "cpm": base_cpm,
                "roi": base_roi,
            },
            "actual": {
                "ctr": b["ctr"],
                "cvr": b["cvr"],
                "cpm": b["cpm"],
            }
        })

    return {
        "breakdown": json.dumps(breakdown,  ensure_ascii=False),
        "diagnosis": json.dumps(diagnosis,  ensure_ascii=False),
    }