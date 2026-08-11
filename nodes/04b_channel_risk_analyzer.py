## 04B不存在异常：隐藏风险分析
import json
from collections import defaultdict

async def main(args):

    try:
        raw = args.params.clean_data
    except:
        raw = args.get("params", {}).get("clean_data", "")

    if not raw:
        return {"channel_structure": "[]", "masking_alert": "[]", "has_masking": False}

    try:
        records = json.loads(raw) if isinstance(raw, str) else raw
    except:
        return {"channel_structure": "[]", "masking_alert": "[]", "has_masking": False}

    # ── 2. 按 channel 聚合 ────────────────────────────────────────
    grouped = defaultdict(lambda: {
        "spend": 0.0, "impressions": 0,
        "clicks": 0, "conversions": 0, "revenue": 0.0
    })

    for row in records:
        channel = str(row.get("channel", "")).strip().lower()
        grouped[channel]["spend"]       += float(row.get("spend", 0))
        grouped[channel]["impressions"] += int(row.get("impressions", 0))
        grouped[channel]["clicks"]      += int(row.get("clicks", 0))
        grouped[channel]["conversions"] += int(row.get("conversions", 0))
        grouped[channel]["revenue"]     += float(row.get("revenue", 0))

    # ── 3. 全局总量 ───────────────────────────────────────────────
    total_spend   = sum(v["spend"]   for v in grouped.values())
    total_revenue = sum(v["revenue"] for v in grouped.values())
    total_profit  = total_revenue - total_spend
    overall_roi   = round(total_profit / total_spend, 4) if total_spend else 0.0

    # ── 4. 渠道结构指标 ───────────────────────────────────────────
    channel_structure = []

    for channel, m in sorted(grouped.items()):
        spend       = m["spend"]
        impressions = m["impressions"]
        clicks      = m["clicks"]
        conversions = m["conversions"]
        revenue     = m["revenue"]
        profit      = revenue - spend

        roi           = round((revenue - spend) / spend, 4)   if spend        else 0.0
        ctr           = round(clicks / impressions, 6)         if impressions  else 0.0
        cvr           = round(conversions / clicks, 6)         if clicks       else 0.0
        cpm           = round((spend / impressions) * 1000, 4) if impressions  else 0.0
        spend_share   = round(spend / total_spend, 4)          if total_spend  else 0.0
        revenue_share = round(revenue / total_revenue, 4)      if total_revenue else 0.0
        profit_share  = round(profit / total_profit, 4)        if total_profit != 0 else 0.0
        efficiency    = round(revenue_share / spend_share, 4)  if spend_share  else 0.0

        channel_structure.append({
            "channel":       channel,
            "spend":         round(spend, 4),
            "revenue":       round(revenue, 4),
            "profit":        round(profit, 4),
            "roi":           roi,
            "ctr":           ctr,
            "cvr":           cvr,
            "cpm":           round(cpm, 4),
            "spend_share":   spend_share,
            "revenue_share": revenue_share,
            "profit_share":  profit_share,
            "efficiency":    efficiency,
        })

    profitable = [c for c in channel_structure if c["roi"] > 0]
    losing     = [c for c in channel_structure if c["roi"] <= 0]

    # ── 5. masking effect 检测 ────────────────────────────────────
    masking_alert = []

    # 规则1：有亏损渠道且整体ROI >= 0（亏损被盈利渠道掩盖）
    if losing and overall_roi >= 0:
        top_profitable = max(profitable, key=lambda x: x["profit"]) if profitable else None
        for lc in losing:
            masking_alert.append({
                "type":             "masking_effect",
                "severity":         "high",
                "losing_channel":   lc["channel"],
                "losing_roi":       lc["roi"],
                "losing_spend":     lc["spend"],
                "losing_profit":    lc["profit"],
                "overall_roi":      overall_roi,
                "masked_by":        top_profitable["channel"] if top_profitable else "",
                "description":      f"{lc['channel']} ROI为{lc['roi']}（亏损），被整体均值{overall_roi}掩盖"
            })

    # 规则2：单渠道收入占比超过60%（过度集中）
    for c in channel_structure:
        if c["revenue_share"] > 0.6:
            masking_alert.append({
                "type":          "concentration_risk",
                "severity":      "medium",
                "channel":       c["channel"],
                "revenue_share": c["revenue_share"],
                "description":   f"{c['channel']} 收入占比{round(c['revenue_share']*100,1)}%，存在单渠道依赖风险"
            })

    # 规则3：efficiency < 0.8（花费占比远高于收入占比）
    for c in channel_structure:
        if c["efficiency"] < 0.8 and c["roi"] > 0:
            masking_alert.append({
                "type":          "low_efficiency",
                "severity":      "medium",
                "channel":       c["channel"],
                "spend_share":   c["spend_share"],
                "revenue_share": c["revenue_share"],
                "efficiency":    c["efficiency"],
                "description":   f"{c['channel']} 花费占比{round(c['spend_share']*100,1)}% 但收入占比仅{round(c['revenue_share']*100,1)}%，效率偏低"
            })

    return {
        "channel_structure": json.dumps(channel_structure, ensure_ascii=False),
        "masking_alert":     json.dumps(masking_alert,     ensure_ascii=False),
        "has_masking":       len(masking_alert) > 0,
        "summary": {
            "overall_roi":     overall_roi,
            "total_spend":     round(total_spend, 4),
            "total_revenue":   round(total_revenue, 4),
            "total_profit":    round(total_profit, 4),
            "channel_count":   len(channel_structure),
            "losing_channels": [c["channel"] for c in losing],
        }
    }