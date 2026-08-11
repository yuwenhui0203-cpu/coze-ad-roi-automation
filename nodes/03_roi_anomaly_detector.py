## 月度ROI异常检测
import json

async def main(args):

    # ── 1. 解析输入 ──────────────────────────────────────────────
    try:
        raw = args.params.monthly_roi
    except:
        raw = args.get("params", {}).get("monthly_roi", "")

    if not raw:
        return {"anomalies": "[]", "normal": "[]", "has_anomaly": False}

    try:
        records = json.loads(raw) if isinstance(raw, str) else raw
    except:
        return {"anomalies": "[]", "normal": "[]", "has_anomaly": False}

    if len(records) < 3:
        return {"anomalies": "[]", "normal": json.dumps(records), "has_anomaly": False}

    # ── 2. 计算 ROI 基线（均值 + 标准差）────────────────────────
    roi_values = [r["roi"] for r in records]
    n        = len(roi_values)
    mean     = sum(roi_values) / n
    variance = sum((x - mean) ** 2 for x in roi_values) / n
    std      = variance ** 0.5

    THRESHOLD = 1.5

    # ── 3. 逐月判断 ───────────────────────────────────────────────
    anomalies = []
    normal    = []

    for r in records:
        roi     = r["roi"]
        z_score = (roi - mean) / std if std > 0 else 0.0

        enriched = {
            **r,
            "roi_mean":   round(mean, 4),
            "roi_std":    round(std, 4),
            "z_score":    round(z_score, 4),
            "is_anomaly": abs(z_score) > THRESHOLD,
            "direction":  "low" if roi < mean else "high",
        }

        if abs(z_score) > THRESHOLD:
            anomalies.append(enriched)
        else:
            normal.append(enriched)

    return {
        "anomalies":   json.dumps(anomalies, ensure_ascii=False),
        "normal":      json.dumps(normal, ensure_ascii=False),
        "has_anomaly": len(anomalies) > 0,
        "baseline": {
            "roi_mean":        round(mean, 4),
            "roi_std":         round(std, 4),
            "threshold_sigma": THRESHOLD,
        }
    }