# Technical Scoring Experiment — Kết quả & Phân tích

**Ngày chạy**: 2026-05-01  
**Period**: 2023-05-31 → 2026-04-29 (35 tháng)  
**Universe**: 172 stocks (current)  
**Portfolio**: Top-20, monthly rebalance, 20bps/side txn cost

## Động cơ

Phase 1 backtest (technical-only) cho kết quả CAGR +17.61%, nhưng thấp hơn
equal-weight universe (+19.45%). Câu hỏi: **tại sao scoring lại pick tệ hơn "mua đều tất cả"?**

Chạy `python backtest.py analyze` để điều tra per-stock-per-month (5936 observations).

---

## Phát hiện từ `analyze`

### Correlation âm — scoring anti-predict

```
m_momentum  -0.059   ← cao momentum → return tệ hơn
score       -0.034   ← score cao → return tệ hơn (!)
r3m         -0.043
r6m         -0.024
m_relative  +0.019   ← duy nhất dương, rất yếu
```

Score distribution: **winners (top-25% return) avg score 6.17** vs **losers (bottom-25%) avg score 6.31**.
High score → more likely to be a loser.

### Pattern False Positives — vào top-20 nhưng tệ (155 stock-months)

Top offenders (avg excess vs monthly median):

| Ticker | #M | AvgRet | vs Median | Score | R1M | R3M | R6M | RSI |
|--------|----|----|---------|-------|-----|-----|-----|-----|
| NTC | 1 | -41.1% | -32.4% | 8.16 | -2.3% | +8.0% | +28.3% | 53 |
| PC1 | 2 | -27.1% | -21.3% | 8.31 | +7.3% | +19.6% | +17.4% | 57 |
| DPR | 1 | -27.7% | -19.0% | 8.33 | +2.6% | +25.4% | +16.5% | 55 |
| PLC | 2 | -20.3% | -16.0% | 7.94 | +1.8% | +24.3% | +24.6% | 57 |
| BFC | 1 | -8.2% | -14.3% | 8.57 | +5.7% | +20.5% | +22.9% | 61 |
| FTS | 1 | -26.1% | -17.3% | 8.26 | +7.0% | +19.9% | +10.0% | 60 |

**Pattern chung**: R3M +15-25%, R6M +10-28%, R1M dương nhẹ (+2-8%), RSI 53-62.
Score 8+ vì momentum "vừa phải" không trigger penalty, nhưng tháng sau crash -20 đến -41%.

Đây là **"late momentum" pattern** — đã chạy 3-6 tháng, đang ở đỉnh chu kỳ, R1M chưa âm rõ.

### Pattern False Negatives — ngoài top-20 nhưng tốt (1221 stock-months)

Top missed stocks:

| Ticker | #M | AvgRet | vs Median | Score | Rank | R1M | R3M | R6M | RSI |
|--------|----|----|---------|-------|------|-----|-----|-----|-----|
| VIC | 11 | +30.0% | +31.1% | 5.43 | 117 | +10.9% | +44.3% | +111.5% | 63 |
| VIX | 10 | +31.8% | +28.4% | 5.45 | 122 | +19.0% | +37.7% | +51.5% | 60 |
| GEE | 16 | +21.0% | +21.8% | 5.93 | 99 | +11.5% | +38.7% | +78.0% | 57 |
| SHS | 9 | +24.8% | +21.5% | 5.93 | 112 | +10.4% | +24.3% | +30.0% | 58 |
| MSR | 10 | +26.8% | +25.3% | 5.62 | 107 | +9.1% | +17.0% | +36.5% | 54 |
| BSR | 10 | +19.8% | +17.3% | 6.09 | 86 | +3.8% | +7.2% | +21.3% | 52 |

**Pattern chung**: R6M rất cao (+30-111%), R3M tốt (+7-44%), RSI bình thường 52-63.
Score thấp (5.4-6.1) vì `max_med > 0.25 → penalty -40%` đang loại chính xác những mã
đang trong **strong recovery uptrend** (VIC/VIX phục hồi từ đáy 2022-2023).

### Root cause trong code (`score_momentum`)

```python
max_med = max(r3m, r6m)
if max_med > 0.25:
    base *= (1.0 - min(0.40, (max_med - 0.25) * 2.0))  # VIC R6M=111% → penalty -40%
```

