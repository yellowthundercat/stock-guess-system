# Backtest Phase 3 — Full system validation

**Tạo ngày**: 2026-05-01  
**Cập nhật**: 2026-05-01 (thêm snapshot schema, tune params đầy đủ)  
**Dự kiến chạy**: 2026-11-01 trở đi (sau 6 tháng tích lũy snapshot)

## Bối cảnh — vì sao có doc này

**Mục tiêu portfolio**: CAGR tuyệt đối **15-20%/năm** (không phải beat thị trường).

Phase 1 (chạy 2026-05-01) đã backtest **technical-only** trên 3 năm price history.
**Kết quả: ĐẠT mục tiêu** với CAGR +17.61% (trong band 15-20%).

```
 KẾT QUẢ Phase 1:    CAGR +17.61%   →   ✓ ĐẠT
                     Sharpe 0.58, Max DD -16.10%, Win rate 54% tháng dương
                     Turnover 72%/month (cao — signals noisy)

 Tham chiếu:         Equal-weight universe mean   CAGR +19.45%  ← bị lệch bởi outliers
                     Equal-weight universe median  CAGR  +4.43%  ← "cổ phiếu trung bình"
                     Universe bỏ top-10 outliers   CAGR +16.12%  ← passive realistic
                     VN-Index*                     CAGR +20.54%
                     * méo bởi nhóm VIC — không dùng làm benchmark chính

 ⚠ Universe mean (+19.45%) BỊ LỆCh mạnh bởi GEE (+1124%), VIC (+723%), BFC (+368%)...
   Median-based universe chỉ +4.43% — đây mới là return của "cổ phiếu trung bình".
   Strategy +17.61% đạt được mà KHÔNG cần pick GEE hay VIC (cả 2 đều ngoài top-20).
   → So sánh thực tế: strategy (+17.61%) vs passive realistic (+16.12%) = +1.49% alpha.
```

Phase 3 cần answer: **liệu AI/qualitative layer có giúp đạt target ổn định hơn**
(higher Sharpe, lower DD, lower turnover) — chứ không phải "có alpha vs index".

Phase 1 không backtest được fundamentals/AI layer vì:
- vnstock chỉ trả về **4 quý gần nhất** cho `Finance.ratio()` — không backfill được
  P/E, ROE, Growth historical 3 năm
- Outlook/Catalyst/Risk/Cycle là AI-generated point-in-time, không có history khi chạy lần đầu

→ Phase 3 cần **đợi data tích lũy** từ snapshot system.

## Giả thiết cần kiểm chứng

Mục tiêu thực sự: **đạt CAGR ≥ 15% với upside potential cao** (user 27 tuổi, risk-tolerant —
sẵn sàng chịu vol cao để có upside, không cần ổn định).

**H1 (chính)**: AI layer giúp BẮN UPSIDE CAO HƠN — Phase 1 đã đạt 17.61%; Phase 3 phải:
- CAGR ≥ 22% (rõ rệt hơn baseline, justify AI cost)
- Concentrated picks (top-10 thay vì top-20) bắn cao hơn nữa
- Win rate ≥ 55% là OK (vol cao chấp nhận được)
- Max DD ≤ -25% acceptable (long horizon recover được)

**H2**: Trong qualitative layer, **Catalyst_Score** đóng góp upside nhiều nhất — bắt được
event-driven moves (FPT/AI, VIC/EV, HVN/oil-recovery) trước thị trường price-in.

**H3**: **Cycle_Position cho Cyclical** giúp tránh Peak (drag down) — không phải để giảm vol
mà để tránh stocks structurally đi xuống multi-year (HPG sau peak 2021).

Nếu H1 sai (AI không bắn được CAGR cao hơn baseline) → AI không justify cost $10-20/biweekly
→ cân nhắc:
- Giản lược: chỉ giữ AI cho Cyclical (Cycle_Position) + catalysts ngắn hạn (≤6 tháng)
- Bỏ hoàn toàn: equal-weight universe Phase 1 đã +19.45% — đủ target
  Hoặc concentrated technical (top-10 thay vì top-20) — chưa test, có thể cao hơn

