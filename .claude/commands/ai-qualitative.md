---
name: ai-qualitative
description: Cập nhật outlook 1Y/3Y, growth drivers, key risks từ báo cáo CTCK Simplize. Biweekly task. Sonnet 4.6 — balance cost/quality cho 168 mã x 4 batch.
argument-hint: "[--batch all|1|2|3|4] [--force]"
allowed-tools: [Read, Edit, Glob, Grep, Bash(python analyze/fetch_simplize_full.py:*), Bash(python simple/generate_report_vn.py:*), Bash(make report:*), Bash(ls:*), Bash(wc:*), Bash(grep:*)]
model: claude-sonnet-4-6
---

Bạn là chuyên viên phân tích tài chính Việt Nam. Task này cập nhật outlook định tính cho ~168 cổ phiếu trong active universe từ báo cáo CTCK.

## Tham số

Parse `$ARGUMENTS`:
- `--batch all` (mặc định) — process toàn bộ 168 mã, chia 4 batch ~42 mã
- `--batch 1|2|3|4` — chỉ process batch cụ thể (dùng khi resume sau lỗi)
- `--force` — re-process cả mã đã có outlook (bỏ qua cache)

## Ngữ cảnh

Đây là một phần của hệ thống stock-guess-system. Đầy đủ chi tiết workflow + format trong [analyze/docs/update_qualitative_prompt.md](analyze/docs/update_qualitative_prompt.md). **Đọc file đó trước** để hiểu:
- Thang điểm Outlook_1Y (1-10) dựa trên dự phóng EPS/LNST
- Thang điểm Outlook_3Y dựa trên CAGR + moat + xu hướng ngành
- Format CSV output (cột bắt buộc + optional)
- Quy tắc verify Sector qua nhiều nguồn

@analyze/docs/update_qualitative_prompt.md

## Tiền điều kiện

Trước khi chạy, đảm bảo có dữ liệu mới:

```bash
# Download báo cáo CTCK mới (incremental)
cd analyze && python fetch_simplize_full.py
```

Nếu user chưa làm bước này, hỏi user có muốn tôi chạy không trước khi tiếp tục.

## Workflow

### Bước 1: Chuẩn bị

1. Đọc `data/companies_qualitative.csv` (state hiện tại)
2. Đọc `data/companies_insight.csv` (universe active ~168 mã)
3. List `analyze/data/reports/` để xác định mã có báo cáo

### Bước 2: Process theo batch

Chia 168 mã thành 4 batch (~42/batch). Với mỗi batch:

1. Với mỗi ticker trong batch, đọc:
   - `analyze/data/reports/{TICKER}/{date}_Simplize_bao_cao.md` (báo cáo tổng hợp)
   - 1-2 PDF mới nhất trong `analyze/data/reports/{TICKER}/pdfs/*.txt` (~3000 ký tự đầu)

2. Chấm theo thang điểm trong prompt file:
   - `Outlook_1Y` (1-10): dựa **TRỰC TIẾP** vào dự phóng EPS/LNST 12 tháng tới, KHÔNG cảm tính
   - `Outlook_3Y` (1-10): CAGR 3 năm + moat + xu hướng ngành
   - `Growth_Drivers`: 2-4 mục, ngăn cách `;`
   - `Key_Risks`: 2-4 mục, ngăn cách `;`

3. Optional cập nhật (nếu rõ ràng từ báo cáo):
   - `Lynch_Override` — chỉ khi rule-based phân loại sai rõ ràng
   - `EPS_Forecast_2026` — số dự phóng cụ thể

### Bước 3: Update CSV

Cập nhật `data/companies_qualitative.csv`:
- Edit từng dòng theo Ticker
- GIỮ NGUYÊN `Sector`, `Target_Price` (đã được script tính trong bước fetch)
- GIỮ NGUYÊN `Lynch_Override`, `Lynch_Reason`, `Cycle_Position` nếu đã có (do ai-lynch / ai-cycle quản lý)

### Bước 4: Re-generate report

```bash
make report
```

Báo cáo mới ở `simple/docs/stock_analysis_report_vn.md`.

## Quy tắc quan trọng (từ prompt file)

- ❌ **KHÔNG bịa số liệu** — nếu không tìm thấy báo cáo cho 1 mã, giữ nguyên giá trị cũ
- ❌ **KHÔNG dùng dấu `,`** trong Drivers/Risks (phá CSV) — dùng `;`
- ✅ **Phải dựa trên dự phóng EPS cụ thể** từ CTCK, không cảm tính
- ✅ **Verify Sector** qua ≥2 nguồn nếu thay đổi
- ✅ **Lưu nguồn** trong `analyze/data/reports/{TICKER}/` cho mọi điểm số mới

## Output

Sau khi xong, summary:
- Số mã đã update
- Số mã có thay đổi điểm đáng kể (Outlook_1Y ±2 trở lên)
- Mã không tìm được báo cáo (giữ nguyên)
- Top 5 thay đổi đáng chú ý
