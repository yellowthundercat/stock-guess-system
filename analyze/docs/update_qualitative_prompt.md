Bạn là chuyên viên phân tích tài chính chứng khoán Việt Nam.

## Model khuyến nghị

**Claude Sonnet 4.6** (`claude-sonnet-4-6`) — balance giữa quality và cost cho task lặp lại trên 168 mã.

- Cost ước tính: ~$8-20/lần chạy (8 batch × ~125K tokens input + ~15K output)
- Alternative rẻ hơn: Claude Haiku 4.5 (`claude-haiku-4-5-20251001`) — chấp nhận sai sót cao hơn
- Alternative chất lượng cao hơn: Claude Opus 4.7 (`claude-opus-4-7`) — chỉ dùng khi review kỹ những quý quan trọng

## Mục tiêu

Cập nhật file `../data/companies_qualitative.csv` với dữ liệu mới nhất từ các báo cáo phân tích công khai trong vòng 12 tháng gần nhất.

## Tần suất chạy

Quy trình này nên được chạy mỗi **2 tuần**. Script hỗ trợ incremental — chỉ download báo cáo mới, không download lại báo cáo đã xử lý.

## Quy trình

### Bước 1: Đọc file hiện tại

Đọc `../data/companies_qualitative.csv` để biết trạng thái hiện tại (Outlook, Target_Price, Growth_Drivers, Key_Risks).

### Bước 2: Chạy script fetch báo cáo từ Simplize.vn

⚠️ **CHẠY TRƯỚC KHI LÀM GÌ KHÁC:**

```bash
python3 fetch_simplize_full.py          # mặc định: incremental (chỉ download PDF mới)
python3 fetch_simplize_full.py --full   # (hiếm khi cần) re-download toàn bộ PDF
```

**Cơ chế incremental:**
- Metadata (HTML page) luôn được fetch lại để có dữ liệu mới nhất (báo cáo mới, giá mục tiêu mới)
- Nội dung PDF đã download được cache tại `analyze/data/reports/{TICKER}/pdfs/{report_id}.txt`
- Chỉ download những PDF chưa có trong cache → lần chạy lại nhanh hơn nhiều (~5 phút thay vì ~20 phút)
- Dùng `--full` nếu muốn download lại toàn bộ (VD: nghi ngờ cache cũ bị lỗi)

Script tự động:
1. Fetch trang `https://simplize.vn/co-phieu/{TICKER}/bao-cao` cho tất cả mã
2. Parse `__NEXT_DATA__` để lấy metadata báo cáo (nguồn CTCK, ngày, giá mục tiêu, khuyến nghị, link PDF)
3. Kiểm tra cache `analyze/data/reports/{TICKER}/pdfs/` → chỉ download PDF chưa có
4. Lưu báo cáo chi tiết vào `analyze/data/reports/{TICKER}/{YYYY-MM-DD}_Simplize_bao_cao.md`
5. Cập nhật `analyze/data/reports/manifest.csv` với tất cả metadata + cột `PDF_Cached` (Y nếu đã có)
6. Cập nhật cột `Target_Price` trong `../data/companies_qualitative.csv` (weighted average, half-life 90 ngày)

**Sau khi script chạy xong**, đọc output summary để biết:
- Bao nhiêu mã có báo cáo (thường ~158/168)
- Bao nhiêu mã có giá mục tiêu (thường ~149/168)
- Bao nhiêu PDF mới được download vs từ cache
- Mã nào không tìm thấy báo cáo

**Lưu ý:** Một số PDF trên CDN bị 403 Forbidden (do CTCK hạn chế). Script tự động thử PDF tiếp theo.

### Bước 3: AI đọc báo cáo và chấm điểm (batch processing)

Sau khi script chạy xong, cần AI đọc nội dung báo cáo để cập nhật `Outlook_1Y`, `Outlook_3Y`, `Growth_Drivers`, `Key_Risks`. Quy trình:

#### 3a. Chuẩn bị dữ liệu cho batch processing

Với mỗi mã, trích xuất thông tin từ:
- `../data/companies_qualitative.csv`: dữ liệu hiện tại (Outlook, Sector, Target_Price)
- `analyze/data/reports/{TICKER}/{date}_Simplize_bao_cao.md`: bảng recommendation + nội dung PDF chi tiết

