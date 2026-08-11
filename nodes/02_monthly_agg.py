## 月度ROI聚合分析
import json
from collections import defaultdict

async def main(args):

    # ── 1. 解析输入 ──────────────────────────────────────────────
    try:
        raw = args.params.clean_data
    except:
        raw = args.get("params", {}).get("clean_data", "")

    if not raw:
        return {"monthly_roi": [], "count": 0}

    try:
        records = json.loads(raw) if isinstance(raw, str) else raw
    except:
        return {"monthly_roi": [], "count": 0}

    # ── 2. 按月份分组聚合 ─────────────────────────────────────────
    monthly = defaultdict(lambda: {
        "spend": 0.0,
        "impressions": 0,
        "clicks": 0,
        "conversions": 0,
        "revenue": 0.0,
    })

    for row in records:
        try:
            # date 格式为 "2025-03-14"，取前7位得到 "2025-03"
            month = str(row.get("date", ""))[:7]
            if not month:
                continue

            monthly[month]["spend"]       += float(row.get("spend", 0))
            monthly[month]["impressions"] += int(row.get("impressions", 0))
            monthly[month]["clicks"]      += int(row.get("clicks", 0))
            monthly[month]["conversions"] += int(row.get("conversions", 0))
            monthly[month]["revenue"]     += float(row.get("revenue", 0))
        except:
            continue

    # ── 3. 计算月度指标（统一口径重算）──────────────────────────
    result = []

    for month, m in sorted(monthly.items()):
        spend       = m["spend"]
        impressions = m["impressions"]
        clicks      = m["clicks"]
        conversions = m["conversions"]
        revenue     = m["revenue"]

        roi = round((revenue - spend) / spend, 4)   if spend       else 0.0
        ctr = round(clicks / impressions, 6)         if impressions else 0.0
        cvr = round(conversions / clicks, 6)         if clicks      else 0.0
        cpm = round((spend / impressions) * 1000, 4) if impressions else 0.0
        aov = round(revenue / conversions, 4)        if conversions else 0.0
        cpa = round(spend / conversions, 4)          if conversions else None

        result.append({
            "month":       month,
            "spend":       round(spend, 4),
            "impressions": impressions,
            "clicks":      clicks,
            "conversions": conversions,
            "revenue":     round(revenue, 4),
            "roi":         roi,
            "ctr":         ctr,
            "cvr":         cvr,
            "cpm":         cpm,
            "aov":         aov,
            "cpa":         cpa,
        })

    # ── 4. 输出 ───────────────────────────────────────────────────
    return {
        "monthly_roi": json.dumps(result, ensure_ascii=False),
        "month_count": len(result)
    }