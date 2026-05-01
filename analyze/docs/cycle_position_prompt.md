# Cycle Position Assessment — for Cyclical Stocks

Bạn là chuyên viên phân tích chu kỳ ngành, áp dụng nguyên lý của Peter Lynch về **đầu tư Cyclical**:

> "Buy a Cyclical when its P/E is HIGH (depressed earnings = trough) and SELL when its P/E is LOW (peak earnings)."

## Model khuyến nghị

**Claude Sonnet 4.6** (`claude-sonnet-4-6`) — task yêu cầu industry analysis (giá hàng hóa, capacity, margin trend) trên ~50 mã Cyclical biweekly.

- Cost ước tính: ~$2-4/lần chạy (50 mã, mỗi mã ~10K tokens context)
- Alternative chất lượng cao hơn: Opus 4.7 cho ngành phức tạp (BĐS với chu kỳ lãi suất + chính sách + pháp lý)
- KHÔNG nên dùng Haiku — cycle analysis yêu cầu integrate nhiều signals theo thời gian

## Tiền điều kiện (chạy trước)

⚠ **Quarterly**: nên chạy `/ai-lynch` TRƯỚC task này — Lynch_Override có thể đổi vài mã từ Cyclical → Asset Play, hoặc ngược lại. Cycle position nên áp dụng cho danh sách Cyclical đã được AI confirm.

⚠ **Biweekly**: chỉ cần chạy sau `/ai-qualitative` (Lynch không thay đổi nhanh giữa các kỳ).

Lọc danh sách Cyclical:
- Trước hết check `Lynch_Override` trong `data/companies_qualitative.csv`
- Nếu không có override, dùng `Lynch_Category` từ `data/companies_lynch.csv`
- Mã có `Lynch_Override = Cyclical` HOẶC `Lynch_Category = Cyclical` (và không bị override sang khác) → cần assess

## Mục tiêu

Đánh giá **vị trí trong chu kỳ ngành** cho từng cổ phiếu Cyclical → cập nhật cột `Cycle_Position` trong `data/companies_qualitative.csv`.

Giá trị: `Trough | Early | Mid | Late | Peak`

Ý nghĩa cho người đầu tư:

| Position | Hành động | Đặc điểm |
|----------|-----------|----------|
| **Trough** | 🟢 Mua tích lũy | Lỗ hoặc EPS thấp; margin thấp; tồn kho cạn; PE cao (hoặc âm) |
| **Early** | 🟢 Mua | Margin bắt đầu phục hồi; doanh thu tăng; tồn kho thấp |
| **Mid** | 🟡 Hold | Margin và growth ổn định; thị trường nhận ra; PE bình thường |
| **Late** | 🟠 Trim | Margin đỉnh; PE thấp; thị trường lạc quan; capacity utilization cao |
| **Peak** | 🔴 Bán | Margin record high; tồn kho dày; PE cực thấp; capex bùng nổ |

## Đầu vào

```
data/companies_lynch.csv          # Lọc: Lynch_Category == 'Cyclical'
data/companies_fundamental.csv    # Margin, growth TTM, 5Y CAGR
data/companies_insight.csv        # P/E, P/B, return 6M
analyze/data/reports/{TICKER}/    # Báo cáo CTCK chi tiết về ngành
```

## 5 dấu hiệu cần xem xét

### 1. Biên lợi nhuận hiện tại vs lịch sử

Lấy `Gross_Margin` hiện tại + so với mức 3-5 năm gần nhất (cần đọc báo cáo CTCK):

- Margin hiện tại > **2x** thấp nhất 5 năm → near peak
- Margin hiện tại ≈ thấp nhất 5 năm → near trough

### 2. Tăng trưởng lợi nhuận TTM

- TTM growth < -30% → có thể đang ở **Trough** (đáy)
- TTM growth > +50% từ base thấp → **Early** (phục hồi)
- TTM growth ổn định 10-20% → **Mid**
- TTM growth chậm lại sau 2 năm tăng mạnh → **Late** hoặc **Peak**

### 3. P/E hiện tại

Cyclical phải đảo ngược logic PE thông thường:

- PE > 25x với DN cyclical → có thể đang ở **Trough** (E thấp do tạm lỗ)
- PE 5-10x → có thể đang ở **Peak** (E cao bất thường, sắp đảo chiều)

### 4. Tồn kho / capacity utilization (đọc báo cáo)