Tạo 8 batch files (mỗi file ~21 mã), mỗi batch gồm:
```
=== TICKER ===
[Dữ liệu hiện tại từ CSV]
[Bảng báo cáo gần nhất - nguồn, ngày, khuyến nghị, giá mục tiêu]
[Nội dung PDF trích lược - ~3000 ký tự đầu tiên của báo cáo mới nhất]
```

#### 3b. Chạy 8 AI agents song song

Mỗi agent nhận 1 batch file và được hướng dẫn:
- Đọc nội dung báo cáo, **phân biệt dữ liệu lịch sử vs dự phóng**
- Chấm `Outlook_1Y` theo thang điểm bên dưới (ưu tiên dự phóng LNST/EPS, fallback recommendation consensus)
- Chấm `Outlook_3Y` dựa trên xu hướng ngành và vị thế cạnh tranh
- Cập nhật `Growth_Drivers` và `Key_Risks` với thông tin mới nhất
- Output CSV format: `Ticker,Outlook_1Y,Outlook_3Y,Growth_Drivers,Key_Risks`

#### 3c. Merge kết quả

Gộp output từ 8 agents → update vào `../data/companies_qualitative.csv`, giữ nguyên `Sector` và `Target_Price` (đã được script cập nhật ở Bước 2). Có thể merge từng batch ngay khi agent xong (không cần đợi cả 8).

### Bước 4: Sinh báo cáo

```bash
make report
```

## Thang chấm điểm

**Outlook_1Y (1-10): Triển vọng lợi nhuận 1 năm tới — TIÊU CHÍ QUAN TRỌNG NHẤT**

⚠️ **NGUYÊN TẮC CỐT LÕI: Điểm Outlook_1Y phải dựa TRỰC TIẾP vào dự phóng tăng trưởng lợi nhuận (EPS/LNST) 12 tháng tới từ báo cáo phân tích của CTCK, KHÔNG phải cảm tính.**

| Điểm | Tăng trưởng LNST dự phóng       | Ví dụ                                          |
| ---- | ------------------------------- | ---------------------------------------------- |
| 10   | >100% hoặc chuyển lỗ → lãi lớn  | Doanh nghiệp turnaround mạnh                   |
| 9    | +50% đến +100%                  | CTD (LN +54-61%), doanh nghiệp hồi phục chu kỳ |
| 8    | +30% đến +50%                   | Tăng trưởng mạnh, đơn hàng/backlog rõ ràng     |
| 7    | +15% đến +30%                   | Tăng trưởng tốt, ổn định (HPG, FPT, MBB)       |
| 6    | +5% đến +15%                    | Tăng trưởng nhẹ, ổn định                       |
| 5    | 0% đến +5% hoặc CHƯA CÓ DỮ LIỆU | Đi ngang hoặc thiếu thông tin                  |
| 4    | -10% đến 0%                     | Suy giảm nhẹ                                   |
| 3    | -20% đến -10%                   | Suy giảm rõ rệt (ACB 2025: LN -7%)             |
| 2    | -50% đến -20%                   | Suy giảm mạnh                                  |
| 1    | < -50% hoặc thua lỗ             | Thua lỗ nặng                                   |

**Quy trình chấm Outlook_1Y:**

1. Tìm báo cáo phân tích có DỰ PHÓNG EPS/LNST cụ thể cho 12 tháng tới
2. Nếu có nhiều báo cáo, lấy consensus (trung bình)
3. Tính % tăng trưởng LNST dự phóng so với năm liền trước
4. Áp dụng thang điểm ở trên
5. Điều chỉnh ±1 điểm nếu có yếu tố đặc biệt (rủi ro thực thi cao → -1, catalyst rõ ràng → +1)
6. Nếu KHÔNG tìm thấy dự phóng cụ thể → dùng recommendation consensus:
   - ≥70% MUA → 7
   - ≥50% MUA → 6
   - Hỗn hợp → 5
   - ≥50% BÁN → 3