## Tiền điều kiện — kiểm tra ready

Trước khi chạy Phase 3, verify:

```bash
# 1. Snapshot count
ls simple/data/snapshots/*.csv | wc -l    # phải ≥ 26 (tương đương 6 tháng)

# 2. Coverage liên tục — không có tuần bị skip
ls simple/data/snapshots/ | sort

# 3. Snapshot schema đầy đủ (từ 2026-W18 trở đi có 60 cột)
head -1 simple/data/snapshots/2026-W19.csv | tr ',' '\n' | grep -E "Return [136]|O 1Y Score|Free Float|Gross Margin"
# Phải có: Return 1M, Return 3M, Return 6M, O 1Y Score, Free Float %, Gross Margin
# Snapshot W18 (2026-05-01) THIẾU các cột này — chỉ dùng từ W19 trở đi cho Phase 3
```

**Minimum**: 26 weekly snapshots × 168 stocks = ~4.4k stock-week observations.  
**Tốt hơn**: 52 weeks (1 năm full) — đủ để có pattern theo mùa và cycle.

Nếu < 26 snapshots:
- Lùi Phase 3 lại 3 tháng nữa
- Ghi chú lý do vào doc này

## Snapshot schema (từ 2026-W19)

60 cột, chia nhóm:

| Nhóm | Cột | Dùng cho Phase 3 |
|------|-----|-----------------|
| Identity | Ticker, Sector, Lynch, Cycle | Lynch/Cycle aware scoring |
| Verdict | Tier, Total Score, Score Revision | Outcome tracking |
| Price | Current Price, Target Price Avg, Upside % | Upside scoring |
| Outlook | Outlook 1Y, Outlook 3Y, EPS Growth %, Outlook Revision | Weight tuning |
| Catalyst/Risk | Catalyst Score, Catalyst Reason, Risk Score, Risk Reason | H2 test |
| Valuation | P/E, P/B, PEG Score | Valuation sub-score tuning |
| Story | Growth Drivers, Key Risks, Flags, Alert, Alert Reason | Alert threshold tuning |
| Tradability | Market Cap, Liquidity, Foreign Room, **Free Float %**, **Gross Margin**, **Net Margin** | Soft-penalty tuning (Fix C) |
| Fundamentals | ROE TTM, NetProfit 5Y CAGR, NetProfit Growth TTM, D/E, Dividend Yield | Quality tuning |
| Score breakdown | Base Score, Lynch Mult, Divergence Mult, **O 1Y Score**, Q*, V*, M* | Re-scoring w/ new weights (Fix B) |
| **Raw returns** | **Return 1W, 1M, 3M, 6M** | Divergence/alert threshold tuning (Fix A) |
| Consensus | Buy, Hold, Sell | Analyst cap tuning |

**Quan trọng — `O 1Y Score` vs `Outlook 1Y`:**
- `Outlook 1Y` = raw AI score (1-10)
- `O 1Y Score` = score đã qua cycle-adjustment + analyst cap. Đây là input thực vào total_score:
  - Cyclical: `CYCLE_SCORE[cycle_pos]` (Trough=9, Early=8, Mid=6, Late=4, Peak=2)
  - Non-cyclical: `outlook_1y` với các cap (no-buy → ≤7, sell-majority → ≤5, v.v.)
- Phase 3 dùng `O 1Y Score` trực tiếp để tránh re-implement logic adjustment.

## Tất cả parameters có thể tune

### Group 1 — WEIGHTS (21 params)

Định nghĩa trong `generate_report_vn.py::WEIGHTS`. Tất cả sub-scores đã stored trong snapshot
→ **fully reconstructable**: `new_total = sum(WEIGHTS[k] * snap[col] for k, col in mapping)`

