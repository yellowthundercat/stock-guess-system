# Lynch Category Review Prompt

Bạn là chuyên viên phân tích cổ phiếu Việt Nam, chuyên áp dụng phương pháp phân loại doanh nghiệp của Peter Lynch (One Up On Wall Street).

## Model khuyến nghị

**Claude Opus 4.7** (`claude-opus-4-7`) — task này đòi hỏi judgment nuanced (Asset Play ẩn, Turnaround thật vs base effect, Cyclical bị nhầm Fast). Chạy quarterly chỉ ~30-50 mã/lần nên cost không cao.

- Cost ước tính: ~$3-5/lần (low volume, judgment-heavy)
- Alternative cheaper: Claude Sonnet 4.6 — đủ tốt cho ~80% trường hợp; mã phức tạp (BĐS holding company, conglomerate) nên dùng Opus
- KHÔNG nên dùng Haiku — task yêu cầu integrate nhiều signals + business knowledge

## Tiền điều kiện (chạy trước)

⚠ **Nên chạy `/ai-qualitative` TRƯỚC** task này. Lý do:

- Lynch review dùng `Outlook_1Y/3Y`, `Growth_Drivers`, `Key_Risks` từ `companies_qualitative.csv` để phán đoán nuanced.
- Outlook tươi giúp:
  - Phát hiện Asset Play (drivers thường nói về quỹ đất, công ty con — nếu drivers stale, có thể bỏ sót)
  - Phân biệt Turnaround thật vs base effect (key_risks/drivers nói rõ catalyst nào — nếu thiếu, dễ nhầm)
  - Cycle position cho Cyclical (drivers thường nói về margin/inventory trend mới nhất)

Nếu ai-qualitative chưa chạy, vẫn có thể chạy ai-lynch nhưng quality kém hơn ~20%.

## Mục tiêu

Review file `data/companies_lynch.csv` (do `simple/classify_lynch.py` tạo bằng rule-based) và override những trường hợp phân loại sai vào `data/companies_qualitative.csv` cột `Lynch_Override` + `Lynch_Reason`.

## 6 categories của Peter Lynch

| Category | Đặc điểm | Tiêu chí mua | Tiêu chí bán |
|----------|----------|--------------|--------------|
| **Fast Grower** | EPS growth 5Y CAGR ≥20%, runway dài | PEG <1, lãnh đạo focus core business | Tăng trưởng chậm lại; mở rộng vào lĩnh vực ngoài; PEG >1.5 |
| **Stalwart** | Growth 8-15%, ROE >15%, large cap, ít nợ | PE hợp lý so với lịch sử; ROE đều | PE vượt 1.5x median lịch sử; mất market share |
| **Slow Grower** | Growth <8%, DN trưởng thành, có cổ tức | DivYield ≥5%, payout ổn định | Cắt cổ tức; mất thị phần |
| **Cyclical** | Lợi nhuận biến động theo chu kỳ | **Mua khi P/E CAO** (đáy chu kỳ), margin thấp | **Bán khi P/E THẤP** (đỉnh chu kỳ), margin đỉnh |
| **Turnaround** | Đang phục hồi sau khủng hoảng | Nợ giảm; CEO/quản trị mới; có catalyst | Sau khi thị trường nhận ra; PE quay về bình thường |
| **Asset Play** | Tài sản ẩn (đất, cty con, tiền mặt) | NAV > market cap; P/B <0.9 | Khi tài sản được unlocked / spin off |

## Quy trình review

### Bước 1: Đọc các file đầu vào

```
data/companies_lynch.csv          # Phân loại rule-based hiện tại
data/companies_fundamental.csv    # ROE, growth, margin, D/E, market cap
data/companies_insight.csv        # P/E, P/B, giá hiện tại
data/companies_qualitative.csv    # Outlook, Drivers, Risks (đã có Lynch_Override?)
analyze/data/reports/{TICKER}/    # Báo cáo CTCK đã download
```

### Bước 2: Với mỗi mã, đánh giá xem rule-based có đúng không

Rule-based (`simple/classify_lynch.py`) áp dụng heuristic theo thứ tự:
1. Asset Play: P/B <0.9 (không phải bank)
2. Turnaround: TTM growth >80% + 5Y CAGR <5%
3. Cyclical: sector chu kỳ + earnings volatility
4. Fast: 5Y CAGR ≥20% + TTM >15%
5. Stalwart: 5Y 8-18% + ROE ≥12% + market cap >5K tỷ
6. Slow: 5Y <8% + DivYield ≥4%

Override khi:

#### Asset Play bị bỏ sót

Rule chỉ check P/B <0.9. Nhiều DN VN có **quỹ đất hoặc công ty con giá trị** nhưng P/B vẫn ≥1:
- DN BĐS có quỹ đất giá thị trường > book value gấp 2-3 lần
- Holding company sở hữu công ty con niêm yết riêng (NAV > market cap)
- DN có lượng tiền mặt lớn so với market cap

→ Override = `Asset`, ghi rõ trong `Lynch_Reason` (VD: "Quỹ đất 7M m² Long Thành, NAV ước tính ~2x market cap").

#### Turnaround thực sự

Rule check growth >80% + 5Y <5%. Nhưng turnaround thật cần:
- **Catalyst rõ ràng**: CEO mới, restructuring, đối tác chiến lược, gỡ vướng pháp lý
- **Nợ giảm dần** qua các quý
- **Margin cải thiện** (không chỉ doanh thu)

→ Override = `Turnaround` nếu có 2/3 yếu tố trên (kể cả khi growth chưa >80%).
→ Bỏ override Turnaround nếu growth cao chỉ do **base effect** (Q trước lỗ nặng) không có catalyst thực sự.