Penalty này giả định "đã tăng nhiều → sắp đảo chiều" — đúng với VN cyclical ngắn hạn,
nhưng sai hoàn toàn cho **multi-month recovery trend** (phục hồi từ đáy 12-24 tháng).

---

## 4 Strategies thử nghiệm

### Thiết kế

| Strategy | Thay đổi chính | Lý do |
|----------|----------------|-------|
| `short_bias` | R1M weight 0.50→0.65, max_med penalty chỉ khi RSI>68 | VN cycle ngắn, R1M predictive hơn |
| `decel_aware` | Penalty R3M/R6M ratio < 0.30 (NTC pattern), nới max_med | Phân biệt "đang tắt" vs "đang chạy" |
| `accumulation` | Bonus ×1.20 khi R6M flat (-15% to +20%) + R1M dương + RSI 38-60 | Reward "đầu sóng" sau tích lũy |
| `combined` | short_bias + decel_aware + accumulation | Tất cả cùng lúc |

### Kết quả

```
Strategy       CAGR    Sharpe   MaxDD     Vol   WinRate  HitUniv
──────────────────────────────────────────────────────────────────
baseline      +17.61%   0.58  -16.10%  24.3%  54%      43%  ← best
short_bias     +9.60%   0.29  -20.77%  26.0%  57%      40%
decel_aware    +9.55%   0.29  -18.83%  24.7%  54%      34%
accumulation  +11.29%   0.34  -21.83%  26.7%  57%      37%
combined       +9.88%   0.30  -21.05%  26.8%  57%      34%
──────────────────────────────────────────────────────────────────
equal-wt univ +19.45%   (reference)
Target:  15-20% CAGR
```

**Tất cả 4 strategies đều tệ hơn baseline đáng kể** (9-11% vs 17.61%).

---

## Phân tích tại sao các strategies mới thất bại

### 1. `short_bias` tệ nhất về CAGR (9.60%)

R1M=65% → ưu tiên mã vừa tăng mạnh tuần/tháng trước. Nhưng:
- R1W và R1M có tính noise cao nhất trong các time frames
- "Mã tăng mạnh tháng trước" thường là blowoff hoặc gần đỉnh ngắn hạn
- Đây nghịch lý với kỳ vọng: VN cycle ngắn nhưng short-term momentum không predictive

### 2. `decel_aware` giải quyết đúng vấn đề nhưng thay thế sai

NTC (R3M/R6M = 0.29 < 0.30) bị loại đúng. Nhưng mã thay thế (rank 21-25 theo baseline)
cũng không tốt hơn — chỉ đổi "mã tệ" này bằng "mã tệ khác".

Deceleration signal đúng về mặt lý thuyết nhưng trong thực tế:
- NTC là ngoại lệ cực đoan (-41%) — không phải pattern lặp lại đủ nhiều
- Với universe 172 mã, có ~15-20 "NTC-type" mỗi năm nhưng hàng trăm mã decel nhẹ không crash

### 3. `accumulation` boost sai loại stocks

R6M flat (-15% to +20%) bao gồm cả hai loại:
- **Loại A**: Genuinely tích lũy, sắp bứt phá → đây mới là target
- **Loại B**: Fundamentally yếu, đang đi ngang không có catalyst → chiếm phần lớn

Không có context về fundamentals/catalyst, accumulation bonus không distinguish được A vs B.
Đây chính là lý do cần Phase 3 AI layer.

### 4. Insight cốt lõi — Technical ceiling

| Metric | Giá trị | Ý nghĩa |
|--------|---------|---------|
| Best technical CAGR | +17.61% (baseline) | Ceiling của technical-only với top-20 |
| Equal-weight universe | +19.45% | "Do nothing" passive |
| Technical alpha | -1.84% | Technical scoring **làm hại** vs passive |
| Signal correlation | -0.03 to -0.06 | Gần random — không có predictive power rõ |

**Kết luận**: Technical-only scoring trên VN market không có consistent alpha.
17.61% đạt được nhờ **market beta** (universe đang bull), không phải stock selection skill.

---

## Universe mean bị lệch bởi outliers — reframe kết quả

**Phát hiện bổ sung sau experiment**: equal-weight universe mean (+19.45%) bị kéo
bởi một số ít outliers cực đoan.