```
Quality (22%):   q_roe=0.06, q_growth=0.06, q_margin=0.04, q_debt=0.03, q_dividend=0.02, q_liquidity=0.01
Valuation (18%): v_pe_sector=0.07, v_pe_history=0.04, v_pb=0.04, v_peg=0.03
Outlook (25%):   o_1y=0.13, o_3y=0.08, o_revision=0.04
Catalyst/Risk (13%): catalyst=0.08, risk=0.05
Momentum (17%):  m_foreign=0.04, m_momentum=0.08, m_breakout=0.03, m_relative=0.02
Upside (5%):     upside=0.05
```

**Phase 3 grid** (từ plan cũ):
```bash
--weight-outlook  0.20,0.25,0.30   # o_1y + o_3y combined
--weight-catalyst 0.05,0.08,0.12
```

### Group 2 — CYCLE_SCORE (5 params) — Fix B

Module-level constant trong `generate_report_vn.py`:
```python
CYCLE_SCORE = {'Trough': 9.0, 'Early': 8.0, 'Mid': 6.0, 'Late': 4.0, 'Peak': 2.0}
```

Phase 3 import trực tiếp: `from generate_report_vn import CYCLE_SCORE`  
Snapshot lưu `Cycle` (position) + `O 1Y Score` (computed) → reconstructable.

**Phase 3 grid** (mới — chưa có trong plan cũ):
```bash
--cycle-score-trough 8.0,9.0,10.0
--cycle-score-peak   1.0,2.0,3.0
```

### Group 3 — Lynch Multipliers (8 params)

Hardcoded trong `apply_lynch_adjustments()`. Snapshot lưu `Lynch Mult` (final value) và
`Base Score` → `alt_total = base_score * new_lynch_mult * divergence_mult`.

```
Cyclical Trough: ×1.12    Cyclical Early: ×1.08
Cyclical Late:   ×0.90    Cyclical Peak:  ×0.75
Cyclical heuristic trough (fallback): ×1.05
Cyclical heuristic peak  (fallback):  ×0.80
Fast Grower (5Y CAGR≥25% + TTM≥20%): ×1.08
Stalwart PE>25: ×0.92
Slow DivYield≥5%: ×1.05 | DivYield<3%: ×0.85
Asset P/B<0.7: ×1.10
Turnaround TTM>100%: ×1.05
```

**Phase 3 grid** (từ plan cũ):
```bash
--cycle-mult-trough 1.05,1.10,1.20
--cycle-mult-peak   0.75,0.85,0.90
```

### Group 4 — TIER_THRESHOLDS (3 params)

```python
TIER_THRESHOLDS = [(8.0, 'S'), (7.0, 'A'), (5.5, 'B'), (0.0, 'C')]
```

Snapshot lưu `Total Score` → re-classify với bất kỳ threshold nào.

**Phase 3 grid** (từ plan cũ):
```bash
--tier-s-threshold 7.0,7.5,8.0
--tier-a-threshold 6.0,6.5,7.0
```

### Group 5 — Divergence Detector thresholds (6 params) — Fix A (mới)

`apply_divergence_detector()` — cần raw returns từ snapshot (đã có từ W19):

```python
# Analyst-market divergence
outlook_1y >= 8 AND return_6m < -0.20  → ×0.85   # "strong divergence"
outlook_1y >= 8 AND return_6m < -0.10  → ×0.92   # "divergence"

# Catalyst-Risk convergence
catalyst >= 8 AND structural_risk <= 4  → ×0.93

# Conviction bonus
outlook_1y >= 8 AND catalyst >= 7 AND return_3m > 0.10  → ×1.05

# Story bear
structural_risk <= 3 AND return_6m < -0.10  → ×0.90
```

**Phase 3 grid** (mới):
```bash
--divergence-r6m-strong -0.25,-0.20,-0.15   # threshold "strong" analyst-market divergence
--divergence-r6m-mild   -0.15,-0.10,-0.05
--conviction-r3m        0.05,0.10,0.15      # threshold return_3m cho conviction bonus
```

### Group 6 — Alert thresholds (4 params) — Fix A (mới)

`compute_alerts()` — cần raw returns:

```python
# STOP LOSS: fresh reversal
return_3m > 0 AND return_1m < -0.05 AND max(R3M,R6M) > 0.20

# WATCH: early warning
return_3m > 0 AND return_1m < -0.03 AND max(R3M,R6M) > 0.20
return_3m > 0 AND return_1m < 0    AND max(R3M,R6M) > 0.30
return_1w < -0.07
```

Phase 3 không tune alert trong grid search (alert là action signal, không phải score component).
Nhưng raw returns trong snapshot cho phép **phân tích sau** xem alert có correlate với
forward return âm không → validation riêng, không cần grid.

### Group 7 — Soft Penalty Tiers (3 × 2 params) — Fix C (mới)

Cần `Free Float %`, `Gross Margin` trong snapshot (đã có từ W19):

```python
SOFT_LIQUIDITY_TIERS:    < 1B VND/day → ×0.92 | < 3B → ×0.97
SOFT_FREE_FLOAT_TIERS:   < 5%  → ×0.90         | < 10% → ×0.95
SOFT_FOREIGN_ROOM_TIERS: < 0.1% → ×0.92        | < 0.5% → ×0.95
```

Snapshot lưu `Liquidity (B VND/day)` (đủ precision 0.1B), `Free Float %`, `Foreign Room`.  
**Phase 3 grid** (optional — ít impact):
```bash
--liq-hard-thresh 0.5,1.0,2.0    # B VND/day
--ff-hard-thresh  3.0,5.0,10.0   # free float %
```

## Workflow chi tiết

### Bước 1: Refresh price cache

```bash
make clean-backtest
make backtest-fetch          # ~3-5 phút
```

Phase 1 baseline cũng phải re-run sau khi cache mới:

```bash
python simple/backtest.py run --years 3 --output data/backtest_phase1_2026Q4.csv
```

### Bước 2: Implement `score_at_phase3()`

Extend `simple/backtest.py`. Key logic:

```python
from generate_report_vn import WEIGHTS, CYCLE_SCORE, TIER_THRESHOLDS

def score_at_phase3(t, snapshots, weights=None, cycle_mult=None, cycle_score=None):
    """Point-in-time scoring từ snapshot. Không lookahead: chỉ dùng snap ≤ t-7days."""
    snap = find_snapshot_at_or_before(snapshots, t, lag_days=7)
    if snap is None: return None

    w = weights or WEIGHTS

    # O 1Y Score đã baked cycle-adjustment + analyst cap — dùng trực tiếp
    o_1y = float(snap['O 1Y Score'] or 5)

    # Nếu tune CYCLE_SCORE, phải override o_1y cho Cyclical
    if cycle_score and snap['Lynch'].rstrip('*') == 'Cyclical' and snap['Cycle']:
        o_1y = cycle_score.get(snap['Cycle'], o_1y)

    base = (
        float(snap['Q ROE'])      * w['q_roe']     +
        float(snap['Q Growth'])   * w['q_growth']  +
        float(snap['Q Margin'])   * w['q_margin']  +
        float(snap['Q Debt'])     * w['q_debt']    +
        float(snap['Q Liquidity'])* w['q_liquidity']+
        float(snap['V PE Sector'])* w['v_pe_sector']+
        float(snap['V PB'])       * w['v_pb']      +
        float(snap['PEG Score'])  * w['v_peg']     +
        o_1y                      * w['o_1y']      +
        float(snap['Outlook 3Y'] or 5) * w['o_3y'] +
        float(snap['Catalyst Score'] or 5) * w['catalyst'] +
        float(snap['Risk Score'] or 5)    * w['risk']      +
        float(snap['M Foreign'])  * w['m_foreign'] +
        float(snap['M Momentum']) * w['m_momentum']+
        float(snap['M Breakout']) * w['m_breakout']+
        float(snap['M Relative']) * w['m_relative']+
        float(snap['Upside %'] or 0) * w.get('upside', 0.05)  # re-score upside từ %
    )

    lynch_mult = float(snap['Lynch Mult'])
    if cycle_mult:
        cycle_pos = snap['Cycle']
        base_mult = {'Trough': 1.12, 'Early': 1.08, 'Late': 0.90, 'Peak': 0.75}.get(cycle_pos, 1.0)
        if base_mult != 1.0:
            lynch_mult = lynch_mult / base_mult * cycle_mult.get(cycle_pos, base_mult)

    div_mult = float(snap['Divergence Mult'])
    # Để tune divergence thresholds, cần re-compute từ Return 3M/6M:
    # div_mult = recompute_divergence(snap, new_thresholds)  # optional

    total = max(1.0, min(10.0, base * lynch_mult * div_mult))
    return total
```