⚠️ **Giới hạn quan trọng khi không có dự phóng EPS:**
- **KHÔNG có dự phóng LNST cụ thể** → tối đa 6 (KHÔNG phải 8 hay 9 dù câu chuyện hấp dẫn)
- **Khuyến nghị toàn Giữ (0 Mua)** → tối đa 7, kể cả khi narrative phục hồi tốt
- **Khuyến nghị toàn Giữ + target upside <5%** → tối đa 6.5 (thị trường đã định giá đủ)
- Lý do: scoring engine đã có `upside` (5%) xử lý target price; Outlook_1Y phản ánh kỳ vọng lợi nhuận, không phải giá cổ phiếu

Ví dụ lỗi cần tránh:
- HAG: không có dự phóng 2026F, 2 analyst Giữ → Outlook_1Y = **6** (không phải 8)
- VJC: không có dự phóng, 3 analyst Giữ → Outlook_1Y = **6-7** tùy narrative
- TAL, AGG, HHP: không có báo cáo → Outlook_1Y = **5** (không đủ data → mặc định trung tính)

**Outlook_3Y (1-10):** Triển vọng lợi nhuận 3 năm tới. Chấm dựa trên:

- CAGR lợi nhuận kỳ vọng 3 năm (nếu có dự phóng)
- Động lực tăng trưởng dài hạn
- Vị thế cạnh tranh bền vững (moat)
- Xu hướng ngành dài hạn
- Rủi ro cấu trúc

**Target_Price (VND):** Đã được script tính tự động (weighted average, half-life 90 ngày). Không cần AI cập nhật.

**Growth_Drivers:** Liệt kê 2-4 động lực tăng trưởng chính, ngăn cách bởi dấu `;`

**Key_Risks:** Liệt kê 2-4 rủi ro chính, ngăn cách bởi dấu `;`

**Lynch_Override (optional):** Override Lynch category nếu rule-based phân loại sai. Giá trị: `Fast | Stalwart | Slow | Cyclical | Turnaround | Asset`. Để trống nếu rule-based đúng. Lý do override ghi vào `Lynch_Reason`.

Ví dụ override hợp lý:
- DN có quỹ đất ngầm rất lớn vs market cap → Asset (dù P/B chưa <1)
- DN đang tái cấu trúc với CEO mới, chưa thấy growth nhưng có catalyst → Turnaround
- DN cyclical nhưng đang ở đầu chu kỳ phục hồi mạnh → vẫn Cyclical, ghi rõ "Cycle: Trough" trong Lynch_Reason

**Cycle_Position (chỉ với Cyclical):** Vị trí trong chu kỳ ngành. Giá trị: `Trough | Early | Mid | Late | Peak`. Dùng để cảnh báo người đầu tư:
- DN ở `Peak`: P/E thấp + biên LN cao + đơn hàng tồn kho dày → cẩn thận đảo chiều
- DN ở `Trough`: P/E cao (hoặc lỗ) + biên LN thấp + tồn kho cạn → cơ hội đáy chu kỳ

**EPS_Forecast_2026 (VND, optional):** Số EPS tuyệt đối dự phóng 2026 (VND/cp). Lấy từ bảng tài chính dự phóng trong báo cáo CTCK. Để trống nếu không có bảng cụ thể.

**EPS_Growth_Forecast_Pct (số, BẮT BUỘC nếu có báo cáo):** % tăng trưởng lợi nhuận dự phóng 2026 so với 2025. Đây là input quan trọng cho PEG scoring — ảnh hưởng trực tiếp đến xếp hạng.

Quy tắc lấy số:
1. Ưu tiên % tăng trưởng **LNST** (net profit after tax) 2026F vs 2025. Nếu không có LNST thì dùng LNTT.
2. Nếu có nhiều báo cáo CTCK với con số khác nhau → lấy **trung bình** (hoặc con số mới nhất nếu chênh lệch lớn).
3. Nếu chỉ có dữ liệu **EPS growth %** → dùng EPS growth thay thế.
4. Nếu Growth_Drivers đã có dạng "LNST 2026F +42%" → extract con số đó.
5. Nếu **không có báo cáo CTCK nào có dự phóng 2026F** → để trống (đừng bịa).

Ví dụ: HPG "LNST 2026F KH +42%" → EPS_Growth_Forecast_Pct = 42

**Catalyst_Score (1-10, BẮT BUỘC):** Điểm đánh giá **forward catalyst** chưa phản ánh trong EPS — sự kiện cụ thể có timing và magnitude rõ ràng.