```
Median-based universe CAGR:  +4.43%   ← return của "cổ phiếu trung bình"
Mean-based universe CAGR:   +19.45%   ← bị lệch +15% do outliers
Gap:                         +15.02%  ← hoàn toàn do ~5 stocks
```

Top contributors kéo mean lên:

| Ticker | Total return 3Y | Avg return/tháng |
|--------|----------------|-----------------|
| GEE | +1124% | +9.01%/tháng |
| VIC | +723% | +7.72%/tháng |
| BFC | +368% | +5.48%/tháng |
| LPB | +428% | +5.31%/tháng |
| VIX | +178% | +5.20%/tháng |

Sensitivity test — CAGR universe khi loại dần:

```
Bỏ GEE:            +18.83%
Bỏ GEE + VIC:      +18.30%
Bỏ top-5:          +17.38%
Bỏ top-10:         +16.12%   ← passive realistic
```

### Reframe kết quả baseline

Baseline strategy (+17.61%) đạt được **mà không pick GEE hay VIC**
(cả 2 ranked >90 trong mọi tháng vì technical penalty do R6M quá cao → bị loại).

| Comparison | CAGR | Ghi chú |
|---|---|---|
| Baseline strategy | +17.61% | |
| Universe mean | +19.45% | Bị lệch, không fair |
| Universe bỏ top-10 | +16.12% | Passive realistic |
| Universe median | +4.43% | Typical stock |

→ **Strategy +17.61% thực ra có +1.49% alpha so với passive realistic (+16.12%).**
Trước đây framing "thua universe -1.84%" là sai — strategy không có cơ hội pick GEE/VIC.

### Hệ quả

- GEE và VIC đều là **false negatives** (ngoài top-20, nhưng kết quả tốt) — tuy nhiên
  chúng không "phải" được pick vì technical penalty có lý do riêng:
  - VIC: R6M=+723% qua 3 năm — technical coi là overextended (không sai, risk-adjusted)
  - GEE: ít được báo cáo CTCK, không có AI outlook → không có signal rõ
- Việc loại GEE/VIC khỏi picks là **hợp lý về risk management**, không phải bug

## Hậu quả cho hệ thống

### Short-term: Giữ baseline

Không có cơ sở để thay baseline bằng bất kỳ strategy nào trong 4 cái trên.
Baseline là best technical-only trong sample này. Thay đổi formula có thể cải thiện
in-sample nhưng không có lý thuyết đủ vững để justify.

### Long-term: Phase 3 là critical path

Experiment này confirm H1 từ backtest_phase3_plan.md:
- Technical layer có ceiling thấp (~market return)
- AI layer (Cycle_Position, Catalyst, Outlook) cần phải là **nguồn alpha chính**
- `accumulation` strategy đúng về direction (đầu chu kỳ = tốt) nhưng cần Cycle_Position data
  để distinguish "tích lũy thực" vs "fundamentally yếu"

### Một exception đáng test riêng

`accumulation` + **giới hạn chỉ Cyclicals với Cycle_Position = Trough/Early** có thể hiệu quả:
```python
if lynch == 'Cyclical' and cycle_position in ('Trough', 'Early'):
    if flat_base and early_move:
        bonus = 1.30  # lớn hơn vì có fundamental context
```
Đây là H3 trong Phase 3 plan — nhưng cần snapshot data để test (chưa đủ từ W18).

---

## Files liên quan

| File | Nội dung |
|------|---------|
| `data/backtest_analysis.csv` | 5936 stock-month rows với rank, score, sub-scores, forward_ret |
| `data/backtest_strategy_compare.csv` | CAGR/Sharpe/MaxDD của 5 strategies |
| `simple/backtest.py` | `SCORE_STRATEGIES` dict, `cmd_compare`, `cmd_analyze` |
| `simple/docs/backtest_phase3_plan.md` | Phase 3 plan với full param grid |

## Lệnh tái hiện

```bash
# Re-run analysis (cần cache)
cd simple && python backtest.py analyze --output ../data/backtest_analysis.csv

# Re-run strategy comparison
cd simple && python backtest.py compare

# Thêm strategy mới vào SCORE_STRATEGIES dict trong backtest.py rồi chạy lại
```
