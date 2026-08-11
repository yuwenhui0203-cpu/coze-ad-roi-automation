import pandas as pd
import numpy as np
from datetime import date, timedelta
import random

np.random.seed(42)
random.seed(42)

# ── 基础配置 ──────────────────────────────────────────────
channels = ['tiktok', 'meta', 'youtube']
start_date = date(2025, 1, 1)
end_date = date(2026, 1, 31)

# 每个渠道每天约 9~10 条记录（广告组/素材维度），总计约 10000 行
records_per_channel_day = 9  # 3 渠道 × 9 条 = 27 条/天，396天 ≈ 10692 行

# ── 渠道基准参数（符合出海电商真实水平）────────────────────
channel_base = {
    'tiktok': {
        'cpm_base': 8.5,    # USD
        'ctr_base': 0.022,  # 2.2%
        'cvr_base': 0.028,  # 2.8%
        'aov_base': 42.0,   # USD
        'spend_base': 3000, # 提高到与 meta 接近，确保异常能拉动整体
    },
    'meta': {
        'cpm_base': 12.0,
        'ctr_base': 0.018,
        'cvr_base': 0.032,
        'aov_base': 55.0,
        'spend_base': 3200,
    },
    'youtube': {
        'cpm_base': 6.5,
        'ctr_base': 0.012,
        'cvr_base': 0.022,
        'aov_base': 68.0,
        'spend_base': 1200,
    },
}

# ── 季节性系数（月度，出海电商节奏）──────────────────────
# 1月淡季，Q2平稳，Q3暑促，Q4旺季（黑五/圣诞）
monthly_seasonality = {
    1:  0.82,   # 春节后淡季
    2:  0.88,
    3:  0.95,
    4:  1.00,
    5:  1.05,
    6:  1.08,   # 618
    7:  1.10,
    8:  1.00,   # 异常月（后面单独处理）
    9:  1.12,
    10: 1.25,
    11: 1.45,   # 黑五
    12: 1.38,   # 圣诞
    13: 0.85,   # 2026-01
}

# CPM 竞价季节性（旺季 CPM 更贵）
cpm_seasonality = {
    1:  0.90, 2:  0.92, 3:  0.95, 4:  0.98, 5:  1.00,
    6:  1.02, 7:  1.05, 8:  1.00, 9:  1.08, 10: 1.18,
    11: 1.35, 12: 1.28, 13: 0.95,
}

# ── 2025-08 异常配置（tiktok 渠道异常）────────────────────
# 异常原因：tiktok 8月 CPM 飙升 + CTR 下降（素材疲劳 + 竞价加剧）
ANOMALY_MONTH = 8
ANOMALY_YEAR = 2025
ANOMALY_CHANNEL = 'tiktok'

def month_key(d: date) -> int:
    """返回月份键，2026-01 用 13"""
    if d.year == 2026:
        return 13
    return d.month

def add_noise(val, sigma_pct=0.08):
    """对数正态噪声，保持正值"""
    return val * np.random.lognormal(0, sigma_pct)

def weekly_effect(d: date) -> float:
    """周末流量略高"""
    return 1.05 if d.weekday() >= 5 else 1.0

rows = []

current = start_date
while current <= end_date:
    mk = month_key(current)
    season = monthly_seasonality[mk]
    cpm_season = cpm_seasonality[mk]
    wk = weekly_effect(current)

    for ch in channels:
        base = channel_base[ch]

        for _ in range(records_per_channel_day):
            # ── 正常参数 ──
            cpm   = add_noise(base['cpm_base'] * cpm_season, 0.10)
            ctr   = add_noise(base['ctr_base'] * season * wk, 0.12)
            cvr   = add_noise(base['cvr_base'] * season, 0.10)
            aov   = add_noise(base['aov_base'], 0.08)
            spend = add_noise(base['spend_base'] * season * wk / records_per_channel_day, 0.15)

            # ── 2025-08 tiktok 异常注入 ──
            if (current.year == ANOMALY_YEAR
                    and current.month == ANOMALY_MONTH
                    and ch == ANOMALY_CHANNEL):
                # CPM 上涨 ~100%（竞价极度加剧）
                cpm *= np.random.uniform(1.90, 2.20)
                # CTR 下降 ~65%（素材严重疲劳）
                ctr *= np.random.uniform(0.28, 0.42)
                # CVR 下降 ~35%（流量质量变差）
                cvr *= np.random.uniform(0.60, 0.72)

            # ── 衍生指标 ──
            impressions = int(spend / cpm * 1000)
            clicks      = int(impressions * ctr)
            conversions = int(clicks * cvr)
            revenue     = conversions * aov
            roi         = (ctr * cvr * aov * 1000) / cpm

            rows.append({
                'date':        current.strftime('%Y-%m-%d'),
                'channel':     ch,
                'spend':       round(spend, 2),
                'impressions': impressions,
                'clicks':      clicks,
                'conversions': conversions,
                'revenue':     round(revenue, 2),
                'cpm':         round(cpm, 4),
                'ctr':         round(ctr, 6),
                'cvr':         round(cvr, 6),
                'aov':         round(aov, 2),
                'roi':         round(roi, 4),
            })

    current += timedelta(days=1)

df = pd.DataFrame(rows)

# 打乱行顺序，更像真实导出数据
df = df.sample(frac=1, random_state=42).reset_index(drop=True)

out_path = r'd:\CODE\项目二\ad_roi_data.csv'
df.to_csv(out_path, index=False, encoding='utf-8-sig')

print(f'生成完成：{len(df)} 行')
print(f'时间范围：{df["date"].min()} ~ {df["date"].max()}')
print(f'渠道：{df["channel"].unique().tolist()}')
print(f'\n各渠道月均ROI（2025-08 tiktok 应明显偏低）:')
df['month'] = df['date'].str[:7]
pivot = df.groupby(['month', 'channel'])['roi'].mean().unstack()
print(pivot.to_string())