**Lưu ý upside scoring**: snapshot lưu `Upside %` dạng số (vd `18.50`), cần convert:
`up = float(snap['Upside %']) / 100` rồi `upside_s = clamp(5.0 + up * 12.0)`.

### Bước 3: Multi-strategy backtest

| Strategy | Sub-scores dùng | Mục đích |
|----------|----------------|----------|
| `phase1_tech` | momentum + breakout + relative | Baseline (Phase 1) |
| `phase3_outlook` | + O 1Y Score + Outlook_3Y | Test edge của AI outlook |
| `phase3_full` | tất cả sub-scores | Full system |
| `phase3_cyclical_only` | Cycle_Position cho Cyclical, technical cho rest | Test H3 |

```bash
python simple/backtest.py run \
    --strategy phase1_tech phase3_outlook phase3_full phase3_cyclical_only \
    --output data/backtest_phase3.csv
```

### Bước 4: Grid search (chỉ khi phase3_full có alpha)

Walk-forward: train 18 tháng → test 6 tháng → roll. Optimize **Sharpe + (-MaxDD)**, không chỉ CAGR.

```bash
python simple/backtest.py grid \
    --weight-outlook    0.20,0.25,0.30 \
    --weight-catalyst   0.05,0.08,0.12 \
    --cycle-score-trough 8.0,9.0,10.0 \
    --cycle-score-peak   1.0,2.0,3.0  \
    --cycle-mult-trough 1.05,1.10,1.20 \
    --cycle-mult-peak   0.75,0.85,0.90 \
    --tier-s-threshold  7.0,7.5,8.0   \
    --divergence-r6m-strong -0.25,-0.20,-0.15
```

### Bước 5: Analyze & decide

| Criteria | Phase 1 baseline | Phase 3 phải đạt để worth it |
|----------|-----------------|------------------------------|
| CAGR (PRIMARY) | +17.61% | **≥ 22%** (justify AI cost $10-20/biweekly) |
| vs passive realistic | +1.49% vs +16.12% | **≥ +4%** alpha vs universe bỏ top-10 |
| Max DD | -16.10% | ≥ -25% (chấp nhận được) |
| Sharpe | 0.58 | ≥ 0.50 (đủ — không cần cao) |
| Win rate | 54% | ≥ 50% (vol cao OK) |

Decision rule:
- **CAGR ≥ 22%** → AI worth it, giữ full workflow
- **CAGR 18-22%** → giữ một phần: chỉ Catalyst (H2) + Cycle Peak avoidance (H3)
- **CAGR < 18%** → bỏ AI, thử **concentrated technical** (top-10) trước
- **`phase3_cyclical_only` ≈ `phase3_full`** → H3 đúng, focus Cyclical, simplify rest

**Lưu ý khi đọc kết quả Phase 3**: nếu universe mean tiếp tục bị kéo bởi 2-3 outliers,
dùng **universe bỏ top-10** làm benchmark chính. Tránh kết luận "thua universe" khi
thực chất thua do 5 mã outlier mà strategy không pick.

KHÔNG dùng Sharpe làm criterion chính. User accept vol cao nếu CAGR cao.

## Caveats — phải nhớ

