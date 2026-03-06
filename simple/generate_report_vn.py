"""
Automated Stock Analysis Report Generator (Vietnamese)
Reads companies_insight.csv (quantitative) + companies_qualitative.csv (qualitative)
→ scores all stocks → outputs CSV + Markdown report

Scoring dimensions:
  Quantitative (30%): PE cross-sectional, PB cross-sectional, Momentum
  Qualitative  (50%): Outlook 1Y (heavy), Outlook 3Y
  Hybrid       (20%): Predict Upside
"""

import csv
from datetime import date
from dataclasses import dataclass, field
from pathlib import Path

_SCRIPT_DIR = Path(__file__).resolve().parent


@dataclass
class Stock:
    ticker: str
    # quantitative
    pe: float
    avg_pe: float
    pb: float
    avg_pb: float
    fund_count: int
    analysis_target: float
    current_price: float
    lowest_weekly_change: float
    lowest_monthly_change: float
    delta_ma200: float
    predict_upside: float
    return_1w: float
    return_1m: float
    return_3m: float
    return_6m: float
    rsi_14: float
    # qualitative
    sector: str = ""
    outlook_1y: int = 0
    outlook_3y: int = 0
    growth_drivers: str = ""
    key_risks: str = ""
    has_qualitative: bool = False
    # breakout signal
    is_breakout: bool = False
    consolidation_days: int = 0
    volume_ratio: float = 0.0
    # scores
    pe_score: float = 0.0
    pb_score: float = 0.0
    momentum_score: float = 0.0
    upside_score: float = 0.0
    outlook_1y_score: float = 0.0
    outlook_3y_score: float = 0.0
    total_score: float = 0.0
    tier: str = ""
    flags: list = field(default_factory=list)


WEIGHTS = {
    # Định lượng: 30%
    "pe":             0.12,
    "pb":             0.09,
    "momentum":       0.09,
    # Định tính: 50% (ưu tiên triển vọng ngắn hạn)
    "outlook_1y":     0.30,
    "outlook_3y":     0.20,
    # Kết hợp: 20%
    "upside":         0.20,
}

TIER_THRESHOLDS = [
    (7.5, "S"),
    (6.5, "A"),
    (5.5, "B"),
    (4.5, "C"),
    (0.0, "D"),
]


def clamp(val: float, lo: float = 1.0, hi: float = 10.0) -> float:
    return max(lo, min(hi, val))


def build_pe_percentiles(stocks: list) -> dict[str, float]:
    """
    Rank P/E across ALL stocks: lower PE = higher score.
    Invalid PE (<=0 or >200) gets a penalty score assigned later.
    """
    valid = [(s.ticker, s.pe) for s in stocks if 0 < s.pe < 200]
    valid.sort(key=lambda x: x[1])
    n = len(valid)
    pct = {}
    for rank, (ticker, _pe) in enumerate(valid):
        pct[ticker] = (n - 1 - rank) / max(1, n - 1)
    return pct


def build_pb_percentiles(stocks: list) -> dict[str, float]:
    """Rank P/B across ALL stocks: lower PB = higher score."""
    valid = [(s.ticker, s.pb) for s in stocks if s.pb > 0]
    valid.sort(key=lambda x: x[1])
    n = len(valid)
    pct = {}
    for rank, (ticker, _pb) in enumerate(valid):
        pct[ticker] = (n - 1 - rank) / max(1, n - 1)
    return pct


def score_pe_cross(pe: float, percentile: float | None) -> tuple[float, list[str]]:
    """Map cross-sectional percentile to 1-10 score."""
    flags = []
    if pe <= 0:
        flags.append("PE âm (lỗ)")
        return 1.0, flags
    if pe > 200:
        flags.append("PE cực cao")
        return 1.0, flags
    if percentile is None:
        flags.append("PE không xếp hạng được")
        return 5.0, flags
    return clamp(1.0 + percentile * 9.0), flags