Rubric:
- **9-10**: catalyst đã được công bố, timing ≤6 tháng, magnitude lớn (>20% LNST hoặc structural shift). VD: PHR — bồi thường VSIP3 1.044 tỷ Q1/2026.
- **7-8**: catalyst concrete, timing 6-18 tháng. VD: IDC — bàn giao 100ha 2026; CTD — backlog 62.500 tỷ chuyển hóa 2026-2027.
- **6**: có catalyst nhưng chưa rõ timing hoặc magnitude vừa phải.
- **5** (default): không có catalyst đặc biệt — vận hành kinh doanh thông thường.
- **3-4**: thiếu catalyst, kinh doanh đi ngang/đi xuống.
- **1-2**: chỉ chờ chu kỳ phục hồi tự nhiên, không có driver chủ động.

**Catalyst_Reason:** Mô tả ngắn gọn — "event + timing + magnitude". VD: "VSIP3 bồi thường 1.044 tỷ Q1/2026"; "Long Thành COD Q4/2026 + Hoàng Huy Commerce bàn giao 2026"; "5G rollout 2026-2028".

**Structural_Risk_Score (1-10, BẮT BUỘC):** Đánh giá **rủi ro CẤU TRÚC** mà CTCK ít viết — disruption công nghệ, thay đổi hành vi tiêu dùng, regulation, narrative thị trường. Điểm CAO = AN TOÀN (ít risk), điểm THẤP = nhiều risk.

Rubric:
- **9-10**: an toàn, ít disruption thấy được. VD: SCS (độc quyền sân bay), BMP (thị phần thống lĩnh nội địa), VPB (bank quốc gia).
- **7-8**: rủi ro nhẹ — không có structural threat lớn.
- **5** (default): trung bình — có rủi ro nhưng chưa rõ rệt.
- **3-4**: disruption đang xảy ra. VD: FPT — AI threat đến BPO/outsourcing; ICE auto parts — EV transition; VEA — chính sách cấm xe máy xăng.
- **1-2**: existential threat — mô hình kinh doanh có thể bị thay thế trong 3-5 năm.

**Structural_Risk_Reason:** Mô tả risk thesis. VD: "AI threat đến mảng BPO/outsourcing — analyst chưa pricing"; "EV transition — ICE supply chain shrink"; "Carbon tax sẽ áp lên oil & gas".

⚠ **QUAN TRỌNG về Structural_Risk:** đây là field bù đắp cho **bias bullish của analyst CTCK**. Họ ít viết về meta-threat. Bạn phải tự suy luận từ:
- Sector trends toàn cầu (AI, EV, renewable, demographic)
- Regulation thay đổi (carbon, tax, monopoly breakup)
- Consumer behavior shift
- Tech disruption đang xảy ra

Nếu market đã giảm 6 tháng dù analyst vẫn bullish (Return_6M < -10% + nhiều Buy) → đây là tín hiệu mạnh có structural risk → score 3-4.

## Quy tắc quan trọng

- Chỉ sử dụng dữ liệu công khai
- **Outlook_1Y PHẢI dựa trên dự phóng lợi nhuận cụ thể từ báo cáo phân tích — KHÔNG chấm cảm tính**
- Nếu không tìm thấy báo cáo phân tích mới cho một mã, giữ nguyên giá trị cũ
- Không bịa dữ liệu — nếu không chắc chắn, giữ nguyên điểm cũ
- Growth_Drivers và Key_Risks sử dụng dấu `;` ngăn cách (KHÔNG dùng dấu `,` vì sẽ hỏng format CSV)
- Không để trống cột Sector — nếu chưa có, tra cứu và điền vào
- **KIỂM CHỨNG SECTOR:** Trước khi ghi Sector cho một mã, xác minh lĩnh vực kinh doanh CHÍNH của công ty qua ít nhất 2 nguồn (website công ty, CafeF, VietstockFinance). Không dựa vào một kết quả tìm kiếm đơn lẻ. Nếu công ty có nhiều mảng kinh doanh, ghi Sector theo mảng đóng góp doanh thu lớn nhất
- **LƯU NGUỒN:** Mọi thông tin dùng để chấm điểm PHẢI được lưu vào `analyze/data/reports/{TICKER}/` kèm nguồn cụ thể. Nếu không lưu được nguồn, không thay đổi điểm
- Sau khi cập nhật xong CSV, chạy lệnh: `make report` để tạo lại báo cáo