1. **Survivorship bias**: universe 168 mã hiện tại đã filtered (>1000B equity, >100M vol).
   Stocks delisted không có trong cache → strategy sẽ "may mắn" không pick được loser.
   → Cách giảm: dùng universe lớn hơn (VN100 historical) cho Phase 3.

2. **Look-ahead bias**: snapshot week N được lưu vào cuối tuần N (Saturday).
   Khi backtest tại date T, chỉ dùng snapshot có `iso_week ≤ T - 7 days` để safe.

3. **Snapshot Outlook/Catalyst là AI ở thời điểm đó** — có thể có sai sót nhưng đó
   chính là tín hiệu thực mà system tạo ra. Không "fix" sai sót retroactively.

4. **Transaction cost với portfolio nhỏ (~1B)**: phí thực tế ~0.15% + tax 0.1% sell
   ≈ 0.25% per round-trip cho stocks active. Backtest dùng 0.40% round-trip để
   conservative. Slippage trên midcap có thể thêm 0.2-0.5% — không model trong Phase 3.

5. **Benchmark hierarchy** (từ xấu đến tốt):
   - ❌ VN-Index: market-cap weighted, méo bởi VIC group — không dùng
   - ⚠ Equal-weight universe mean (+19.45%): bị lệch bởi outliers (GEE +1124%, VIC +723%)
     — chỉ 5/172 stocks có >5%/tháng, nhưng kéo mean lên +15% so với median
   - ✓ Universe bỏ top-10 (+16.12%): passive realistic — benchmark chính cho Phase 3
   - ✓ Universe median (+4.43%): return của "cổ phiếu trung bình" — floor reference
   - ✓ **Target tuyệt đối 15-20%**: quan trọng nhất

   **Reframe kết quả Phase 1**: strategy +17.61% không "thua" universe +19.45%.
   Strategy đạt +17.61% mà không pick GEE/VIC (cả 2 ranked >90 do technical penalty).
   So với passive realistic (+16.12%) → strategy có +1.49% alpha thực.

6. **`O 1Y Score` ≠ `Outlook 1Y`** (mới từ W19): dùng `O 1Y Score` cho Phase 3 scoring,
   không dùng `Outlook 1Y` raw. Với Cyclical, `O 1Y Score` phản ánh `CYCLE_SCORE[position]`,
   không phải AI outlook score.

7. **Snapshot W18 (2026-05-01) thiếu schema mới**: các cột `Return 1M/3M/6M`,
   `O 1Y Score`, `Free Float %`, `Gross Margin`, `Net Margin` chỉ có từ W19 trở đi.
   Phase 3 cần filter: chỉ dùng snapshots có đủ schema.

## Công việc cần làm trước khi chạy

- [ ] Verify snapshot count ≥ 26 (xem command ở Tiền điều kiện)
- [ ] Verify snapshot schema từ W19 có đủ 60 cột mới
- [ ] Code `score_at_phase3()` trong `simple/backtest.py` (dùng template ở Bước 2)
- [ ] Thêm benchmark `equal_weight_universe` vào `backtest.py`
- [ ] Update `backtest.py` để hỗ trợ `--strategy` và `--grid` flags
- [ ] Quyết định universe historical (giữ 168 hiện tại hay mở rộng VN100 ngày 2023-05)

## Estimated effort

- Code mở rộng: 4-6 giờ
- Run Phase 3: 5-10 phút (cache đã có)
- Grid search: 20-30 phút
- Analysis + decision: 1-2 giờ

**Total**: 1 ngày work nếu data ready.

## File liên quan

- [simple/backtest.py](../backtest.py) — Phase 1 implementation, sẽ extend
- [simple/generate_report_vn.py](../generate_report_vn.py) — production scoring (CYCLE_SCORE, WEIGHTS, TIER_THRESHOLDS export)
- [simple/data/snapshots/](../data/snapshots/) — weekly auto-saved CSVs (input); schema đầy đủ từ W19
- [simple/data/.cache_backtest/](../data/.cache_backtest/) — price cache
- [data/backtest_phase1.csv](../../data/backtest_phase1.csv) — Phase 1 baseline kết quả