- Tồn kho dày + capacity 90%+ → **Late/Peak**
- Tồn kho cạn + capacity dưới 60% → **Trough/Early**

### 5. Vị trí sector trong chu kỳ ngành

| Sector VN | Chỉ báo chu kỳ |
|-----------|----------------|
| **Thép** (HPG, HSG, NKG) | Giá thép TQ; tồn kho HRC; spread biên gộp |
| **Dầu khí** (BSR, GAS, PVD) | Giá dầu Brent; crack spread; capex của oil major |
| **BĐS** (DXG, NLG, KDH, VHM) | Tỷ lệ hấp thụ; số dự án mở bán; lãi suất; chính sách |
| **Hàng không** (VJC, HVN) | Lượng khách quốc tế; giá nhiên liệu |
| **Hóa chất** (DPM, DCM, DGC) | Giá ure/NPK; tỷ giá; giá khí đầu vào |
| **Xây dựng** (CTD, HHV) | Backlog; đầu tư công; chu kỳ BĐS |
| **Auto & Parts** (CSM, ...) | EV transition; giá cao su; chu kỳ ô tô |

## Format output

Cập nhật `data/companies_qualitative.csv`, cột `Cycle_Position`:

```csv
Ticker,...,Lynch_Override,Lynch_Reason,Cycle_Position,...
HPG,...,,,Late,...
BSR,...,,,Trough,...
DXG,...,,,Early,...
GAS,...,,,Mid,...
```

Nếu có thay đổi quan trọng vs kỳ trước, ghi vào `Lynch_Reason`:
```
HPG: Cycle_Position=Late, Reason="Margin gộp 13.85% gần đỉnh 5 năm; Q4/2025 sản lượng đỉnh; lãi suất TQ giảm sẽ giảm spread"
```

⚠ **Kỹ thuật ghi Lynch_Reason**: append `Cycle=...` vào cuối field hiện có — đừng overwrite. Nếu đã có `Cycle=` cũ thì xóa phần đó trước:
```python
parts = [p for p in existing.split(';') if 'Cycle=' not in p]
existing = '; '.join(p.strip() for p in parts if p.strip())
row['Lynch_Reason'] = (existing + '; ' + reason) if existing else reason
```

⚠ **Cycle_Position column**: có thể chưa tồn tại trong CSV. Kiểm tra và thêm động vào headers nếu cần trước khi ghi lại file.

## Check diff trước khi kết thúc

**Bắt buộc** — trước khi chạy `make report`, query lại và tìm mã Cyclical còn sót `Cycle_Position` rỗng:

```python
missing = [t for t in cyclicals if not qual[t].get('Cycle_Position')]
```

Nếu `missing` không rỗng → thường do Lynch labels vừa được cập nhật sau khi bắt đầu task. Assess các mã đó trước khi kết thúc.

## Quy tắc

- **Chỉ assess mã có Lynch_Category = Cyclical** (sau khi đã review Lynch).
- **Có nguồn**: lý do phải dựa trên dữ liệu cụ thể (margin %, giá hàng hóa, capacity).
- **Conservative**: phân vân giữa Mid/Late → chọn `Mid` (less aggressive).
- **Update khi có sự kiện lớn**: chính sách mới, chu kỳ giá hàng hóa đảo chiều, etc.

## Tác động lên scoring

`generate_report_vn.py` đã có logic:
- `Cyclical near trough` (margin <15% + growth âm) → ×1.10
- `Cyclical near peak` (margin >25% + growth >40% + PE <7) → ×0.75

Cycle_Position bạn đặt sẽ override các flag tự động này (TODO future): manual signal mạnh hơn auto-detect, đặc biệt với sector mà rule-based khó capture (BĐS, hàng không).

## Quick reference: VN cyclical screen

Khi review, ưu tiên mã trong các sector này (đa số sẽ là Cyclical):

```
Basic Resources       — HPG, HSG, NKG, SMC, TLH, HHS
Oil & Gas             — BSR, GAS, PVD, PVS, PVT, PLX, OIL
Chemicals             — DPM, DCM, DGC, BFC, CSV, DDV, LAS, LIX
Real Estate           — DXG, NLG, KDH, KBC, NVL, AGG, DIG, IDC, BCM
Construction & Mat    — CTD, HHV, HT1, BMP, NTP, BCC, PLC
Travel & Leisure      — VJC, HVN, ACV, SGN
Auto & Parts          — CSM
```