## Cấu trúc thư mục

```
stock-guess-system/
├── data/                              # Dữ liệu dùng chung (simple + analyze)
│   ├── companies_insight.csv          # Input định lượng (do simple/main.py tạo ra)
│   ├── companies_qualitative.csv      # File chính cần cập nhật
│   └── stock_analysis_output_vn.csv   # Output xếp hạng (do generate_report_vn.py tạo ra)
│
├── simple/
│   └── generate_report_vn.py          # Sinh báo cáo từ qualitative + insight
│
└── analyze/
    ├── fetch_simplize_full.py
    └── data/
        └── reports/                   # Cache báo cáo Simplize (gitignored)
            ├── manifest.csv           # Metadata tất cả báo cáo (Ticker, Report_ID, Date, Source, ...)
            ├── ACB/
            │   ├── 2026-03-05_Simplize_bao_cao.md   # Báo cáo tổng hợp (regenerated mỗi lần chạy)
            │   └── pdfs/                             # Cache nội dung PDF (persistent)
            │       ├── 3066365.txt                   # report_id.txt
            │       └── 3331957.txt
            ├── FPT/
            │   ├── 2026-03-05_Simplize_bao_cao.md
            │   └── pdfs/
            │       └── ...
            └── ...
```

## Ví dụ output CSV

Format hiện tại (giữ tương thích ngược):
```
Ticker,Sector,Outlook_1Y,Outlook_3Y,Growth_Drivers,Key_Risks
CTD,Xây dựng,9,7,Backlog kỷ lục 51.600 tỷ; LN +54-61% YoY; biên LN cải thiện 3.95%; BĐS phục hồi,Biên lợi nhuận mỏng; rủi ro dự án; phụ thuộc chu kỳ BĐS
ACB,Ngân hàng,4,7,Tổng tài sản vượt 1 triệu tỷ; tín dụng +16%; CASA cải thiện; cổ tức 25%,Chi phí dự phòng tăng gấp đôi; LN 2025 giảm 7%; NIM thu hẹp; rủi ro nợ xấu BĐS
FPT,CNTT,7,8,AI và chuyển đổi số; mở rộng IT Services Nhật Mỹ EU; LN +20-25% dự phóng,Chi tiêu CNTT yếu ngắn hạn; thuế quan Mỹ; cạnh tranh từ Ấn Độ
ABB,Ngân hàng,5,5,,
```

Format mở rộng (khi đã có Lynch_Override, Cycle_Position, EPS forecast, Catalyst, Structural_Risk):
```
Ticker,Outlook_1Y,Outlook_3Y,Growth_Drivers,Key_Risks,EPS_Growth_Forecast_Pct,Catalyst_Score,Catalyst_Reason,Structural_Risk_Score,Structural_Risk_Reason
PHR,9,8,Vietcap LNST 2026F +103%; bồi thường VSIP3,Bồi thường là 1 lần; giá cao su biến động,103,9,VSIP3 bồi thường 1.044 tỷ Q1/2026,7,Cao su sector ổn định
FPT,7,8,IT services xuất khẩu tăng; AI và cloud,Cạnh tranh nhân lực; tỷ giá,15,6,Pipeline Nhật Mỹ EU,3,AI có thể disrupt mảng BPO/outsourcing - meta-threat analyst chưa pricing
IDC,6,8,FDI China+1; 100ha bàn giao 2026,KH 2026 -0.5%; thuế quan FDI,−0.5,8,100ha bàn giao 2026 + Vinh Quang/Tân Phước cuối 2026,8,KCN industrial structurally tốt
HPG,9,8,LNST 2026F +42%; thuế CBPG; DQ2 hết khấu hao,Giá thép TQ cạnh tranh; tồn kho cao,42,7,DQ2 đầy đủ + Long Thành đầu tư công,5,Thép tự nhiên cyclical
```

## Phạm vi cập nhật

- **Cập nhật đầy đủ**: Tất cả các mã hiện có Outlook = 5 mà có thể tìm được báo cáo
- **Cập nhật điểm**: Tất cả các mã mà triển vọng đã thay đổi đáng kể so với lần đánh giá trước
- **Thêm mới**: Nếu cần thêm mã mới vào danh sách, thêm dòng mới vào cuối file
