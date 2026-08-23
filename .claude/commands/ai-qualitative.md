---
name: ai-qualitative
description: Cập nhật outlook 1Y/3Y, growth drivers, key risks từ báo cáo CTCK Simplize. Biweekly task. Sonnet 4.6 — 168 mã chia 16 batch ~11 mã, spawn 16 agent song song (batch nhỏ hơn để tránh vượt giới hạn output token).
argument-hint: "[--batch all|1..16] [--force]"
allowed-tools: [Read, Edit, Glob, Grep, Bash(python analyze/fetch_simplize_full.py:*), Bash(python simple/generate_report_vn.py:*), Bash(make report:*), Bash(ls:*), Bash(wc:*), Bash(grep:*), Bash(rm:*), Bash(python3:*)]
model: claude-sonnet-4-6
---

Bạn là chuyên viên phân tích tài chính Việt Nam. Task này cập nhật outlook định tính cho ~168 cổ phiếu trong active universe từ báo cáo CTCK.

## Tham số

Parse `$ARGUMENTS`:
- `--batch all` (mặc định) — process toàn bộ 168 mã, chia **16 batch ~11 mã**, spawn 16 agent song song trong 1 lần
- `--batch N` (N=1..16) — chỉ process batch cụ thể (dùng khi resume sau lỗi)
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
# Kiểm tra pdfplumber (required, thường thiếu sau fresh install)
python3 -c "import pdfplumber" 2>/dev/null || pip install pdfplumber -q

# Download báo cáo CTCK mới (incremental) — chạy từ thư mục analyze/
cd analyze && python3 fetch_simplize_full.py
```

Nếu user chưa làm bước này, hỏi user có muốn tôi chạy không trước khi tiếp tục.

⚠️ **Sau khi script chạy xong**, luôn kiểm tra CSV chưa bị hỏng:
```bash
wc -l data/companies_qualitative.csv   # phải ≥ 168 dòng
head -2 data/companies_qualitative.csv # kiểm tra header + dòng đầu
```
Nếu script crash giữa chừng (thường do lỗi cột chưa tồn tại), recover bằng `git checkout HEAD -- data/companies_qualitative.csv` rồi chạy lại phần update Target_Price thủ công từ manifest.csv.

## Workflow

### Bước 1: Chuẩn bị

1. Đọc `data/companies_qualitative.csv` (state hiện tại)
2. Đọc `data/companies_insight.csv` (universe active ~168 mã)
3. List `analyze/data/reports/` để xác định mã có báo cáo

### Bước 2: Build batch files

Chia tickers thành **16 batch ~11 mã** và build input files (batch nhỏ để mỗi agent không vượt giới hạn 32K output token):

```python
import csv, os, glob, math
from pathlib import Path

qual_path = 'data/companies_qualitative.csv'
reports_dir = Path('analyze/data/reports')
out_dir = Path('/tmp/batches')
out_dir.mkdir(exist_ok=True)

