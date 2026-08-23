# Stock Guess System — Vietnam Stock Screener

Hệ thống phân tích & xếp hạng cổ phiếu Việt Nam, kết hợp **định lượng** (vnstock + Simplize) và **định tính** (báo cáo CTCK + AI), áp dụng phân loại của **Peter Lynch** để tinh chỉnh xếp hạng theo loại doanh nghiệp.

> **Lưu ý:** Đây là công cụ sàng lọc và đưa ra đánh giá tham khảo. **Không phải khuyến nghị đầu tư.**

---

## Mục lục

- [Kiến trúc tổng quan](#kiến-trúc-tổng-quan)
- [Cài đặt](#cài-đặt)
- [Quick start](#quick-start)
- [Lịch chạy định kỳ](#lịch-chạy-định-kỳ)
- [Công thức chấm điểm](#công-thức-chấm-điểm)
- [Phân loại Peter Lynch](#phân-loại-peter-lynch)
- [Cấu trúc thư mục](#cấu-trúc-thư-mục)
- [Dữ liệu đầu vào](#dữ-liệu-đầu-vào)
- [Triển khai và mở rộng](#triển-khai-và-mở-rộng)

---

## Kiến trúc tổng quan

Hệ thống có **2 universe** với chiến lược fetch khác nhau (hybrid):

| Universe | Size | Dùng cho |
|----------|-----:|----------|
| **Active** (`invested ∪ extended`) | ~180 mã | Daily quant fetch + AI workflows + scoring + báo cáo |
| **Tracked** (`all_company`) | ~400 mã | Weekly fundamentals + Lynch classification (sector baseline + early-warning) |

→ Mã trong Tracked nhưng không trong Active được fetch fundamentals **để sẵn**, không hiện trong báo cáo. Khi user promote vào watchlist (qua quarterly rebuild), fundamentals đã có cache → onboarding nhanh.

```
┌─────────────────────────────────────────────────────────────────────────┐
│                        SCRIPT LAYER (deterministic)                      │
│                                                                          │
│  Daily   :  simple/main.py                                               │
│             [Active universe — ~180 mã]                                  │
│             → giá, RSI, momentum, breakout, target price (Simplize)      │
│             → data/companies_insight.csv                                 │
│                                                                          │
│  Weekly  :  simple/update_fundamentals.py                                │
│             [Tracked universe — ~400 mã]                                 │
│             → ROE, ROA, growth, margin, D/E, FCF, divyield               │
│             → market cap, free float, foreign room, liquidity            │
│             → recommendation consensus (Buy/Hold/Sell, target range)     │
│             → data/companies_fundamental.csv                             │
│                                                                          │
│             simple/classify_lynch.py                                     │
│             [Tracked universe — ~400 mã]                                 │
│             → Lynch category (rule-based) + reason                       │
│             → data/companies_lynch.csv                                   │
│                                                                          │
│             (snapshot tự lưu khi `make report`:                          │
│              → data/snapshots/YYYY-WW.csv cho revision tracking)         │
│                                                                          │
│  Quarter :  simple/update_companies.py                                   │
│             → simple/companies.json (refresh universe từ VN100 + funds)  │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                            AI LAYER (judgment)                           │
│                                                                          │
│  Biweekly:  analyze/fetch_simplize_full.py                               │
│             → Tải báo cáo CTCK mới (incremental cache)                   │
│             → analyze/data/reports/{TICKER}/                             │
│                                                                          │
│             [4 AI agents song song] đọc PDF → chấm điểm                 │
│             → cập nhật data/companies_qualitative.csv                    │
│                  (Outlook 1Y/3Y, Drivers, Risks, [Lynch_Override])       │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                       SCORING ENGINE — generate_report_vn.py             │
│                                                                          │
│  base_score = Σ (weight_i × score_i)  — 17 chỉ số, 5 nhóm                │
│  Lynch_multiplier ∈ [0.75, 1.10] tuỳ category + cycle position           │
│  total_score = clamp(base × Lynch_multiplier, 1, 10)                     │
│  tier ∈ {S, A, B, C, D, X}  (X = filter cứng)                            │
│                                                                          │
│  → data/stock_analysis_output_vn.csv (machine-readable)                  │
│  → simple/docs/stock_analysis_report_vn.md (human-readable, Vietnamese)  │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## Cài đặt

```bash
# Yêu cầu: Python 3.10+
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Tuỳ chọn proxy nếu hay bị 429 (vnstock/Simplize hạn chế theo IP):

```bash
export HTTPS_PROXY=http://your.proxy:port
# hoặc rotation:
export PROXY_LIST=http://p1:port,http://p2:port
```

---

## Quick start

```bash
# Lần đầu chạy: cần đầy đủ dữ liệu
make fetch              # ~5 phút  — daily quant
make fundamentals       # ~10 phút — fundamentals (chỉ cần 1 tuần/lần)
make lynch              # ~1 giây  — phân loại Peter Lynch
make report             # ~10 giây — sinh báo cáo

# Output:
#   data/stock_analysis_output_vn.csv
#   simple/docs/stock_analysis_report_vn.md
```

Hoặc chạy gộp:

```bash
make weekly   # = fundamentals + lynch + fetch + report (snapshot tự lưu)
```

---

## Lịch chạy định kỳ

| Tần suất | Lệnh | Cập nhật | Thời gian | Số mã |
|----------|------|----------|-----------|-------|
| **Hàng ngày** (T2-T6, sau 16:00) | `make daily` | giá, RSI, momentum, target price, breakout | ~5 phút | 180 (active) |
| **Hàng tuần** (T7 sáng) | `make weekly` | + fundamentals, market cap, foreign room, Lynch | ~22 phút | 400 (tracked) |
| **Mỗi 2 tuần** (CN) | `make biweekly` | + báo cáo CTCK mới + AI batch process outlook | ~30 phút (manual) | 180 (active) |
| **Hàng quý** (sau BCTC) | `make quarterly` | + refresh company universe, sector P/E baseline | ~25 phút | 400 (tracked) |

### Workflow quarterly (sau BCTC ~45 ngày)

```bash
make quarterly          # 1. Universe + fundamentals + lynch + fetch + report (~25 phút)
make ai-qualitative     # 2. AI update outlook (~$10, Sonnet 4.6) — INDEPENDENT, chạy trước
make ai-lynch           # 3. AI review classification (~$4, Opus 4.7) — dùng outlook từ bước 2
make ai-cycle           # 4. AI update cycle position (~$3, Sonnet 4.6) — chỉ Cyclical từ bước 3
make report             # 5. Re-score với AI data mới
```

> **Thứ tự quan trọng**: ai-lynch dùng `Outlook` + `Growth_Drivers` + `Key_Risks` để phán đoán Asset Play hidden / Turnaround thật. Outlook tươi (từ ai-qualitative) cho judgment tốt hơn. ai-cycle dùng output của ai-lynch (sau Lynch_Override) để chỉ assess đúng Cyclicals.

> **Sau `make quarterly` KHÔNG cần chạy `make weekly`** — quarterly đã bao gồm.

### Workflow biweekly (manual phần AI)

```bash
# 1. Sau khi `make weekly` xong:
make biweekly                  # in instructions

# 2. Download báo cáo CTCK mới:
cd analyze && python fetch_simplize_full.py

# 3. Chạy AI tasks (mở prompt, paste vào Claude/GPT):
make ai-list                   # liệt kê 3 prompts có sẵn
make ai-qualitative            # in workflow + prompt path
make ai-cycle                  # in workflow + prompt path
make ai-lynch                  # quarterly only

# 4. Sau khi AI cập nhật data/companies_qualitative.csv:
make report
```

### 3 AI tasks (manual trigger)

Có **2 cách chạy** AI tasks:

#### A. Slash command trong Claude Code (khuyến nghị)

| Slash command | Tần suất | Mục đích | Model |
|---------------|----------|----------|-------|
| `/ai-qualitative` | Biweekly | Đọc báo cáo CTCK → chấm `Outlook_1Y/3Y`, `Growth_Drivers`, `Key_Risks` | **Sonnet 4.6** |
| `/ai-lynch` | Quarterly | Override Lynch classification khi rule-based sai | **Opus 4.7** |
| `/ai-cycle` | Biweekly (Cyclical) | Đánh giá `Cycle_Position` (Trough/Early/Mid/Late/Peak) | **Sonnet 4.6** |

Ưu điểm:
- Tự động set đúng model (frontmatter `model:`)
- Permissions đúng scope (chỉ Read/Edit data/, Bash limited)
- Hỗ trợ argument hint (vd: `/ai-lynch HPG`, `/ai-cycle --sector "Basic Resources"`)
- Pre-loaded context từ prompt file qua `@file` reference

Định nghĩa trong [.claude/commands/](.claude/commands/):
- [ai-qualitative.md](.claude/commands/ai-qualitative.md)
- [ai-lynch.md](.claude/commands/ai-lynch.md)
- [ai-cycle.md](.claude/commands/ai-cycle.md)

#### B. Copy-paste prompt vào Claude.ai / web UI

Phù hợp khi không dùng Claude Code:

| Prompt file | Tần suất | Mục đích | Model | Cost/run |
|-------------|----------|----------|-------|---------:|
| [update_qualitative_prompt.md](analyze/docs/update_qualitative_prompt.md) | Biweekly | Outlook + Drivers + Risks | **Sonnet 4.6** | $5-15 |
| [lynch_review_prompt.md](analyze/docs/lynch_review_prompt.md) | Quarterly | Lynch classification review | **Opus 4.7** | $3-5 |
| [cycle_position_prompt.md](analyze/docs/cycle_position_prompt.md) | Biweekly (Cyclical) | Cycle position | **Sonnet 4.6** | $2-4 |

Tất cả prompts đều output vào cùng 1 file: `data/companies_qualitative.csv`.

#### Lý do chọn model

- **Sonnet 4.6** cho task lặp lại (qualitative, cycle): balance giữa quality và cost. Mỗi task chạy trên 50-168 mã → Opus quá đắt cho task này.
- **Opus 4.7** cho judgment-heavy task (Lynch review): low volume (30-50 mã/quý), độ phức tạp cao (Asset Play ẩn, Turnaround thật vs base effect) → đáng dùng model mạnh nhất.
- **Haiku 4.5**: chỉ đề xuất khi muốn iterate nhanh và chấp nhận sai sót. Không dùng cho production runs.

#### Tổng cost AI hàng tháng

```
Biweekly  (qualitative + cycle):  ~2 lần × ($10 + $3) = ~$26/tháng
Quarterly (lynch review):         ~$4/tháng amortized
Tổng:                              ~$30/tháng
```

(Chi phí thấp so với value — chỉ 0.003% portfolio 1B/tháng)

---

## Công thức chấm điểm

Score cuối = **base_score × Lynch_multiplier**, với base_score là tổng có trọng số của 17 chỉ số.

### Trọng số (tổng = 100%)

| Nhóm | Trọng số | Chỉ số (trọng số con) |
|------|---------:|----------------------|
| **Quality** | **25%** | ROE 7%, Growth 7%, Margin 4%, Debt 3%, Dividend 2%, Liquidity 2% |
| **Valuation** | **20%** | P/E vs ngành 8%, P/E percentile 5%, P/B vs ngành 4%, PEG 3% |
| **Outlook** | **35%** | Triển vọng 1Y 20%, Triển vọng 3Y 10%, Revision tuần 5% |
| **Cash flow & Momentum** | **15%** | Foreign room 5%, Momentum 7%, Breakout 3% |
| **Upside** | **5%** | Giá vs target consensus CTCK |

### Quality (25%) — chất lượng doanh nghiệp

- **ROE** (7%): percentile cross-sectional. ROE > 20% top tier.
- **Growth** (7%): blend `5Y CAGR (60%) + TTM growth (40%)`. Map 0%→3, 15%→7, 30%+→9.
- **Margin** (4%): net margin percentile.
- **Debt** (3%): D/E lower-is-better percentile (banks loại trừ — trả về điểm trung tính 5).
- **Dividend** (2%): 0%→3, 4%→7, 8%+→10.
- **Liquidity** (2%): bucket theo VND/ngày: <500M→1, 1B→3, 5B→5, 20B→7, 100B→8.5.

### Valuation (20%) — định giá

- **P/E vs ngành** (8%): percentile P/E trong cùng sector (lower = better).
- **P/E percentile** (5%): cross-sectional percentile (proxy cho lịch sử khi chưa có time series).
- **P/B vs ngành** (4%): tương tự P/E.
- **PEG** (3%): PE / NetProfit_Growth_TTM. <0.5→10, 1.0→7, 1.5→4, 2.0→1.

### Outlook (35%) — triển vọng định tính (từ AI đọc báo cáo CTCK)

- **Triển vọng 1 năm** (20%): điểm 1-10 dựa trên dự phóng EPS/LNST 12 tháng tới.
- **Triển vọng 3 năm** (10%): CAGR + moat + xu hướng ngành.
- **Revision tuần** (5%): so sánh outlook tuần này vs tuần trước. +2 điểm = leading indicator mạnh.

### Cash flow & Momentum (15%)

- **Foreign room** (5%): room ngoại còn lại. <0.5%→3, <5%→4.5, <20%→6.5, <40%→7.5.
- **Momentum** (7%): blend Returns 1M/3M/6M + RSI(14). Sweet spot RSI 40-60. Penalize spikes >10%/tuần và overextension >25%/3M.
- **Breakout** (3%): bonus 8-10 nếu vừa break sau ≥30 ngày tích lũy + volume >1.5x.

### Upside (5%)

- Tính từ `Target_Price_Avg` (CTCK consensus) thay vì single-source. Map upside vào điểm 1-10.

### Lynch multiplier (×0.75 đến ×1.10)

Áp dụng SAU base score:

| Category | Điều kiện | Multiplier |
|----------|-----------|-----------:|
| **Cyclical** | Margin <15% + (TTM<-20% hoặc 5Y<0) | ×1.10 (near trough) |
| **Cyclical** | Margin >25% + TTM>40% + PE<7 | ×0.75 (near peak ⚠) |
| **Fast** | 5Y CAGR ≥25% + TTM ≥20% | ×1.08 |
| **Stalwart** | PE >25 | ×0.92 |
| **Slow** | DivYield ≥5% | ×1.05 |
| **Slow** | DivYield <3% | ×0.85 |
| **Asset** | P/B <0.7 | ×1.10 |
| **Turnaround** | TTM growth >100% | ×1.05 |

### Filter & soft penalty (tuned cho portfolio ~1B VND, horizon 1-2 năm)

**Universe filter** (apply 1 lần ở `update_companies.py`, quarterly):

Mã không đủ tiêu chuẩn **không vào pipeline** — không fetch data, không scoring, không hiện trong báo cáo. Tiết kiệm API calls + AI cost cho mã không thể giao dịch.

| Điều kiện | Mặc định | Vị trí |
|-----------|---------:|--------|
| Book equity ≥ | **1.000 tỷ VND** | `min_equity` |
| Avg trading value 10D ≥ | **100M VND/ngày** | `min_volume` |
| Free float ≥ | **2%** | `min_free_float` |

> Tune cho portfolio khác: sửa params trong [simple/update_companies.py](simple/update_companies.py).
> - 100M-500M portfolio: `min_volume=50, min_free_float=1`
> - 1B portfolio (default): `min_volume=100, min_free_float=2`
> - >5B portfolio: `min_volume=500, min_free_float=5`

**Soft penalty** trên total_score (mã ở universe nhưng khó giao dịch):

| Điều kiện | Multiplier | Lý do |
|-----------|-----------:|-------|
| Liquidity < 1B VND/ngày | ×0.92 | Position 100M mất nhiều ngày để vào/ra |
| Liquidity 1B-3B VND/ngày | ×0.97 | Đủ cho position nhỏ (<50M) |
| Free float < 5% | ×0.90 | DN nhà nước/holding sở hữu phần lớn |
| Free float 5-10% | ×0.95 | State-owned / strategic shareholders |
| Foreign room < 0.1% | ×0.92 | Đã kín room — không có upside từ dòng tiền NN |
| Foreign room 0.1-0.5% | ×0.95 | Sắp kín room ngoại |

**Defensive Tier X** (rare): mã có liquidity sụp đổ giữa quý (<10M VND/ngày) — có thể bị halt giao dịch — đẩy về tier X.

> Tune soft thresholds: sửa `SOFT_LIQUIDITY_TIERS`, `SOFT_FREE_FLOAT_TIERS`, `SOFT_FOREIGN_ROOM_TIERS` ở đầu hàm `apply_tradability_filters()` trong [simple/generate_report_vn.py](simple/generate_report_vn.py).

### Tier

| Tier | Tổng điểm | Ý nghĩa |
|------|----------:|---------|
| **S** | ≥ 8.0 | Hấp dẫn nhất |
| **A** | 7.0–7.9 | Tốt |
| **B** | 6.0–6.9 | Trung bình khá |
| **C** | 5.0–5.9 | Trung bình |
| **D** | < 5.0 | Kém hấp dẫn |
| **X** | (filter) | Loại do thanh khoản/free float thấp |

---

## Phân loại Peter Lynch

Theo "One Up On Wall Street", mỗi loại doanh nghiệp có tiêu chí đầu tư khác nhau. Hệ thống tự phân loại bằng rule-based dựa trên `5Y CAGR`, `TTM growth`, `ROE`, `DivYield`, `P/B`, `sector`.

| Category | Đặc điểm | Tiêu chí "tốt" | Cảnh báo |
|----------|----------|----------------|----------|
| 🚀 **Fast Grower** | EPS 5Y CAGR ≥20% | PEG <1, runway dài | Khi tăng trưởng chậm lại |
| 🏛️ **Stalwart** | Growth 8-15%, ROE>12%, large cap | PE hợp lý, ROE đều | PE >25 → overpaying |
| 🐢 **Slow Grower** | Growth <8%, có cổ tức | DivYield ≥5% | Cắt cổ tức |
| 🔄 **Cyclical** | Sector chu kỳ + earnings volatility | **Mua khi margin/PE thấp** (đáy) | **Bán khi margin/PE cao** (đỉnh) |
| 🩹 **Turnaround** | TTM growth >80% từ đáy | Recent execution | Pre-empted by market |
| 💎 **Asset Play** | P/B <0.9 (không phải bank) | Tài sản ngầm > market cap | Khi pháp lý phức tạp |

> Người dùng có thể **override** classification trong `companies_qualitative.csv` (cột `Lynch_Override`), ví dụ DN có quỹ đất ngầm rất lớn nhưng P/B chưa < 1.

---

## Cấu trúc thư mục

```
stock-guess-system/
├── README.md                           ← bạn đang xem
├── Makefile                            ← daily/weekly/biweekly/quarterly targets
├── requirements.txt
│
├── attribute_finder/
│   ├── resources.py                    ← API wrappers (vnstock + Simplize)
│   └── constant.py
│
├── simple/
│   ├── companies.json                  ← Universe (refresh quý)
│   ├── main.py                         ← Daily: giá, RSI, momentum, breakout
│   ├── update_companies.py             ← Quarterly: refresh universe
│   ├── update_fundamentals.py          ← Weekly: fundamentals + VN-specific
│   ├── classify_lynch.py               ← Weekly: phân loại Lynch (rule-based)
│   ├── generate_report_vn.py           ← Scoring engine + báo cáo MD (auto-save snapshot)
│   ├── data/
│   │   ├── .cache/                     ← Daily fetch cache (gitignored)
│   │   └── .cache_fundamental/         ← Weekly fetch cache (gitignored)
│   └── docs/
│       └── stock_analysis_report_vn.md ← Báo cáo (regenerated)
│
├── analyze/                            ← AI layer (báo cáo CTCK + outlook)
│   ├── fetch_simplize_full.py          ← Download báo cáo CTCK
│   ├── docs/
│   │   ├── update_qualitative_prompt.md ← Hướng dẫn AI biweekly outlook
│   │   ├── lynch_review_prompt.md       ← Hướng dẫn AI quarterly Lynch override
│   │   ├── cycle_position_prompt.md     ← Hướng dẫn AI biweekly cycle position
│   │   └── analyze_vn.md
│   └── data/
│       └── reports/                    ← PDF cache + manifest (gitignored)
│
└── data/                               ← Output dùng chung
    ├── companies_insight.csv           ← Phase 0 (daily)
    ├── companies_fundamental.csv       ← Phase 1+2 (weekly)
    ├── companies_qualitative.csv       ← Phase 4 (biweekly via AI)
    ├── companies_lynch.csv             ← Lynch classification (weekly)
    ├── stock_analysis_output_vn.csv    ← Output xếp hạng
    └── snapshots/                      ← Phase 5 (weekly snapshots, 52w retention)
        ├── 2026-W17.csv
        └── 2026-W18.csv
```

---

## Dữ liệu đầu vào

### `data/companies_insight.csv` (daily, **~180 mã** — active universe)

| Cột | Nguồn | Mô tả |
|-----|-------|-------|
| `P/E`, `P/B` | Simplize summary | Latest TTM |
| `Fund` | vnstock fund holdings | Số fund đang nắm giữ |
| `Analysis` | Simplize CTCK reports | Weighted target price (half-life 90d) |
| `Current Price` | KBS price board | |
| `Return 1W/1M/3M/6M`, `RSI 14` | Tính từ price history | |
| `Foreign Own %` | VCI Company.overview (`foreigner_percentage`) | Tỷ lệ sở hữu khối ngoại hiện tại |
| `Delta MA 200` | Tính từ price history | (price - MA200) / MA200 |
| `Predict Upside` | Analysis vs Current Price | |
| `Breakout`, `Consolidation Days`, `Volume Ratio` | Pattern detection (≥30d tích lũy + volume >1.5x) | |

### `data/companies_fundamental.csv` (weekly, **~400 mã** — tracked universe)

Hơn 60 cột. Các cột quan trọng:

- **Profitability**: `ROE_TTM`, `ROA_TTM`, `Gross_Margin`, `Net_Margin`, `EBITDA_Margin`
- **Growth**: `Revenue_Growth_TTM`, `NetProfit_Growth_TTM`, `Revenue_5Y_CAGR`, `NetProfit_5Y_CAGR`
- **Leverage**: `Debt_to_Equity`, `Liab_to_Assets`, `Current_Ratio`, `Interest_Coverage`
- **Cash flow quality**: `CFO_to_Assets`, `CFO_to_Equity`, `CFO_to_Operating_Income`
- **Valuation**: `EV_EBITDA`, `Beta`, `Dividend_Yield`, `EPS_TTM`, `BVPS`
- **Market structure (VN-specific)**: `Market_Cap`, `Free_Float_Pct`, `Foreign_Pct`, `Foreign_Max_Pct`, `Foreign_Room_Remaining_Pct`, `Avg_Match_Value_1M_VND`
- **Analyst consensus**: `Buy_Count`, `Hold_Count`, `Sell_Count`, `Target_Price_Avg/High/Low`, `Recommendation_Count`
- **Quality scores Simplize** (1=best, 5=worst): `Quality_Score_SP`, `Financial_Health_SP`, `Growth_Score_SP`, `Valuation_Score_SP`, `Dividend_Score_SP`

### `data/companies_qualitative.csv` (biweekly, AI, **~180 mã** — active universe)

| Cột | Mô tả |
|-----|-------|
| `Ticker`, `Sector` | Mã + ngành (Vietnamese) |
| `Outlook_1Y`, `Outlook_3Y` | 1-10, dựa trên dự phóng EPS từ báo cáo CTCK |
| `Growth_Drivers`, `Key_Risks` | Mỗi cột 2-4 mục, ngăn cách `;` |
| `Lynch_Override` (optional) | `Fast` / `Stalwart` / `Slow` / `Cyclical` / `Turnaround` / `Asset` — nếu rule-based phân loại sai |
| `Lynch_Reason` (optional) | Lý do override |
| `Cycle_Position` (optional, chỉ Cyclical) | `Trough` / `Early` / `Mid` / `Late` / `Peak` |
| `EPS_Forecast_2026` (optional) | EPS dự phóng (VND) |

### `data/companies_lynch.csv` (weekly, rule-based, **~400 mã** — tracked universe)

| Cột | Mô tả |
|-----|-------|
| `Lynch_Category` | Tự phân loại từ data sẵn có |
| `Reason` | Lý do (ngắn gọn) |

---

## Triển khai và mở rộng

### Quy trình AI biweekly chi tiết

Xem [analyze/docs/update_qualitative_prompt.md](analyze/docs/update_qualitative_prompt.md). Tóm tắt:

1. `fetch_simplize_full.py` — incremental download báo cáo CTCK (cache PDF persistent)
2. Chia 168 mã thành 4 batch (~42 mã/batch)
3. Chạy 4 AI agents song song, mỗi agent đọc PDF + chấm điểm theo thang
4. Merge output → `data/companies_qualitative.csv`
5. Re-run `make report` để sinh báo cáo mới

### AI có thể mở rộng cho

- **Cycle position** cho Cyclical: AI đọc inventory, capacity utilization, giá hàng hóa → đưa ra `Trough/Early/Mid/Late/Peak`.
- **Quality of Earnings flags**: phát hiện doanh thu tăng nhưng cash flow giảm, công nợ phình to, ...
- **Narrative shift detection**: so sánh outlook tuần này vs tuần trước (CTCK đang upgrade hay downgrade?).
- **Catalyst calendar**: trích lịch ĐHCĐ, BCTC, sự kiện 6 tháng tới từ báo cáo.

### Mở rộng scoring engine

`simple/generate_report_vn.py` — chỉnh `WEIGHTS` dict để re-tune. Lưu ý tổng phải = 1.0 (assertion sẽ fail nếu sai).

```python
WEIGHTS = {
    'q_roe': 0.07, 'q_growth': 0.07, ...
    'o_1y': 0.20, 'o_3y': 0.10, 'o_revision': 0.05,
    ...
}
```

### Override Lynch category

Khi rule-based phân loại sai (ví dụ DN BĐS có quỹ đất giá trị > market cap nhưng P/B chưa <1), thêm cột `Lynch_Override` vào `companies_qualitative.csv`:

```csv
Ticker,Sector,Outlook_1Y,Outlook_3Y,Growth_Drivers,Key_Risks,Lynch_Override,Lynch_Reason,Cycle_Position
HPG,Thép,7,7,Sản lượng +12%; biên LNG cải thiện,Giá thép TQ; biên mỏng,Cyclical,,Late
NLG,Bất động sản,6,7,Quỹ đất 7M m² > market cap,Pháp lý chậm,Asset,Quỹ đất ngầm lớn,
```

---

## Troubleshooting

| Vấn đề | Giải pháp |
|--------|-----------|
| 429 Too Many Requests | Set `HTTPS_PROXY` hoặc `PROXY_LIST`. Cache hôm nay sẽ được reuse — chạy lại để tiếp tục. |
| `companies_fundamental.csv missing` | Chạy `make fundamentals` trước |
| Outlook = N/A cho nhiều mã | Chạy AI batch process (xem biweekly workflow) |
| Lynch = Unknown | Mã thiếu `NetProfit_5Y_CAGR` hoặc `NetProfit_Growth_TTM`. Fundamentals chưa đủ. |
| Score Revision = 0 cho mọi mã | Chưa có snapshot tuần trước. Snapshot tự lưu sau mỗi `make report` — tuần sau sẽ có Δ. |
| Cache stale | `make clean-cache` rồi chạy lại |

---

## Convention ngôn ngữ

Hệ thống dùng song ngữ có chủ đích — không phải lẫn lộn:

| Layer | Ngôn ngữ | Lý do |
|-------|----------|-------|
| **CSV column names** (`ROE_TTM`, `Foreign_Room_Remaining_Pct`, `Outlook_1Y`) | English | Chuẩn data engineering, AI tools/code dễ xử lý |
| **Lynch categories** (Fast/Stalwart/Cyclical/Slow/Turnaround/Asset) | English | Technical terms, chuẩn quốc tế |
| **Cycle positions** (Trough/Early/Mid/Late/Peak) | English | Same |
| **Tier** (S/A/B/C/D/X) | English | Standard rating notation |
| **Sector raw** (trong fundamental.csv: `Sector_VCI`) | English | VCI API trả English; scoring engine grouping dùng cái này |
| **Sector display** (báo cáo MD) | Vietnamese | User-friendly, dễ đọc |
| **Báo cáo MD prose, headers** | Vietnamese | User-facing |
| **Code comments / docstrings** | English | Convention Python |
| **AI prompts** | Vietnamese chính + English technical terms | Match VI user + EN data |

Translation map ở [generate_report_vn.py:78](simple/generate_report_vn.py#L78) (`SECTOR_VI` dict). Thêm sector mới vào dict này khi VCI cập nhật taxonomy.

---

## Disclaimer

Hệ thống này:
- **Không** là khuyến nghị mua/bán cổ phiếu.
- Sử dụng dữ liệu công khai từ vnstock và Simplize.vn.
- Outlook định tính dựa trên báo cáo của CTCK (MBS, ACBS, VietCap, Shinhan, MASVN, FPTS...).
- Có thể bị lỗi do API thay đổi, dữ liệu missing, hoặc outlier không xử lý.

**Quyết định đầu tư là trách nhiệm cá nhân.** Hãy đọc trực tiếp báo cáo CTCK + BCTC trước khi đưa ra quyết định.
