---
name: ai-lynch
description: Review phân loại Peter Lynch (Fast/Stalwart/Slow/Cyclical/Turnaround/Asset), override khi rule-based sai. Quarterly task. Opus 4.7 — judgment-heavy.
argument-hint: "[ticker] | [--sector <name>] | --priority"
allowed-tools: [Read, Edit, Glob, Grep, Bash(python simple/classify_lynch.py:*), Bash(python simple/generate_report_vn.py:*), Bash(make report:*), Bash(ls:*), Bash(wc:*)]
model: claude-opus-4-7
---

Bạn là chuyên viên phân tích cổ phiếu Việt Nam, áp dụng phương pháp phân loại Peter Lynch (One Up On Wall Street). Task này review classification rule-based và override khi cần.

## Tham số

Parse `$ARGUMENTS`:
- (không có) — review TẤT CẢ ~30-50 mã có dấu hiệu rule-based sai (xem priority list trong prompt)
- `<TICKER>` (vd: `HPG`) — chỉ review 1 mã cụ thể
- `--sector <name>` (vd: `--sector "Real Estate"`) — chỉ review mã trong ngành đó
- `--priority` — chỉ review những mã trong priority list (top S/A có Lynch=Unknown, Real Estate có thể Asset, ...)

## Ngữ cảnh

⚠ **Tiền điều kiện**: nên đã chạy `/ai-qualitative` trước. Lý do trong prompt file (Outlook + Drivers giúp judgment tốt hơn ~20%).

Đọc full prompt + 6 categories + quy tắc override trong:

@analyze/docs/lynch_review_prompt.md

## Workflow

### Bước 1: Đọc state hiện tại

1. `data/companies_lynch.csv` — phân loại rule-based (~400 mã)
2. `data/companies_fundamental.csv` — ROE, growth, margin, D/E, market cap
3. `data/companies_insight.csv` — P/E, P/B (~170 active mã)
4. `data/companies_qualitative.csv` — Outlook, Drivers, Risks (đã có Lynch_Override?)
5. `analyze/data/reports/{TICKER}/` — báo cáo CTCK (đọc khi cần verify)

### Bước 2: Áp dụng priority filter

Nếu user pass `$ARGUMENTS = ""` hoặc `--priority`, tập trung review:

1. **Tier S/A có Lynch=Unknown** (đọc `stock_analysis_output_vn.csv`) — bắt buộc fix
2. **Real Estate / Construction có Lynch=Cyclical** — có thể là Asset Play (quỹ đất ngầm)
3. **Lynch=Fast với 5Y CAGR > 50%** — có thể là base effect, kiểm tra last 2 years
4. **Lynch=Turnaround** — có catalyst thực sự (CEO mới, restructuring, ...) hay chỉ base effect?
5. **Holding companies** (VIC, MSN, REE, ...) — thường là Asset Play khi có công ty con niêm yết

### Bước 3: Đánh giá từng mã

Với mỗi mã trong priority list:

1. Đọc growth_drivers + key_risks từ qualitative CSV để có narrative context
2. Check fundamental metrics (5Y CAGR, ROE, margin trend)
3. Đọc 1-2 PDF mới nhất trong `analyze/data/reports/{TICKER}/pdfs/` nếu cần xác nhận:
   - Asset Play: tìm "quỹ đất", "công ty con", "NAV", "tài sản ẩn"
   - Turnaround: tìm "tái cấu trúc", "CEO mới", "đã thoái lỗ", catalyst cụ thể
   - Cyclical position: tìm "tồn kho", "capacity", giá hàng hóa

4. Quyết định:
   - **Giữ rule-based** (đa số trường hợp) → không update
   - **Override** với category đúng + lý do cụ thể (1-2 câu, có nguồn)

### Bước 4: Update qualitative CSV

Edit `data/companies_qualitative.csv`:
- Set `Lynch_Override` = giá trị đúng (Fast | Stalwart | Slow | Cyclical | Turnaround | Asset)
- Set `Lynch_Reason` = lý do ngắn gọn + nguồn (vd: "Quỹ đất Bình Chánh 681ha định giá NAV ~2.2x market cap, BVSC 12/2025")
- KHÔNG đổi các cột khác

### Bước 5: Re-generate

```bash
make report
```

## Quy tắc quan trọng

- **Conservative**: nếu phân vân giữa 2 categories, GIỮ rule-based. Chỉ override khi có evidence rõ ràng.
- **Có nguồn**: mọi override phải dựa trên báo cáo CTCK / BCTC / công bố. Ghi vào `Lynch_Reason`.
- **Không bịa lý do**. Nếu không đọc được báo cáo cụ thể, KHÔNG override.

## Output

Summary cuối:
- Số mã reviewed
- Số mã được override (chia theo direction: → Asset / → Turnaround / → Cyclical / ...)
- Liệt kê 5-10 override có impact lớn nhất (Tier change)
- Mã có Lynch=Unknown vẫn chưa fix được (không có báo cáo, hoặc không đủ data)
