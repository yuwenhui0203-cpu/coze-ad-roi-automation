## 数据清洗
import json
from datetime import datetime, timezone

async def main(args):

    try:
        raw = args.params.data
    except:
        raw = args.get("params", {}).get("data", "")

    if not raw:
        return {"clean_data": [], "count": 0}

    try:
        records = json.loads(raw) if isinstance(raw, str) else raw
    except:
        return {"clean_data": [], "count": 0}

    result = []

    for row in records:
        try:
            imp   = float(row.get("impressions", 0))
            clk   = float(row.get("clicks", 0))
            conv  = float(row.get("conversions", 0))
            spend = float(row.get("spend", 0))
            rev   = float(row.get("revenue", 0))

            if imp <= 0:
                continue

            # timestamp ms → YYYY-MM-DD
            ts = row.get("date")
            if isinstance(ts, (int, float)):
                date_str = datetime.fromtimestamp(ts / 1000, tz=timezone.utc).strftime("%Y-%m-%d")
            else:
                date_str = str(ts)

            result.append({
                "date":        date_str,
                "channel":     str(row.get("channel", "")).strip().lower(),
                "spend":       round(spend, 4),
                "impressions": int(imp),
                "clicks":      int(clk),
                "conversions": int(conv),
                "revenue":     round(rev, 4),
                "ctr":         round(clk / imp, 6),
                "cvr":         round(conv / clk, 6) if clk else 0.0,
                "roi":         round(rev / spend, 4) if spend else 0.0,
                "cpm":         round((spend / imp) * 1000, 4),
                "aov":         round(rev / conv, 4) if conv else 0.0,
                "cpa":         round(spend / conv, 4) if conv else None,
            })

        except:
            continue

    return {
        "clean_data": result,
        "count": len(result)
    }