HEADER = """Bạn là chuyên viên phân tích tài chính Việt Nam. Đọc báo cáo CTCK cho từng mã bên dưới và trả về CSV.

THANG ĐIỂM Outlook_1Y:
10=LNST>100% | 9=+50-100% | 8=+30-50% | 7=+15-30% | 6=+5-15% | 5=0-5% hoặc không có dự phóng | 4=-10-0% | 3=-20-10% | 2=-50-20% | 1<-50%

QUY TẮC BẮT BUỘC:
- EPS_Growth_Forecast_Pct: điền % tăng trưởng LNST 2026F vs 2025 nếu có trong báo cáo. Để trống nếu không có. KHÔNG bịa.
- Ưu tiên LNST, nếu không có dùng LNTT hoặc EPS growth%.
- 0 Buy recommendation + target upside <5% → Outlook_1Y tối đa 6.5
- 0 Buy recommendation → Outlook_1Y tối đa 7
- Không có dự phóng EPS cụ thể → Outlook_1Y tối đa 6
- KHÔNG dùng dấu phẩy trong Growth_Drivers/Key_Risks/Catalyst_Reason/Structural_Risk_Reason — dùng dấu chấm phẩy
- ⚠️ Kể cả TRONG SỐ: viết "1.240 tỷ" hoặc "1240 tỷ", KHÔNG viết "1,240 tỷ" — dấu phẩy dùng làm ngăn cách nghìn sẽ phá CSV giống hệt dấu phẩy ngăn item, làm lệch toàn bộ cột phía sau (Catalyst_Score, Structural_Risk_Score...) mà không báo lỗi field-count

⚠ THANG KHUYẾN NGHỊ CTCK (từ cao xuống thấp):
1. OUTPERFORM / KHUYẾN NGHỊ TÍCH CỰC (cao nhất)
2. MUA / BUY
3. KHẢ QUAN / ADD (positive nhẹ, **DƯỚI BUY** — KHÔNG tính là Buy)
4. TRUNG LẬP / HOLD / NẮM GIỮ / THEO DÕI / PHÙ HỢP THỊ TRƯỜNG / KHẢ QUAN THỊ TRƯỜNG
5. KÉM KHẢ QUAN / REDUCE
6. BÁN / SELL

CHỈ "MUA"/"BUY"/"OUTPERFORM" mới được đếm là Buy khi áp cap. KHẢ QUAN/ADD KHÔNG phải Buy.

Catalyst_Score (1-10): forward event đã chốt CHỈ CÓ UPSIDE — "event + timing + magnitude"
- 9-10: catalyst đã công bố, ≤6 tháng, magnitude lớn (vd PHR — VSIP3 bồi thường Q1/2026)
- 7-8: catalyst concrete, 6-18 tháng (vd IDC — 100ha bàn giao 2026)
- 5 (default): không có catalyst đặc biệt
- 3-4: thiếu catalyst, kinh doanh đi xuống

⚠ PHÂN BIỆT CATALYST vs BINARY EVENT:
- Catalyst = upside-only (đã chốt, chỉ đợi timing) → Catalyst_Score cao
- Binary event = có cả upside/downside (đấu thầu, kiện tụng, regulatory decision, geographic shift) → KHÔNG phải catalyst dương; phải hạ Structural_Risk_Score xuống 5-6 và ghi rõ binary trong Reason.

DẤU HIỆU PHÁT HIỆN BINARY:
- Spread target giữa các CTCK >25% (vd SCS: SHS 82.500 vs KBSV 56.800) → binary, không phải định giá thuần
- Báo cáo có 2 kịch bản (cơ sở/tích cực, upside/downside, win/lose)
- Geographic monopoly + new infrastructure được xây gần đó (vd SCS Tân Sơn Nhất + Long Thành mở 2026)
- Concession/license sắp hết hạn hoặc đang đấu thầu mới
- TRUNG LẬP từ CTCK uy tín với target conservative = họ đang base case downside scenario, ĐỪNG ignore

Structural_Risk_Score (1-10): meta-threat analyst CTCK ít viết. CAO=AN TOÀN, THẤP=risk.
- 9-10: monopoly/safe permanent (BMP nội địa, VPB bank quốc gia) — KHÔNG dùng cho monopoly conditional vào địa lý/concession đang bid
- 7-8: rủi ro nhẹ
- 5-6: trung bình HOẶC binary event chưa rõ outcome (SCS bidding LTA)
- 3-4: disruption đang xảy ra (FPT/AI threat; ICE auto/EV transition)
- 1-2: existential — mô hình có thể bị thay thế 3-5 năm

⚠ Structural_Risk PHẢI tự suy luận, đừng copy Key_Risks. Nếu Return_6M < -10% mà nhiều Buy → tín hiệu strong structural risk → score 3-4.

⚠ ĐỌC PHẦN [BINARY/RISK SECTIONS] cuối báo cáo trước khi cap Structural_Risk. Nếu có 2 kịch bản → Structural_Risk ≤ 6.

Write the CSV result to /tmp/batches/batch_N_results.csv using the Write tool.
Do NOT run make report or any other bash commands.

OUTPUT FORMAT (CSV, header bắt buộc):
Ticker,Outlook_1Y,Outlook_3Y,Growth_Drivers,Key_Risks,EPS_Growth_Forecast_Pct,Catalyst_Score,Catalyst_Reason,Structural_Risk_Score,Structural_Risk_Reason

--- DỮ LIỆU ---
"""

BINARY_KEYWORDS = [
    'kịch bản', 'kich ban', 'scenario',
    'đấu thầu', 'au thau', 'trúng thầu', 'trung thau',
    'rủi ro chính', 'rui ro chinh', 'rủi ro pháp lý', 'rui ro phap ly',
    'thách thức', 'thach thuc',
    'kịch bản cơ sở', 'kịch bản tích cực', 'kịch bản tiêu cực',
    'base case', 'upside case', 'downside',
    'concession', 'gia hạn', 'gia han', 'hết hạn', 'het han',
    'mất thị phần', 'mat thi phan',
]