def score_pb_cross(pb: float, percentile: float | None) -> tuple[float, list[str]]:
    flags = []
    if pb <= 0:
        flags.append("PB âm")
        return 1.0, flags
    if percentile is None:
        flags.append("PB không xếp hạng được")
        return 5.0, flags
    return clamp(1.0 + percentile * 9.0), flags


def score_momentum(r1w: float, r1m: float, r3m: float, r6m: float, rsi: float) -> float:
    weighted_return = r1m * 0.5 + r3m * 0.3 + r6m * 0.2

    # Return score: peaks at 10-20% weighted return.
    # Extreme absolute strength (>30%) is penalized — academic research shows
    # these stocks are prone to reversal and increase portfolio volatility.
    if weighted_return < -0.20:
        ret_score = 1.0
    elif weighted_return < -0.10:
        ret_score = 1.0 + (weighted_return + 0.20) * 20.0   # 1→3
    elif weighted_return < 0.0:
        ret_score = 3.0 + (weighted_return + 0.10) * 30.0   # 3→6
    elif weighted_return < 0.10:
        ret_score = 6.0 + weighted_return * 30.0             # 6→9
    elif weighted_return < 0.20:
        ret_score = 9.0 + (weighted_return - 0.10) * 5.0    # 9→9.5
    elif weighted_return < 0.30:
        ret_score = 9.5 - (weighted_return - 0.20) * 15.0   # 9.5→8
    elif weighted_return < 0.50:
        ret_score = 8.0 - (weighted_return - 0.30) * 20.0   # 8→4
    else:
        ret_score = max(2.0, 4.0 - (weighted_return - 0.50) * 10.0)

    # RSI score: sweet spot 40-60 (healthy uptrend entry zone).
    # >70 overbought: steep penalty (reversal risk).
    # >80 extreme: near-minimum score.
    if rsi < 20:
        rsi_score = 2.0
    elif rsi < 30:
        rsi_score = 2.0 + (rsi - 20) * 0.30                # 2→5
    elif rsi < 40:
        rsi_score = 5.0 + (rsi - 30) * 0.35                # 5→8.5
    elif rsi < 60:
        rsi_score = 8.5 + (rsi - 40) * 0.05                # 8.5→9.5
    elif rsi < 70:
        rsi_score = 9.5 - (rsi - 60) * 0.30                # 9.5→6.5
    elif rsi < 80:
        rsi_score = 6.5 - (rsi - 70) * 0.45                # 6.5→2
    else:
        rsi_score = max(1.0, 2.0 - (rsi - 80) * 0.10)      # 2→1

    base = ret_score * 0.55 + rsi_score * 0.45

    # Cross-penalty: overbought RSI + extreme returns = overheated stock.
    # Multiplicative reduction caps at 25%.
    if rsi > 70 and weighted_return > 0.20:
        overheat = (rsi - 70) / 30.0 * (weighted_return - 0.20) / 0.30
        base *= (1.0 - min(0.25, overheat))

    # Short-term spike penalty for FA safety:
    # A stock that jumped >5% in one week is likely chasing territory.
    # >8% in a week is a red flag — reduce score up to 30%.
    if r1w > 0.1:
        spike_penalty = min(0.30, (r1w - 0.1) * 3.0)
        base *= (1.0 - spike_penalty)

    # Overextension penalty: a stock already up >25% over 3M or 6M
    # is not a good FA entry — you're buying at elevated levels even if
    # the recent month was flat (consolidation at highs ≠ fresh opportunity).
    max_medium_return = max(r3m, r6m)
    if max_medium_return > 0.25:
        extension_penalty = min(0.40, (max_medium_return - 0.25) * 2.0)
        base *= (1.0 - extension_penalty)

    return clamp(base)


def score_upside(upside: float) -> tuple[float, list[str]]:
    flags = []
    if upside <= -1.0 or upside < -0.5:
        flags.append("Thiếu dữ liệu upside")
        return 5.0, flags
    if upside > 0.5:
        flags.append(f"Upside rất cao ({upside:.0%})")
    return clamp(5.0 + upside * 12.0), flags


