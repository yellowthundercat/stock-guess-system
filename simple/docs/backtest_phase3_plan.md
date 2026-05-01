# Backtest Phase 3 — Full system validation

**Tạo ngày**: 2026-05-01
**Dự kiến chạy**: 2026-11-01 trở đi (sau 6 tháng tích lũy snapshot)

## Bối cảnh — vì sao có doc này

**Mục tiêu portfolio**: CAGR tuyệt đối **15-20%/năm** (không phải beat thị trường).

Phase 1 (chạy 2026-05-01) đã backtest **technical-only** trên 3 năm price history.
**Kết quả: ĐẠT mục tiêu** với CAGR +17.61% (trong band 15-20%).

```
 KẾT QUẢ Phase 1:    CAGR +17.61%   →   ✓ ĐẠT
                     Sharpe 0.58, Max DD -16.10%, Win rate 54% tháng dương
                     Turnover 72%/month (cao — signals noisy)

 Tham chiếu:         Equal-weight universe (avg 168 mã)  CAGR +19.45%
                     VN-Index*                            CAGR +20.54%
                     * méo bởi nhóm VIC — không dùng làm benchmark chính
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

Nếu H1 sai (AI không bắn được CAGR cao hơn baseline) → AI không justify cost \$10-20/biweekly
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

# 3. Đầy đủ các trường AI
head -1 simple/data/snapshots/2026-W44.csv | tr ',' '\n' | grep -E "Outlook|Catalyst|Risk|Cycle"
# Phải có: Outlook 1Y, Outlook 3Y, Catalyst Score, Risk Score, Cycle (cho Cyclical)
```

**Minimum**: 26 weekly snapshots × 168 stocks = ~4.4k stock-week observations.
**Tốt hơn**: 52 weeks (1 năm full) — đủ để có pattern theo mùa và cycle.

Nếu < 26 snapshots:
- Lùi Phase 3 lại 3 tháng nữa
- Ghi chú lý do vào doc này

## Workflow chi tiết

### Bước 1: Refresh price cache

```bash
# Cache cũ từ Phase 1 đã hết hạn — re-fetch
make clean-backtest
make backtest-fetch          # ~3-5 phút
```

Phase 1 baseline cũng phải re-run sau khi cache mới để có comparison đúng:

```bash
python simple/backtest.py run --years 3 --output data/backtest_phase1_2026Q4.csv
```

### Bước 2: Mở rộng `simple/backtest.py`

Hiện `score_at()` chỉ dùng 3 sub-scores: m_momentum, m_breakout, m_relative.

Cần bổ sung point-in-time scoring cho Phase 3:

```python
def score_at_phase3(t, panels, snapshots):
    """t = pd.Timestamp; snapshots = dict[iso_week -> csv_dataframe]"""
    # Tìm snapshot gần nhất ≤ t (không vượt quá 7 ngày để tránh lookahead)
    snap = find_snapshot_at_or_before(snapshots, t)
    if snap is None: return None

    # Đọc các trường từ snapshot (point-in-time, không có lookahead)
    outlook_1y      = snap['Outlook 1Y']        # 1-10
    outlook_3y      = snap['Outlook 3Y']        # 1-10
    catalyst        = snap['Catalyst Score']    # 1-10
    risk            = snap['Risk Score']        # 1-10
    cycle_pos       = snap['Cycle']             # Trough/Early/Mid/Late/Peak
    lynch           = snap['Lynch']             # Fast/Stalwart/...

    # Match production weights (xem WEIGHTS dict trong generate_report_vn.py)
    # ... compute total score ...
```

**Quan trọng**: Phải re-implement logic của `score_outlook()`, `apply_lynch_adjustments()`,
`apply_divergence_detector()` từ `generate_report_vn.py` ở dạng point-in-time.
Hoặc: import và refactor để chấp nhận snapshot row làm input.

### Bước 3: Multi-strategy backtest

Chạy 4 strategies song song để so sánh:

| Strategy | Sub-scores dùng | Mục đích |
|----------|----------------|----------|
| `phase1_tech` | momentum + breakout + relative | Baseline (Phase 1) |
| `phase3_outlook` | + Outlook_1Y + Outlook_3Y | Test edge của AI outlook |
| `phase3_full` | + Catalyst + Risk + Cycle + Lynch | Full system |
| `phase3_cyclical_only` | Cycle_Position cho Cyclical, technical cho rest | Test H2 |

Output: bảng so sánh CAGR/Sharpe/Hit rate cho 4 strategies.

### Bước 4: Analyze & decide

User 27 tuổi, risk-tolerant — criteria là **UPSIDE**, không phải consistency.

| Criteria | Phase 1 baseline | Phase 3 phải đạt để worth it |
|----------|-----------------|------------------------------|
| CAGR (PRIMARY) | +17.61% | **≥ 22%** (justify AI cost \$10-20/biweekly) |
| Max DD | -16.10% | ≥ -25% (chấp nhận được) |
| Sharpe | 0.58 | ≥ 0.50 (đủ — không cần cao) |
| Win rate | 54% | ≥ 50% (vol cao OK) |

Decision rule:
- **CAGR ≥ 22%** → AI worth it, giữ full workflow
- **CAGR 18-22%** → giữ một phần: chỉ Catalyst (H2) + Cycle Peak avoidance (H3)
- **CAGR < 18%** → bỏ AI, thử **concentrated technical** (top-10 thay vì top-20) trước
- **`phase3_cyclical_only` ≈ `phase3_full`** → H3 đúng, focus Cyclical, simplify rest

Lưu ý: KHÔNG dùng Sharpe làm criterion chính. User accept vol cao nếu CAGR cao.

## Phase 2 grid search (chỉ chạy nếu Phase 3 có alpha)

Nếu `phase3_full` có alpha rõ rệt, chạy Phase 2 để tune weights:

```bash
# Grid search trên 5-7 tham số quan trọng
python simple/backtest.py grid \
    --weight-outlook  0.20,0.25,0.30 \
    --weight-catalyst 0.05,0.08,0.12 \
    --cycle-mult-trough 1.05,1.10,1.20 \
    --cycle-mult-peak  0.75,0.85,0.90 \
    --tier-s-threshold  7.0,7.5,8.0
```

Walk-forward (train 18 tháng → test 6 tháng → roll) để tránh overfit.
Optimize cho **Sharpe + (-Max DD)**, KHÔNG chỉ CAGR (CAGR dễ overfit).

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

5. **VN-Index là benchmark "không công bằng"**: market-cap weighted nên bị méo bởi nhóm
   VIC (VIC, VHM, VRE) trong period 2023-2026. **Không dùng VN-Index làm benchmark chính**.
   Phase 1 đã thêm `equal-weight universe` (avg 168 mã) — fair hơn vì cùng universe.
   Phase 3 giữ nguyên cách này. Quan trọng nhất: so với **target tuyệt đối 15-20%**.

## Công việc cần làm trước khi chạy

- [ ] Verify snapshot count ≥ 26 (xem command ở Bước 1)
- [ ] Code refactor: tách scoring logic từ `generate_report_vn.py` thành module
      có thể gọi point-in-time (hiện tại đang lệ thuộc vào CSV input)
- [ ] Thêm benchmark `equal_weight_universe` vào `backtest.py`
- [ ] Update `backtest.py` để hỗ trợ `--strategy phase1_tech|phase3_outlook|phase3_full`
- [ ] Quyết định universe historical (giữ 168 hiện tại hay mở rộng VN100 ngày 2023-05)

## Estimated effort

- Code mở rộng: 4-6 giờ
- Run Phase 3: 5-10 phút (cache đã có)
- Analysis + decision: 1-2 giờ

**Total**: 1 ngày work nếu data ready.

## File liên quan

- [simple/backtest.py](../backtest.py) — Phase 1 implementation, sẽ extend
- [simple/generate_report_vn.py](../generate_report_vn.py) — production scoring (refactor target)
- [simple/data/snapshots/](../data/snapshots/) — weekly auto-saved CSVs (input)
- [simple/data/.cache_backtest/](../data/.cache_backtest/) — price cache
- [data/backtest_phase1.csv](../../data/backtest_phase1.csv) — Phase 1 baseline kết quả