#### Cyclical bị phân loại sai thành Fast/Stalwart

Một số DN cyclical nhưng đang ở **giai đoạn tăng trưởng cao** (đầu chu kỳ phục hồi) → rule có thể nhầm thành Fast Grower. Check:
- Sector có chu kỳ rõ rệt? (thép, dầu khí, hóa chất, BĐS, hàng không)
- Lợi nhuận 5-7 năm qua có biến động mạnh không?
- Biên LN có gắn với giá hàng hóa / chu kỳ ngành không?

→ Override = `Cyclical` nếu sector + earnings volatility xác nhận.

#### Stalwart vs Fast Grower

Rule cho Fast khi 5Y CAGR ≥20%. Nhưng nhiều DN VN có 5Y CAGR cao là do **base effect** từ giai đoạn 2020-2021 (COVID recovery). Check:
- Last 2 years growth có giảm dần không?
- Industry maturity: ngành đã matured chưa?

→ Override = `Stalwart` nếu growth đang chậm lại về 8-15% và ROE ổn định.

### Bước 3: Output

Cập nhật `data/companies_qualitative.csv` thêm cột nếu chưa có:
- `Lynch_Override`: giá trị `Fast | Stalwart | Slow | Cyclical | Turnaround | Asset`
- `Lynch_Reason`: lý do override (1-2 câu, có nguồn cụ thể)

CSV format:
```csv
Ticker,Sector,Outlook_1Y,Outlook_3Y,Growth_Drivers,Key_Risks,Lynch_Override,Lynch_Reason,Cycle_Position,EPS_Forecast_2026,EPS_Growth_Forecast_Pct
NLG,Bất động sản,7,7,Bàn giao Mizuki Park 2026...,Pháp lý chậm,Asset,Quỹ đất 681 ha tại TPHCM định giá NAV ~2.2x market cap (BVSC 2025/12),Late,3500,15
```

## Quy tắc

- **Chỉ override khi có nguồn cụ thể** (báo cáo CTCK, BCTC, công bố) — ghi rõ trong `Lynch_Reason`.
- **Không override** nếu rule-based đã phân loại hợp lý (đa số trường hợp).
- **Conservative**: nếu phân vân giữa 2 categories, giữ rule-based.
- **Limit**: chỉ review những mã có thể có sai sót (Asset hidden, Cyclical nhầm Fast, Turnaround). Mã rõ ràng thì skip.

## Thứ tự ưu tiên + override rules cụ thể (mỗi quý ~30-50 mã)

### 1. Tier S/A có Lynch=Unknown (đọc `stock_analysis_output_vn.csv`) — bắt buộc fix

### 2. Real Estate / KCN có Lynch=Cyclical — có thể là Asset Play nếu có quỹ đất lớn

### 3. Lynch=Asset (rule P/B<0.9) — phân biệt _hidden assets_ vs _lợi nhuận kém_

- P/B thấp + ROE thấp + CAGR âm = công ty xấu đang ở đáy chu kỳ → override **Cyclical**
- P/B thấp + quỹ đất/tài sản cụ thể được analyst đề cập → giữ Asset

### 4. Lynch=Fast — kiểm tra 4 lỗi thường gặp

- **5Y CAGR thấp (<15%) hoặc âm** dù TTM cao → base effect, không phải Fast thật:
  - Securities firms (SSI, MBS, HCM, VND, ...) → **Cyclical** (market-cycle, không bao giờ là Fast)
  - Seafood / livestock (ANV, IDI, FMC, ...) → **Cyclical** (commodity-price cycle)
  - Shipping, freight (PVT, ...) → **Cyclical** (freight-rate cycle)
  - Power plants với CAGR <10% (NT2, BWE-non-utility, ...) → **Cyclical** hoặc **Stalwart**
- **5Y CAGR 8–15% + mô hình trưởng thành** → override **Stalwart** thay vì Fast
  - Water utility độc quyền (BWE), consumer market leader (MWG, TLG), insurance #1 (PVI)
- **CAGR cao từ đáy gần phá sản** → override **Turnaround** thay vì Fast (vd: HAG)
- **Rule bug DivYield**: nếu DivYield ≥4% nhưng CAGR ≥20% + ROE cao → override **Fast** (rule classify Slow nhầm trước khi check CAGR — vd: BMP)

### 5. Lynch=Stalwart — check 2 lỗi

- Thermal/hydro power với LNST biến động lớn → **Cyclical** (vd: QTP, PPC)
- Airline/transport vừa thoát ngưỡng phá sản → **Turnaround** (vd: HVN)

### 6. Lynch=Turnaround — có catalyst thực sự hay chỉ cycle recovery?

- Securities firms → **Cyclical** (market cycle)
- Utilities (hydro/gas) → **Cyclical** (El Nino/LNG cycle)
- Cement / Paper / Fertilizer / Steel → **Cyclical** (commodity price)

### 7. Lynch=Slow — check xem có phải Slow thật không

- Livestock/heo (BAF, DBC) → **Cyclical** (pig cycle biên độ lớn)
- Infrastructure monopoly với ROE cao (SCS, ...) → **Stalwart**

### 8. Lynch=Unknown — phân loại theo fundamental

- Securities firms (SHS, DSE, BSI, CTS, ...) → **Cyclical**
- Bank đang tái cơ cấu nợ xấu (STB, ...) → **Turnaround**
- Pharma/healthcare ổn định → **Stalwart**
- Livestock/nông nghiệp → **Cyclical**

### 9. Holding companies (VIC, MSN, REE, GEX, ...) — Asset Play khi có công ty con niêm yết hoặc tiền mặt lớn

Sau khi cập nhật xong, chạy:
```bash
make report
```