def score_outlook(outlook: int) -> float:
    """Convert 1-10 outlook rating directly to score."""
    if outlook <= 0:
        return 5.0
    return clamp(float(outlook))


def assign_tier(total: float) -> str:
    for threshold, label in TIER_THRESHOLDS:
        if total >= threshold:
            return label
    return "D"


def _safe_float(val: str, default: float = 0.0) -> float:
    try:
        return float(val)
    except (ValueError, TypeError):
        return default


def load_quantitative(csv_path: str) -> list[Stock]:
    stocks = []
    with open(csv_path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            ticker = row.get("Company", "").strip()
            if not ticker:
                continue
            try:
                stocks.append(Stock(
                    ticker=ticker,
                    pe=float(row["P/E"]),
                    avg_pe=float(row["AVG P/E"]),
                    pb=float(row["P/B"]),
                    avg_pb=float(row["AVG P/B"]),
                    fund_count=int(row["Fund"]),
                    analysis_target=_safe_float(row.get("Analysis", ""), 0.0),
                    current_price=_safe_float(row.get("Current Price", ""), 0.0),
                    lowest_weekly_change=_safe_float(row.get("Lowest Weekly Change", ""), 0.0),
                    lowest_monthly_change=_safe_float(row.get("Lowest Monthly Change", ""), 0.0),
                    delta_ma200=_safe_float(row.get("Delta MA 200", ""), 0.0),
                    predict_upside=_safe_float(row.get("Predict Upside", ""), -1.0),
                    return_1w=_safe_float(row.get("Return 1W", ""), 0.0),
                    return_1m=_safe_float(row.get("Return 1M", ""), 0.0),
                    return_3m=_safe_float(row.get("Return 3M", ""), 0.0),
                    return_6m=_safe_float(row.get("Return 6M", ""), 0.0),
                    rsi_14=_safe_float(row.get("RSI 14", ""), 50.0),
                    is_breakout=row.get("Breakout", "").strip().lower() == "true",
                    consolidation_days=int(_safe_float(row.get("Consolidation Days", ""), 0)),
                    volume_ratio=_safe_float(row.get("Volume Ratio", ""), 0.0),
                ))
            except (ValueError, KeyError) as e:
                print(f"  ⚠ Bỏ qua {ticker}: {e}")
                continue
    return stocks


def load_qualitative(csv_path: str) -> dict:
    data = {}
    try:
        with open(csv_path, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                ticker = row.get("Ticker", "").strip()
                if not ticker:
                    continue
                data[ticker] = {
                    "sector": row.get("Sector", "").strip(),
                    "outlook_1y": int(row.get("Outlook_1Y", 0) or 0),
                    "outlook_3y": int(row.get("Outlook_3Y", 0) or 0),
                    "growth_drivers": row.get("Growth_Drivers", "").strip(),
                    "key_risks": row.get("Key_Risks", "").strip(),
                }
    except FileNotFoundError:
        print(f"  ⚠ Không tìm thấy {csv_path} — chỉ dùng dữ liệu định lượng")
    return data


def merge_data(stocks: list[Stock], qual: dict) -> list[Stock]:
    for s in stocks:
        q = qual.get(s.ticker)
        if q:
            s.sector = q["sector"]
            s.outlook_1y = q["outlook_1y"]
            s.outlook_3y = q["outlook_3y"]
            s.growth_drivers = q["growth_drivers"]
            s.key_risks = q["key_risks"]
            s.has_qualitative = bool(q["sector"])
    return stocks


def score_all(stocks: list[Stock]) -> list[Stock]:
    pe_pct = build_pe_percentiles(stocks)
    pb_pct = build_pb_percentiles(stocks)

    for s in stocks:
        all_flags = []

        s.pe_score, f = score_pe_cross(s.pe, pe_pct.get(s.ticker))
        all_flags.extend(f)

        s.pb_score, f = score_pb_cross(s.pb, pb_pct.get(s.ticker))
        all_flags.extend(f)

        s.momentum_score = score_momentum(s.return_1w, s.return_1m, s.return_3m, s.return_6m, s.rsi_14)

        s.upside_score, f = score_upside(s.predict_upside)
        all_flags.extend(f)

        s.outlook_1y_score = score_outlook(s.outlook_1y)
        s.outlook_3y_score = score_outlook(s.outlook_3y)

        if s.is_breakout:
            all_flags.append(f"Tích lũy breakout ({s.consolidation_days} ngày, vol {s.volume_ratio:.1f}x)")

        if not s.has_qualitative:
            all_flags.append("Chưa có phân tích định tính")

        s.total_score = (
            s.pe_score             * WEIGHTS["pe"]
            + s.pb_score           * WEIGHTS["pb"]
            + s.momentum_score     * WEIGHTS["momentum"]
            + s.upside_score       * WEIGHTS["upside"]
            + s.outlook_1y_score   * WEIGHTS["outlook_1y"]
            + s.outlook_3y_score   * WEIGHTS["outlook_3y"]
        )
        s.tier = assign_tier(s.total_score)
        s.flags = all_flags

    stocks.sort(key=lambda x: x.total_score, reverse=True)
    return stocks


# ── CSV output ───────────────────────────────────────────────────────────────

def write_csv(stocks: list[Stock], path: str):
    fieldnames = [
        "Ticker", "Sector", "Tier",
        "Growth Drivers", "Key Risks",
        "Total Score", "Outlook 1Y", "Outlook 3Y",
        "PE Score", "PB Score", "Momentum Score", "Upside Score",
        "Breakout", "Consolidation Days", "Volume Ratio",
    ]
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for s in stocks:
            writer.writerow({
                "Ticker": s.ticker,
                "Sector": s.sector,
                "Tier": s.tier,
                "Growth Drivers": s.growth_drivers,
                "Key Risks": s.key_risks,

                "Total Score": f"{s.total_score:.2f}",
                "Outlook 1Y": s.outlook_1y if s.outlook_1y else "N/A",
                "Outlook 3Y": s.outlook_3y if s.outlook_3y else "N/A",
                "PE Score": f"{s.pe_score:.1f}",
                "PB Score": f"{s.pb_score:.1f}",
                "Momentum Score": f"{s.momentum_score:.1f}",
                "Upside Score": f"{s.upside_score:.1f}",
                "Breakout": s.is_breakout,
                "Consolidation Days": s.consolidation_days if s.is_breakout else "",
                "Volume Ratio": f"{s.volume_ratio:.1f}" if s.is_breakout else "",
            })


# ── Markdown output ──────────────────────────────────────────────────────────

def write_markdown(stocks: list[Stock], path: str):
    today = date.today().strftime("%d/%m/%Y")
    total = len(stocks)
    qual_count = sum(1 for s in stocks if s.has_qualitative)

    tier_groups: dict[str, list[Stock]] = {t: [] for t in "SABCD"}
    sector_groups: dict[str, list[Stock]] = {}
    for s in stocks:
        tier_groups[s.tier].append(s)
        sec = s.sector or "Chưa phân loại"
        sector_groups.setdefault(sec, []).append(s)

    L: list[str] = []
    w = L.append

    # ── Header ───────────────────────────────────────────────────────────
    w("# Báo Cáo Phân Tích & Xếp Hạng Cổ Phiếu Việt Nam")
    w("")
    w(f"**Ngày tạo:** {today}")
    w(f"**Tổng số cổ phiếu:** {total} ({qual_count} có phân tích định tính)")
    w("**Nguồn dữ liệu:** `companies_insight.csv` + `companies_qualitative.csv`")
    w("**Lưu ý:** Không khuyến nghị mua/bán. Chỉ mang tính tham khảo.")
    w("")
    w("---")
    w("")

    # ── 1. Methodology ───────────────────────────────────────────────────
    w("## 1. Phương pháp chấm điểm")
    w("")
    w("Mỗi cổ phiếu được chấm trên **6 tiêu chí** (thang 1–10), gồm 3 nhóm:")
    w("")
    w("### Nhóm Định lượng (30%)")
    w("")
    w("| Tiêu chí | Trọng số | Ý nghĩa |")
    w("|----------|----------|---------|")
    w("| Điểm P/E | 12% | **So sánh chéo toàn thị trường:** P/E thấp hơn nhiều CK khác → điểm cao |")
    w("| Điểm P/B | 9% | **So sánh chéo toàn thị trường:** P/B thấp hơn nhiều CK khác → điểm cao |")
    w("| Điểm động lượng | 9% | Return 1M/3M/6M + RSI(14): xu hướng giá tích cực vừa phải → điểm cao |")
    w("")
    w("### Nhóm Định tính — Triển vọng lợi nhuận (50%)")
    w("")
    w("| Tiêu chí | Trọng số | Ý nghĩa |")
    w("|----------|----------|---------|")
    w("| **Triển vọng 1 năm** | **30%** | Tăng trưởng DT/LN dự phóng, ROE, lợi thế cạnh tranh, xu hướng ngành ngắn hạn |")
    w("| Triển vọng 3 năm | 20% | Động lực tăng trưởng dài hạn, vị thế ngành, rủi ro cấu trúc |")
    w("")
    w("### Nhóm Kết hợp (20%)")
    w("")
    w("| Tiêu chí | Trọng số | Ý nghĩa |")
    w("|----------|----------|---------|")
    w("| Upside dự phóng | 20% | Chênh lệch giá hiện tại vs giá mục tiêu phân tích |")
    w("")
    w("### Xếp hạng Tier")
    w("")
    w("| Tier | Điểm | Mô tả |")
    w("|------|-------|-------|")
    w("| **S** | ≥ 7.5 | Hấp dẫn nhất — triển vọng tốt, định giá rẻ, quỹ ưa chuộng |")
    w("| **A** | 6.5 – 7.4 | Tốt — nhiều yếu tố thuận lợi |")
    w("| **B** | 5.5 – 6.4 | Trung bình khá |")
    w("| **C** | 4.5 – 5.4 | Trung bình — cân bằng hoặc thiếu dữ liệu |")
    w("| **D** | < 4.5 | Kém hấp dẫn — định giá cao, quá nóng, hoặc triển vọng yếu |")
    w("")
    w("---")
    w("")

    # ── 2. Top 20 ────────────────────────────────────────────────────────
    w("## 2. Top 20 cổ phiếu hấp dẫn nhất")
    w("")
    w("| # | Mã | Ngành | Tier | Tổng | TV1Y | TV3Y | PE | PB | ĐL | Up | P/E | Giá (VND) |")
    w("|---|-----|-------|------|------|------|------|----|----|----|----|-----|-----------|")
    for i, s in enumerate(stocks[:20], 1):
        p = f"{int(s.current_price):,}".replace(",", ".")
        sec = s.sector[:8] if s.sector else "—"
        w(f"| {i} | **{s.ticker}** | {sec} | {s.tier} | **{s.total_score:.2f}** "
          f"| {s.outlook_1y_score:.0f} | {s.outlook_3y_score:.0f} "
          f"| {s.pe_score:.0f} | {s.pb_score:.0f} "
          f"| {s.momentum_score:.0f} | {s.upside_score:.0f} "
          f"| {s.pe:.1f}x | {p} |")
    w("")
    w("---")
    w("")

    # ── 3. Detailed Top 10 ──────────────────────────────────────────────
    w("## 3. Phân tích chi tiết Top 10")
    w("")
    for i, s in enumerate(stocks[:10], 1):
        p = f"{int(s.current_price):,}".replace(",", ".")
        w(f"### {i}. {s.ticker} — {s.sector}")
        w("")
        w(f"| Chỉ tiêu | Giá trị |")
        w(f"|----------|---------|")
        w(f"| Tier / Tổng điểm | **{s.tier}** / **{s.total_score:.2f}**/10 |")
        w(f"| Giá hiện tại | {p} VND |")
        w(f"| P/E hiện tại / TB dài hạn | {s.pe:.1f}x / {s.avg_pe:.1f}x |")
        w(f"| P/B hiện tại / TB dài hạn | {s.pb:.2f} / {s.avg_pb:.2f} |")
        w(f"| Delta MA200 | {s.delta_ma200:.1%} |")
        up_str = f"{s.predict_upside:.1%}" if s.predict_upside > -1 else "N/A"
        w(f"| Upside dự phóng | {up_str} |")
        w(f"| Triển vọng 1 năm / 3 năm | **{s.outlook_1y}/10** / **{s.outlook_3y}/10** |")
        w("")

        w("**Điểm chi tiết:**")
        w("")
        w(f"| PE | PB | Động lượng | Upside | TV 1Y | TV 3Y |")
        w(f"|----|----|-----------:|-------:|------:|------:|")
        w(f"| {s.pe_score:.1f} | {s.pb_score:.1f} "
          f"| {s.momentum_score:.1f} | {s.upside_score:.1f} "
          f"| {s.outlook_1y_score:.1f} | {s.outlook_3y_score:.1f} |")
        w("")

        if s.growth_drivers:
            w(f"**Động lực tăng trưởng:** {s.growth_drivers}")
            w("")
        if s.key_risks:
            w(f"**Rủi ro chính:** {s.key_risks}")
            w("")
        if s.flags:
            w(f"**Cảnh báo:** {'; '.join(s.flags)}")
            w("")
        w("---")
        w("")

    # ── 4. Breakout signals ──────────────────────────────────────────────
    breakout_stocks = [s for s in stocks if s.is_breakout and s.tier in ("S", "A", "B")]
    w("## 4. Tín hiệu Tích lũy — Breakout")
    w("")
    w("Cổ phiếu **Tier S/A/B** đang bứt phá sau giai đoạn tích lũy dài (≥30 ngày, biên độ <15%, volume tăng ≥1.5x).")
    w("")
    if not breakout_stocks:
        w("*Hiện tại không có tín hiệu breakout nào trong nhóm S/A/B.*")
    else:
        w("| # | Mã | Ngành | Tier | Tổng | Tích lũy | Vol Ratio | RSI | Giá (VND) |")
        w("|---|-----|-------|------|------|----------|-----------|-----|-----------|")
        for i, s in enumerate(breakout_stocks, 1):
            p = f"{int(s.current_price):,}".replace(",", ".")
            sec = s.sector[:10] if s.sector else "—"
            w(f"| {i} | **{s.ticker}** | {sec} | {s.tier} | {s.total_score:.2f} "
              f"| {s.consolidation_days} ngày | {s.volume_ratio:.1f}x "
              f"| {s.rsi_14:.0f} | {p} |")
    w("")
    w("---")
    w("")

    # ── 5. Bottom 10 ─────────────────────────────────────────────────────
    w("## 5. Bottom 10 — kém hấp dẫn nhất")
    w("")
    w("| # | Mã | Ngành | Tier | Tổng | P/E | Giá | ΔMA200 | Ghi chú |")
    w("|---|-----|-------|------|------|-----|-----|--------|---------|")
    for s in stocks[-10:]:
        rank = stocks.index(s) + 1
        p = f"{int(s.current_price):,}".replace(",", ".")
        sec = s.sector[:10] if s.sector else "—"
        fl = "; ".join(s.flags) if s.flags else "—"
        w(f"| {rank} | {s.ticker} | {sec} | {s.tier} | {s.total_score:.2f} "
          f"| {s.pe:.1f}x | {p} | {s.delta_ma200:.1%} | {fl} |")
    w("")
    w("---")
    w("")

    # ── 5. Tier breakdown ────────────────────────────────────────────────
    w("## 6. Phân nhóm theo Tier")
    w("")
    tier_labels = {
        "S": "Tier S — Hấp dẫn nhất",
        "A": "Tier A — Tốt",
        "B": "Tier B — Trung bình khá",
        "C": "Tier C — Trung bình",
        "D": "Tier D — Kém hấp dẫn",
    }
    for t in "SABCD":
        group = tier_groups[t]
        w(f"### {tier_labels[t]} ({len(group)} cổ phiếu)")
        w("")
        if not group:
            w("*Không có.*")
        else:
            w(", ".join(f"**{s.ticker}**" for s in group))
        w("")

    w("---")
    w("")

    # ── 6. Sector analysis ───────────────────────────────────────────────
    w("## 7. Phân tích theo ngành")
    w("")
    sorted_sectors = sorted(sector_groups.items(),
                            key=lambda x: max(s.total_score for s in x[1]),
                            reverse=True)
    for sec_name, sec_stocks in sorted_sectors:
        sec_stocks_sorted = sorted(sec_stocks, key=lambda x: x.total_score, reverse=True)
        avg_sc = sum(s.total_score for s in sec_stocks) / len(sec_stocks)
        best = sec_stocks_sorted[0]
        avg_1y = sum(s.outlook_1y for s in sec_stocks if s.outlook_1y) / max(1, sum(1 for s in sec_stocks if s.outlook_1y))
        avg_3y = sum(s.outlook_3y for s in sec_stocks if s.outlook_3y) / max(1, sum(1 for s in sec_stocks if s.outlook_3y))

        w(f"### {sec_name} ({len(sec_stocks)} CK | Điểm TB: {avg_sc:.2f} | TV1Y: {avg_1y:.1f} | TV3Y: {avg_3y:.1f})")
        w("")
        w("| Mã | Tier | Tổng | TV1Y | TV3Y | P/E | Giá (VND) |")
        w("|-----|------|------|------|------|-----|-----------|")
        for s in sec_stocks_sorted:
            p = f"{int(s.current_price):,}".replace(",", ".")
            w(f"| {s.ticker} | {s.tier} | {s.total_score:.2f} "
              f"| {s.outlook_1y or '—'} | {s.outlook_3y or '—'} "
              f"| {s.pe:.1f}x | {p} |")
        w("")

    w("---")
    w("")

    # ── 7. Full table ────────────────────────────────────────────────────
    w("## 8. Bảng xếp hạng toàn bộ")
    w("")
    w("| # | Mã | Ngành | Tier | Tổng | TV1Y | TV3Y | PE | PB | ĐL | Up | P/E | Giá |")
    w("|---|-----|-------|------|------|------|------|----|----|----|----|-----|------|")
    for i, s in enumerate(stocks, 1):
        p = f"{int(s.current_price):,}".replace(",", ".")
        sec = s.sector[:8] if s.sector else "—"
        w(f"| {i} | {s.ticker} | {sec} | {s.tier} | {s.total_score:.2f} "
          f"| {s.outlook_1y_score:.0f} | {s.outlook_3y_score:.0f} "
          f"| {s.pe_score:.0f} | {s.pb_score:.0f} "
          f"| {s.momentum_score:.0f} | {s.upside_score:.0f} "
          f"| {s.pe:.1f} | {p} |")
    w("")
    w("---")
    w("")

    # ── 8. Stats ─────────────────────────────────────────────────────────
    w("## 9. Thống kê tổng quan")
    w("")
    valid_pe = [s for s in stocks if 0 < s.pe < 200]
    avg_total = sum(s.total_score for s in stocks) / total
    median_pe = sorted(s.pe for s in valid_pe)[len(valid_pe) // 2] if valid_pe else 0

    w("| Chỉ tiêu | Giá trị |")
    w("|----------|---------|")
    w(f"| Tổng số cổ phiếu | {total} |")
    w(f"| Có phân tích định tính | {qual_count} |")
    for t in "SABCD":
        w(f"| Tier {t} | {len(tier_groups[t])} |")
    w(f"| Điểm trung bình | {avg_total:.2f}/10 |")
    w(f"| P/E trung vị (loại outlier) | {median_pe:.1f}x |")
    w(f"| Số CK có upside >20% | {sum(1 for s in stocks if s.predict_upside > 0.20)} |")
    w(f"| Số CK dưới MA200 | {sum(1 for s in stocks if s.delta_ma200 < 0)} |")
    w(f"| Số ngành | {len(sector_groups)} |")
    w("")
    w("---")
    w("")

    # ── 9. Disclaimer ────────────────────────────────────────────────────
    w("## 10. Lưu ý & Giới hạn")
    w("")
    w("- **Dữ liệu định tính** (triển vọng, động lực tăng trưởng, rủi ro) được tổng hợp từ báo cáo phân tích công khai của các CTCK (MBS, ACBS, VietCap, Shinhan, MASVN, FPTS...).")
    w("- Cổ phiếu **chưa có phân tích định tính** sẽ nhận điểm mặc định 5/10 cho triển vọng → xếp hạng có thể thay đổi khi bổ sung dữ liệu.")
    w("- P/E và P/B trung bình dài hạn của một số mã bị lệch bởi giai đoạn bất thường (IPO, lỗ, chu kỳ).")
    w("- Cổ phiếu có `Predict Upside = -1.0` thiếu giá mục tiêu → điểm upside mặc định.")
    w("- **Không khuyến nghị mua/bán.** Đây là công cụ sàng lọc sơ bộ kết hợp định lượng + định tính.")
    w("")
    w("### Cách cập nhật phân tích định tính")
    w("")
    w("Chỉnh sửa file `data/companies_qualitative.csv` với format:")
    w("")
    w("```")
    w("Ticker,Sector,Outlook_1Y,Outlook_3Y,Growth_Drivers,Key_Risks")
    w("HPG,Thép,7,8,DQ2 tăng công suất; thuế chống bán phá giá,Thép TQ; chu kỳ ngành; giá nguyên liệu")
    w("```")
    w("")
    w("Sau đó chạy lại: `python3 generate_report_vn.py`")
    w("")
    w("---")
    w("")
    w(f"*Báo cáo tự động tạo ngày {today} bởi `generate_report_vn.py`*")

    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(L))


# ── Main ─────────────────────────────────────────────────────────────────────

def main():
    quant_path = str(_SCRIPT_DIR / "data" / "companies_insight.csv")
    qual_path  = str(_SCRIPT_DIR / "data" / "companies_qualitative.csv")
    csv_out    = str(_SCRIPT_DIR / "data" / "stock_analysis_output_vn.csv")
    md_out     = str(_SCRIPT_DIR / "docs" / "stock_analysis_report_vn.md")

    print(f"📖 Đọc dữ liệu định lượng: {quant_path}")
    stocks = load_quantitative(quant_path)
    print(f"   → {len(stocks)} cổ phiếu")

    print(f"📖 Đọc dữ liệu định tính: {qual_path}")
    qual = load_qualitative(qual_path)
    print(f"   → {len(qual)} mã có phân tích định tính")

    stocks = merge_data(stocks, qual)

    print("📊 Chấm điểm (định lượng + định tính)...")
    stocks = score_all(stocks)

    tier_counts = {t: sum(1 for s in stocks if s.tier == t) for t in "SABCD"}
    for t in "SABCD":
        print(f"   → Tier {t}: {tier_counts[t]}")

    print(f"\n💾 Xuất CSV → {csv_out}")
    write_csv(stocks, csv_out)

    print(f"📝 Xuất Markdown → {md_out}")
    write_markdown(stocks, md_out)

    print(f"\n✅ Hoàn thành! Top 10:")
    for i, s in enumerate(stocks[:10], 1):
        tv = f"TV:{s.outlook_1y}/{s.outlook_3y}" if s.has_qualitative else "TV:N/A"
        print(f"   {i}. {s.ticker:<5} [{s.sector:<12}] Tier {s.tier} — {s.total_score:.2f}/10  {tv}")


if __name__ == "__main__":
    main()
