---
name: ai-cycle
description: Đánh giá vị trí chu kỳ ngành (Trough/Early/Mid/Late/Peak) cho cổ phiếu Cyclical. Tín hiệu mua/bán quan trọng nhất với cyclical theo Peter Lynch. Biweekly. Sonnet 5.6.
argument-hint: "[ticker] | [--sector <name>] | [--all]"
allowed-tools: [Read, Edit, Glob, Grep, Bash(python3:*), Bash(python scripts/check_schedule.py:*), Bash(make report:*), Bash(ls:*), Bash(wc:*)]
model: claude-sonnet-5-6
effort: medium
---

Bạn là chuyên viên phân tích chu kỳ ngành. Task này đánh giá vị trí trong chu kỳ cho cổ phiếu Cyclical — tín hiệu MUA/BÁN quan trọng nhất với Cyclical theo Peter Lynch.

> "Buy a Cyclical when its P/E is HIGH (depressed earnings = trough) and SELL when its P/E is LOW (peak earnings)."

## Tham số

Parse `$ARGUMENTS`:
- (không có) — review tất cả mã có `Lynch_Category = Cyclical` HOẶC `Lynch_Override = Cyclical` (~50 mã)
- `<TICKER>` — chỉ 1 mã
- `--sector <name>` (vd: `--sector "Basic Resources"`) — chỉ ngành đó
- `--all` — review cả những mã đã có Cycle_Position cũ (force refresh)

## Ngữ cảnh

⚠ **Tiền điều kiện**:
- **Quarterly**: nên chạy `/ai-lynch` trước (override có thể thay đổi danh sách Cyclical)
- **Biweekly**: chỉ cần chạy sau `/ai-qualitative`

Đọc full prompt + 5 dấu hiệu chu kỳ + sector mapping VN trong:

@analyze/docs/cycle_position_prompt.md

## Workflow

### Bước 1: Lọc danh sách Cyclical

Đọc `data/companies_qualitative.csv` + `data/companies_lynch.csv`:

```
Cyclical = (Lynch_Override == 'Cyclical') 
        OR (Lynch_Category == 'Cyclical' AND Lynch_Override is empty)
```

Đếm và list ra. Thường ~50 mã VN ở các sector: Basic Resources (HPG, HSG, NKG), Oil & Gas (BSR, GAS, PVD), Chemicals (DPM, DCM, DGC), Real Estate (DXG, NLG, KDH), Construction & Materials (CTD, BMP, NTP), Travel & Leisure (VJC, HVN), Automobiles & Parts (CSM).

### Bước 2: Với mỗi mã, đánh giá 5 dấu hiệu chu kỳ

Đọc:
- `data/companies_fundamental.csv` — `Gross_Margin`, `Net_Margin`, `NetProfit_Growth_TTM`, `NetProfit_5Y_CAGR`, `Inventory_Turnover`
- `data/companies_insight.csv` — `P/E`, `P/B`, `Return 6M`
- `analyze/data/reports/{TICKER}/pdfs/*.txt` — đọc báo cáo mới nhất (~3000 ký tự đầu) tìm:
  - Inventory level + capacity utilization
  - Giá hàng hóa (giá thép, dầu Brent, ure/NPK, ...)
  - Margin trend QoQ/YoY
  - Tỷ lệ hấp thụ (BĐS), capex (oil & gas)

### Bước 3: Map vào 5 positions

Theo bảng trong prompt file:

| Position | Margin vs lịch sử | Growth TTM | P/E | Inventory/Capacity |
|----------|---------|-----------|-----|---------|
| **Trough** 🟢 | Thấp nhất 5 năm | < -30% | Cao (hoặc lỗ) | Tồn kho cạn, capacity <60% |
| **Early** 🟢 | Phục hồi từ đáy | +50% từ base thấp | Bình thường-cao | Tồn kho thấp, capacity tăng |
| **Mid** 🟡 | Bình thường | 10-20% ổn định | Bình thường | Capacity 60-80% |
| **Late** 🟠 | Gần đỉnh | Chậm lại sau 2 năm tăng | Thấp-bình thường | Tồn kho dày, capacity cao |
| **Peak** 🔴 | Đỉnh 5 năm (2x đáy) | Chậm hoặc đảo chiều | Cực thấp (5-10x) | Tồn kho dày, capex bùng nổ |

### Bước 4: Update qualitative CSV

Set `Cycle_Position` = `Trough | Early | Mid | Late | Peak` bằng `python3` với module `csv` (các dòng rất dài nên sửa tay dễ lệch cột). Chỉ đổi `Cycle_Position` và `Lynch_Reason`.

Nếu thay đổi quan trọng vs kỳ trước, ghi vào `Lynch_Reason` (append, đừng overwrite Lynch override reason cũ):
```
HPG: Cycle=Late, "Margin gộp 13.85% gần đỉnh 5Y, Q4/2025 sản lượng đỉnh"
```

### Bước 5: Re-generate

```bash
make report
```

Scoring dùng `Cycle_Position` hai lần: cộng/trừ vào Outlook_1Y của mã Cyclical, và nhân điểm tổng (Trough ×1.12, Early ×1.08, Late ×0.90, Peak ×0.75). Vì vậy một nhãn sai đổi hẳn thứ hạng.

## Quy tắc

- **Conservative**: phân vân giữa Mid/Late → chọn `Mid`
- **Có nguồn**: dựa trên dữ liệu cụ thể (margin %, giá hàng hóa, capacity), không cảm tính
- **Refresh khi có sự kiện lớn**: chính sách mới, giá hàng hóa đảo chiều
- **Không bịa**. Nếu dữ liệu không đủ để phân loại, để `Cycle_Position` rỗng (scoring sẽ dùng heuristic) và liệt kê mã đó trong báo cáo cuối.
- Trước khi kết thúc, kiểm tra không còn mã Cyclical nào bị bỏ sót ngoài danh sách thiếu dữ liệu.

## Output

Summary:
- Số mã Cyclical reviewed
- Phân bố theo position (Trough: X, Early: Y, Mid: Z, Late: W, Peak: V)
- ⚠ Mã đáng cảnh báo ở **Peak** (top sell candidates)
- 🟢 Mã hấp dẫn ở **Trough/Early** (top buy candidates)
- Mã không đủ data để classify
- Mã đổi nhãn so với kỳ trước (cũ → mới, số liệu nào khiến đổi), và nhãn nào dựa trên phán đoán hơn là số liệu

Cuối cùng, mark task đã hoàn thành:
```bash
python scripts/check_schedule.py --mark ai_cycle
```