def extract_report_excerpt(md_path, header_chars=4500, extra_budget=4000):
    """Extract report excerpts: header (summary + recommendation table) + sections matching binary/risk keywords."""
    content = md_path.read_text(encoding='utf-8')
    if len(content) <= header_chars + extra_budget:
        return content  # report is short enough, return all

    excerpt = content[:header_chars]
    content_lower = content.lower()
    remaining = extra_budget

    # Find positions of all keywords (search after header to avoid double-counting)
    hits = []
    for kw in BINARY_KEYWORDS:
        idx = content_lower.find(kw, header_chars)
        while idx >= 0:
            hits.append(idx)
            idx = content_lower.find(kw, idx + len(kw))
    hits.sort()

    # Merge overlapping windows around hits (capture ~800 chars per hit)
    merged_ranges = []
    for hit in hits:
        start = max(hit - 150, header_chars)
        end = min(hit + 650, len(content))
        if merged_ranges and start <= merged_ranges[-1][1]:
            merged_ranges[-1] = (merged_ranges[-1][0], max(end, merged_ranges[-1][1]))
        else:
            merged_ranges.append((start, end))

    extra_parts = []
    for start, end in merged_ranges:
        if remaining <= 100:
            break
        chunk = content[start:min(end, start + remaining)]
        extra_parts.append(f'\n--- [matched @ {start}] ---\n{chunk}')
        remaining -= len(chunk)

    if extra_parts:
        excerpt += '\n\n[BINARY/RISK SECTIONS FROM REPORT BELOW — đọc kỹ trước khi cap Structural_Risk]' + ''.join(extra_parts)
    return excerpt


with open(qual_path) as f:
    reader = csv.DictReader(f)
    rows = list(reader)

tickers = [r['Ticker'] for r in rows]
rows_by_ticker = {r['Ticker']: r for r in rows}

# Build 16 batches
batch_size = math.ceil(len(tickers) / 16)
batches = [tickers[i:i+batch_size] for i in range(0, len(tickers), batch_size)]

for batch_idx, batch_tickers in enumerate(batches, 1):
    lines = [HEADER.replace('batch_N', f'batch_{batch_idx}')]
    for ticker in batch_tickers:
        r = rows_by_ticker[ticker]
        lines.append(f'=== {ticker} ===')
        lines.append(f"Current: Outlook1Y={r.get('Outlook_1Y','')} Outlook3Y={r.get('Outlook_3Y','')} EPS_Growth={r.get('EPS_Growth_Forecast_Pct','')}")
        lines.append(f"Drivers: {r.get('Growth_Drivers','')}")
        lines.append(f"Risks: {r.get('Key_Risks','')}")
        lines.append(f"Lynch: {r.get('Lynch_Override','') or r.get('Lynch_Category','')} | Sector: {r.get('Sector','')}")

        # Attach report MD (newest) — smart excerpt including binary/risk sections
        ticker_dir = reports_dir / ticker
        mds = sorted(ticker_dir.glob('*_Simplize_bao_cao.md')) if ticker_dir.exists() else []
        if mds:
            lines.append(f'--- Report ({mds[-1].name}) ---')
            lines.append(extract_report_excerpt(mds[-1]))

        lines.append('')

    (out_dir / f'batch_{batch_idx}.txt').write_text('\n'.join(lines), encoding='utf-8')
    print(f'Batch {batch_idx}: {len(batch_tickers)} tickers → /tmp/batches/batch_{batch_idx}.txt')
```

### Bước 3: Spawn tất cả 16 agents cùng lúc

Spawn **16 agents song song** trong 1 lần, tất cả `run_in_background=true`. Không cần wave — mỗi agent ghi file độc lập, không xung đột nhau. Agent nào xong trước thì merge trước.

Prompt mỗi agent:
> "Read /tmp/batches/batch_N.txt completely. Analyze all tickers following the instructions. Write the CSV result to /tmp/batches/batch_N_results.csv using the Write tool. Do NOT run make report or any bash commands."

**Merge + xóa ngay khi từng batch xong** — không chờ cả wave:

```python
import csv, os

def merge_and_cleanup(batch_num):
    result_file = f'/tmp/batches/batch_{batch_num}_results.csv'
    qual_path = 'data/companies_qualitative.csv'

    with open(qual_path) as f:
        reader = csv.DictReader(f)
        fieldnames = list(reader.fieldnames)
        rows = {row['Ticker']: row for row in reader}

    UPDATE_COLS = ['Outlook_1Y', 'Outlook_3Y', 'Growth_Drivers', 'Key_Risks',
                   'EPS_Growth_Forecast_Pct', 'Catalyst_Score', 'Catalyst_Reason',
                   'Structural_Risk_Score', 'Structural_Risk_Reason']
    updated = 0
    with open(result_file) as f:
        for row in csv.DictReader(f):
            ticker = row['Ticker']
            if ticker in rows:
                for col in UPDATE_COLS:
                    if col in row and row[col] != '':
                        rows[ticker][col] = row[col]
                updated += 1

    with open(qual_path, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction='ignore')
        writer.writeheader()
        writer.writerows(rows.values())

    os.remove(result_file)  # xóa sau khi merge xong
    print(f'Batch {batch_num}: merged {updated} tickers, file cleaned up')
```

Sau mỗi merge, verify: `wc -l data/companies_qualitative.csv` phải ≥ 168.

Với mỗi ticker trong batch, đọc:
- `analyze/data/reports/{TICKER}/{date}_Simplize_bao_cao.md` (báo cáo tổng hợp)
- 1-2 PDF mới nhất trong `analyze/data/reports/{TICKER}/pdfs/*.txt` (~3000 ký tự đầu)

Chấm theo thang điểm trong prompt file:
- `Outlook_1Y` (1-10): dựa **TRỰC TIẾP** vào dự phóng EPS/LNST 12 tháng tới, KHÔNG cảm tính
- `Outlook_3Y` (1-10): CAGR 3 năm + moat + xu hướng ngành
- `Growth_Drivers`: 2-4 mục, ngăn cách `;`
- `Key_Risks`: 2-4 mục, ngăn cách `;`
- `EPS_Growth_Forecast_Pct`: **BẮT BUỘC** nếu có báo cáo — % tăng trưởng LNST 2026F vs 2025

Optional cập nhật (nếu rõ ràng từ báo cáo):
- `Lynch_Override` — chỉ khi rule-based phân loại sai rõ ràng
- `EPS_Forecast_2026` — EPS tuyệt đối VND nếu có bảng cụ thể

⚠ **Quy tắc merge** (script đã handle, nhưng nếu sửa tay phải nhớ):
- GIỮ NGUYÊN `Sector`, `Target_Price` (script fetch quản lý, không phải agent)
- GIỮ NGUYÊN `Lynch_Override`, `Lynch_Reason`, `Cycle_Position` (do `/ai-lynch` / `/ai-cycle` quản lý)
- `merge_and_cleanup` chỉ update các cột trong `UPDATE_COLS` → tự nhiên preserve các cột khác

### Bước 4: Re-generate report

```bash
make report
```

Báo cáo mới ở `simple/docs/stock_analysis_report_vn.md`.

## Quy tắc quan trọng (từ prompt file)

- ❌ **KHÔNG bịa số liệu** — nếu không tìm thấy báo cáo cho 1 mã, giữ nguyên giá trị cũ
- ❌ **KHÔNG dùng dấu `,`** trong Drivers/Risks/Catalyst_Reason/Structural_Risk_Reason, KỂ CẢ TRONG SỐ (phá CSV) — dùng `;` giữa item, dùng `.` hoặc bỏ hẳn dấu ngăn cách nghìn trong số (vd "1.240 tỷ", không phải "1,240 tỷ")
- ✅ **Phải dựa trên dự phóng EPS cụ thể** từ CTCK, không cảm tính
- ✅ **Verify Sector** qua ≥2 nguồn nếu thay đổi
- ✅ **Lưu nguồn** trong `analyze/data/reports/{TICKER}/` cho mọi điểm số mới

## Output

Sau khi xong, summary:
- Số mã đã update
- Số mã có thay đổi điểm đáng kể (Outlook_1Y ±2 trở lên)
- Mã không tìm được báo cáo (giữ nguyên)
- Top 5 thay đổi đáng chú ý

Cuối cùng, mark task đã hoàn thành:
```bash
python scripts/check_schedule.py --mark ai_qualitative
```
