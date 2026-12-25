# Báo Cáo Phân Tích & Xếp Hạng Cổ Phiếu Việt Nam (v2)

**Ngày:** 25/12/2026  |  **Tổng:** 194 mã  |  **Có định tính:** 183

**Lưu ý:** Không khuyến nghị mua/bán. Chỉ là công cụ sàng lọc.

---

## 1. Phương pháp

| Nhóm | Trọng số | Tiêu chí |
|------|----------|----------|
| **Quality** | 25% | ROE, Growth (5Y CAGR + TTM), Margin, D/E, DivYield, Liquidity |
| **Valuation** | 18% | P/E vs ngành (4%), P/E toàn thị trường (8%), P/B vs ngành (2%), P/B toàn thị trường (2%), PEG toàn thị trường (3%; PEG theo ngành hiển thị trong CSV để tham khảo nhưng không tính vào base score) |
| **Outlook** | 35% | TV1Y (13%) + TV3Y (8%) + Revision tuần (4%) |
| **Cash flow & Momentum** | 15% | Foreign room (4%) + Momentum (6%) + Breakout (3%) |
| **Upside** | 5% | Giá vs target consensus CTCK |

**Lynch adjustment** (multiplicative trên base score):

- Cyclical: ×1.10 nếu near trough (margin thấp + growth âm), ×0.75 nếu near peak (margin cao + PE thấp + growth mạnh)
- Fast Grower: ×1.08 nếu 5Y CAGR ≥25% và TTM ≥20%
- Stalwart: ×0.92 nếu PE >25 (overpaying)
- Slow Grower: ×1.05 nếu DivYield ≥5%, ×0.85 nếu DivYield <3%
- Asset Play: ×1.10 nếu P/B <0.7
- Turnaround: ×1.05 nếu TTM growth >100%

**Universe filter (quarterly, tuned cho ~1B VND, horizon 1-2 năm):**

Áp dụng tại `update_companies.py` — mã không đủ điều kiện không vào pipeline:

- Book equity < 1.000 tỷ VND (loại micro-caps)
- Avg trading value < 100M VND/ngày (không thể vào/ra position 50M)
- Free float < 2% (locked-up state-owned)

**Soft penalty trên total_score** (mã ở universe nhưng khó giao dịch):

- liquidity <1B → ×0.92, 1B-3B → ×0.97
- free float <5% → ×0.90, 5-10% → ×0.95
- foreign room <0.1% → ×0.92, <0.5% → ×0.95
- Tier X (defensive): liquidity <10M → có thể bị halt

### Xếp hạng Tier

| Tier | Điểm | Ý nghĩa |
|------|------|---------|
| **S** | ≥ 8.0 | Hấp dẫn nhất |
| **A** | 7.0–7.9 | Tốt |
| **B** | 6.0–6.9 | Trung bình khá |
| **C** | 5.0–5.9 | Trung bình |
| **D** | < 5.0 | Kém hấp dẫn |
| **X** | filter | Loại do thanh khoản/free float |

---

## 2. Top 20 cổ phiếu

| # | Mã | Ngành | Lynch | Tier | Tổng | Δ tuần | TV1Y | ROE | Growth TTM | P/E | Giá | KL/ngày |
|---|-----|-------|-------|------|------|--------|------|-----|-----------|-----|-----|---------|
| 1 | **VRE** | Bất động sản | Stalw | A | **8.00** | +0.66 | 6 | 15% | +52% | 6.8 | 22.250 | 71.1B |
| 2 | **HAG** | Thực phẩm &  | Turna | A | **7.87** | +0.22 | 5 | 23% | +144% | 5.2 | 13.650 | 35.0B |
| 3 | **TV2** | Hàng & DV cô | Cycli | A | **7.58** | +0.57 | 8 | 16% | +296% | 8.0 | 25.000 | 4.5B |
| 4 | **HHV** | Xây dựng & V | Asset | A | **7.47** | +0.52 | 7 | 7% | +38% | 6.7 | 8.010 | 15.9B |
| 5 | **PVS** | Dầu khí | Cycli | A | **7.38** | -0.87 | 6 | 13% | +38% | 7.4 | 25.300 | 77.8B |
| 6 | **SHB** | Ngân hàng | Stalw | A | **7.37** | +0.36 | 6 | 19% | +58% | 4.0 | 10.200 | 242.8B |
| 7 | **MBB** | Ngân hàng | Fast | A | **7.27** | +0.09 | 7 | 22% | +44% | 5.4 | 17.250 | 184.8B |
| 8 | **CTI** | Xây dựng & V | Cycli | A | **7.22** | +0.02 | 6 | 10% | +19% | 6.6 | 16.050 | 5.5B |
| 9 | **IJC** | Bất động sản | Asset | A | **7.22** | -0.01 | 5 | 6% | -17% | 7.1 | 5.850 | 3.7B |
| 10 | **IDC** | Bất động sản | Asset | A | **7.17** | -0.06 | 6 | 32% | -11% | 7.8 | 34.000 | 40.3B |
| 11 | **SAS** | Bán lẻ | Stalw | A | **7.17** | -0.01 | 6 | 48% | +61% | 4.3 | 29.500 | 0.8B |
| 12 | **DPR** | Hóa chất | Cycli | A | **7.08** | -0.13 | 8 | 16% | +12% | 7.0 | 16.950 | 7.3B |
| 13 | **VGC** | Xây dựng & V | Cycli | A | **7.07** | -0.42 | 7 | 21% | +60% | 9.4 | 37.450 | 8.4B |
| 14 | **BWE** | Tiện ích | Stalw | B | **6.98** | +0.38 | 6 | 19% | +37% | 8.4 | 41.000 | 5.7B |
| 15 | **HPG** | Nguyên vật l | Cycli | B | **6.97** | -0.43 | 6 | 20% | +91% | 5.6 | 18.350 | 297.1B |
| 16 | **EVF** | Dịch vụ tài  | Cycli | B | **6.96** | +0.09 | 7 | 11% | +10% | 8.0 | 10.500 | 8.6B |
| 17 | **DXP** | Hàng & DV cô | Asset | B | **6.94** | +0.80 | 6 | 21% | +130% | 3.5 | 11.300 | 2.2B |
| 18 | **PAN** | Thực phẩm &  | Asset | B | **6.88** | +0.37 | 5 | 23% | +58% | 3.3 | 16.400 | 19.7B |
| 19 | **FRT** | Bán lẻ | Fast | B | **6.85** | -0.17 | 7 | 29% | +125% | 18.9 | 144.000 | 65.7B |
| 20 | **ELC** | Công nghệ | Asset | B | **6.83** | +0.33 | 7 | 10% | +3% | 8.8 | 10.200 | 11.4B |

---

## 3. Phân tích chi tiết Top 10

### 1. VRE — Bất động sản

**Tier A** — Tổng điểm **8.00/10** (base 8.00 × Lynch 1.00)
**Lynch Category:** Stalwart — (AI override) Vincom Retail mall operator: doanh thu cho thuê BĐS recurring; tỷ lệ lấp đầy 88,9%; mở 1-5 TTTM/năm; cốt lõi +11,8% ổn định, ROE 14% (KBSV 4/2026)

| Chỉ tiêu | Giá trị |
|----------|---------|
| Giá / Vốn hóa | 22.250 VND / 51,809B VND |
| P/E / P/B / EV/EBITDA | 6.8x / 0.99 / — |
| ROE / ROA | 14.9% / 11.9% |
| Growth TTM (DT/LN) | +5.5% / +51.8% |
| 5Y CAGR (DT/LN) | +9.2% / +20.9% |
| Margin (Gross/Net) | 51.5% / 64.1% |
| D/E | 12.5% |
| Dividend Yield | 4.11% |
| Foreign Room còn | 38.6% (10.4% / max 49%) |
| Thanh khoản TB 1M | 71.1 tỷ/ngày |
| Khuyến nghị CTCK | **Mua 4** / Giữ 8 / Bán 0 (Target: 33,919) |
| Triển vọng 1Y / 3Y | **6** / **7** (Δ +3 so với tuần trước) |

**Động lực:** Cho thuê TTTM tăng; lấp đầy 88.6%; TTTM mới; chuyển nhượng shophouse bứt phá từ 2027F; nợ vay thấp

**Rủi ro:** LNST 2026F -11% (Shinhan) do nền cao 2025; lãi suất cao cản khách thuê nhỏ; Vietcap và BSC TRUNG LẬP

**Cảnh báo:** Upside cao (52%)

---

### 2. HAG — Thực phẩm & Đồ uống

**Tier A** — Tổng điểm **7.87/10** (base 7.50 × Lynch 1.05)
**Lynch Category:** Turnaround — (AI override) Hoàng Anh Gia Lai: 'nợ tái cơ cấu hoàn tất' nhưng 'gánh nặng lãi vay còn lớn; không có dự phóng LNST 2026F'; TTM +336% từ nền gần phá sản 2019-2022; classic Turnaround

| Chỉ tiêu | Giá trị |
|----------|---------|
| Giá / Vốn hóa | 13.650 VND / 17,300B VND |
| P/E / P/B / EV/EBITDA | 5.2x / 1.09 / 19.7x |
| ROE / ROA | 22.8% / 12.3% |
| Growth TTM (DT/LN) | +0.7% / +144.1% |
| 5Y CAGR (DT/LN) | +21.2% / +79.1% |
| Margin (Gross/Net) | 45.6% / 24.6% |
| D/E | 49.6% |
| Dividend Yield | 0.00% |
| Foreign Room còn | 47.5% (1.5% / max 49%) |
| Thanh khoản TB 1M | 35.0 tỷ/ngày |
| Khuyến nghị CTCK | **Mua 0** / Giữ 0 / Bán 0 (Target: 17,300) |
| Triển vọng 1Y / 3Y | **5** / **6** |

**Động lực:** Chuối 2026F doanh thu 5300 tỷ (+13%); sầu riêng 600ha thu hoạch 2026-2027; cà phê từ 2027; dâu tằm đa dạng hóa

**Rủi ro:** Không có dự phóng LNST; báo cáo gần nhất 12/2025 đã cũ; chính sách nhập khẩu Trung Quốc; thời tiết dịch bệnh và lãi vay lớn

**Cảnh báo:** Turnaround with strong recent execution

---

### 3. TV2 — Hàng & DV công nghiệp

**Tier A** — Tổng điểm **7.58/10** (base 7.63 × Lynch 1.08)
**Lynch Category:** Cyclical — (AI override) Tư vấn và EPC điện theo chu kỳ đầu tư công (VCBS 02/2026 - MAS 04/2026) - 5Y CAGR -32% nên tăng trưởng cao là do nền thấp; Cycle=Early: LN TTM 212 so 54 tỷ (+296%) từ nền 53-96 tỷ 2022-2025 - còn dưới 225-272 tỷ của 2018-2021 | Cycle: Early

| Chỉ tiêu | Giá trị |
|----------|---------|
| Giá / Vốn hóa | 25.000 VND / 1,762B VND |
| P/E / P/B / EV/EBITDA | 8.0x / 1.27 / — |
| ROE / ROA | 16.0% / 5.0% |
| Growth TTM (DT/LN) | +103.7% / +296.1% |
| 5Y CAGR (DT/LN) | -26.3% / +5.4% |
| Margin (Gross/Net) | 17.5% / 11.8% |
| D/E | 11.4% |
| Dividend Yield | 3.88% |
| Foreign Room còn | -6.0% (6.0% / max —) |
| Thanh khoản TB 1M | 4.5 tỷ/ngày |
| Khuyến nghị CTCK | **Mua 2** / Giữ 0 / Bán 0 (Target: 43,719) |
| Triển vọng 1Y / 3Y | **8** / **8** |

**Động lực:** EPC Ô Môn 4 và Biomass Yên Bái/Tuyên Quang đang thi công; O&M 6.8GW khoảng 500 tỷ/năm; backlog truyền tải QHĐ VIII 18.1 tỷ USD; LNST 2026F 345 tỷ

**Rủi ro:** Nền LNST 2025 thấp phóng đại % tăng; rủi ro thực hiện EPC lớn; phụ thuộc giải ngân đầu tư công; báo cáo mới nhất 04/2026

**Cảnh báo:** ⚠ Phá vùng tích lũy yếu (4.0/10); Upside cao (75%); Cyclical Early — phục hồi; Đã kín room ngoại — không có upside từ dòng tiền nước ngoài (-6.02% còn)

---

### 4. HHV — Xây dựng & Vật liệu

**Tier A** — Tổng điểm **7.47/10** (base 7.15 × Lynch 1.10)
**Lynch Category:** Asset — P/B 0.40 <1, possible hidden value

| Chỉ tiêu | Giá trị |
|----------|---------|
| Giá / Vốn hóa | 8.010 VND / 5,113B VND |
| P/E / P/B / EV/EBITDA | 6.7x / 0.40 / 37.2x |
| ROE / ROA | 6.8% / 1.7% |
| Growth TTM (DT/LN) | +22.0% / +38.0% |
| 5Y CAGR (DT/LN) | +18.5% / +27.7% |
| Margin (Gross/Net) | 42.3% / 19.1% |
| D/E | 133.6% |
| Dividend Yield | 0.00% |
| Foreign Room còn | 39.1% (9.9% / max 49%) |
| Thanh khoản TB 1M | 15.9 tỷ/ngày |
| Khuyến nghị CTCK | **Mua 8** / Giữ 0 / Bán 0 (Target: 14,146) |
| Triển vọng 1Y / 3Y | **7** / **7** (Δ +1 so với tuần trước) |

**Động lực:** BOT thu phí 9T +15% chiếm 62% doanh thu; backlog xây lắp trên 3000 tỷ; LNST 9T +18% hoàn thành 74% kế hoạch; đầu tư công 2026-2030

**Rủi ro:** EPS pha loãng do tăng vốn; biên gộp xây lắp mỏng và giá vật liệu cao; lãi vay cao; phụ thuộc đầu tư công

**Cảnh báo:** Upside cao (77%); Asset Play P/B 0.40; Free float thấp (state-owned hoặc strategic shareholders) (7.0%)

---

### 5. PVS — Dầu khí

**Tier A** — Tổng điểm **7.38/10** (base 7.38 × Lynch 1.00)
**Lynch Category:** Cyclical — (AI override) PV Technical Services O&G commodity-cycle: 5Y CAGR 23.88% nhưng 2026F chỉ +10% trên nền cao 2025; M&C margin 6.6% mỏng; phụ thuộc giá dầu và chu kỳ đầu tư PVN; KIS NẮM GIỮ 2026/04; M&C margin mỏng 6.6%; backlog Lô B đỉnh dần; TTM +46% nhưng tốc độ chậm dần; KIS NẮM GIỮ; LNST TTM +140% (bao gồm 460 tỷ exceptional Q2 từ bồi thường hủy hợp đồng); 6T/2026 hoàn thành 100% kế hoạch năm chỉ sau 6 tháng; gross margin 3.35% mỏng đặc trưng M&C đỉnh cycle; H1/2026 Rev+29% YoY; EPS forecast +54% FY2026 - mới bắt đầu chu kỳ dự án"; Cycle=Mid: LN TTM 2289 tỷ (+38%) - backlog M&C kỷ lục và chu kỳ capex E&P 2026-2030 còn mở rộng - biên gộp 9.63% | Cycle: Mid

| Chỉ tiêu | Giá trị |
|----------|---------|
| Giá / Vốn hóa | 25.300 VND / 16,631B VND |
| P/E / P/B / EV/EBITDA | 7.4x / 0.99 / 8.4x |
| ROE / ROA | 13.4% / 5.0% |
| Growth TTM (DT/LN) | +9.9% / +38.1% |
| 5Y CAGR (DT/LN) | +20.9% / +25.9% |
| Margin (Gross/Net) | 9.6% / 3.2% |
| D/E | 10.5% |
| Dividend Yield | 0.00% |
| Foreign Room còn | 34.2% (14.8% / max 49%) |
| Thanh khoản TB 1M | 77.8 tỷ/ngày |
| Khuyến nghị CTCK | **Mua 15** / Giữ 9 / Bán 0 (Target: 40,652) |
| Triển vọng 1Y / 3Y | **6** / **7** (Δ -1 so với tuần trước) |

**Động lực:** Backlog M&C kỷ lục và Lô B vào đỉnh thi công; LoA EPIC-1 Qatar ~1.25 tỷ USD cho FY27-30; chu kỳ capex PVEP và PVGas 2026-2030; LN cốt lõi 2027F +24%

**Rủi ro:** LNST 2027F chỉ +2% do nền 2026 có bồi thường Formosa 4; hạ dự phóng lãi liên doanh FSO/FPSO; biên M&C mỏng nhạy cost overrun; phụ thuộc đấu thầu dự án lớn

**Cảnh báo:** ⚠ Phá vùng tích lũy yếu (3.6/10); Upside cao (61%)

---

### 6. SHB — Ngân hàng

**Tier A** — Tổng điểm **7.37/10** (base 7.37 × Lynch 1.00)
**Lynch Category:** Stalwart — (AI override) NIM 2.66% thấp nhất 5 năm dưới TB ngành, TTM +49.8% chủ yếu nhờ thu hồi nợ xấu một lần (+68.2%) không lặp lại — ngân hàng lớn mature, phù hợp Stalwart hơn Fast.

| Chỉ tiêu | Giá trị |
|----------|---------|
| Giá / Vốn hóa | 10.200 VND / 54,288B VND |
| P/E / P/B / EV/EBITDA | 4.0x / 0.69 / — |
| ROE / ROA | 18.6% / 1.4% |
| Growth TTM (DT/LN) | -0.3% / +58.0% |
| 5Y CAGR (DT/LN) | +11.7% / +18.7% |
| Margin (Gross/Net) | — / — |
| D/E | n/a (bank) |
| Dividend Yield | 0.00% |
| Foreign Room còn | 25.6% (4.4% / max 30%) |
| Thanh khoản TB 1M | 242.8 tỷ/ngày |
| Khuyến nghị CTCK | **Mua 1** / Giữ 1 / Bán 0 (Target: 17,000) |
| Triển vọng 1Y / 3Y | **6** / **6** |

**Động lực:** 9T26 LNTT ước 14300 tỷ +17% hoàn thành 81% kế hoạch; kế hoạch 2026 17665 tỷ +18%; thu nhập ngoài lãi tăng mạnh; nợ xấu dưới 2% và LLR 80%

**Rủi ro:** NIM thấp 2.9% giảm 107 đcb; BĐS và xây dựng tỷ trọng cao; CAR 11.95% mỏng; coverage ít và không có dự phóng CTCK cụ thể

**Cảnh báo:** Upside cao (67%)

---

### 7. MBB — Ngân hàng

**Tier A** — Tổng điểm **7.27/10** (base 7.27 × Lynch 1.00)
**Lynch Category:** Fast — TTM growth 44% with revenue +21%

| Chỉ tiêu | Giá trị |
|----------|---------|
| Giá / Vốn hóa | 17.250 VND / 182,268B VND |
| P/E / P/B / EV/EBITDA | 5.4x / 1.13 / — |
| ROE / ROA | 22.2% / 1.9% |
| Growth TTM (DT/LN) | +21.2% / +44.3% |
| 5Y CAGR (DT/LN) | +14.1% / +16.1% |
| Margin (Gross/Net) | — / — |
| D/E | n/a (bank) |
| Dividend Yield | 5.09% |
| Foreign Room còn | 1.2% (22.0% / max 23%) |
| Thanh khoản TB 1M | 184.8 tỷ/ngày |
| Khuyến nghị CTCK | **Mua 18** / Giữ 8 / Bán 0 (Target: 25,626) |
| Triển vọng 1Y / 3Y | **7** / **7** |

**Động lực:** LNST 2027F tăng 25% theo KBSV; tín dụng tăng vượt ngành; CASA nhóm đầu; P/E thấp; MCredit tiềm năng IPO

**Rủi ro:** Nợ xấu hình thành tăng mạnh Q3/2026; NIM chịu áp lực đến 2027; huy động chậm hơn tín dụng; phụ thuộc phát hành giấy tờ có giá

---

### 8. CTI — Xây dựng & Vật liệu

**Tier A** — Tổng điểm **7.22/10** (base 7.22 × Lynch 1.00)
**Lynch Category:** Cyclical — (AI override) IDICO Đồng Nai hạ tầng cycle: P/B 0.78 không phải tài sản ẩn mà từ chu kỳ xây dựng/BĐS công nghiệp; ROE 11.5% phụ thuộc đầu tư công và chu kỳ BĐS; CAGR 39% từ nền thấp; margin gộp 28% ổn; CAGR 39% ngắn hạn từ chu kỳ đầu tư công; P/E 8x bình thường; BOT 319 +51% YoY và đá Xuân Hòa +30-35% thúc đẩy tăng trưởng đều; biên gộp 35% ổn định.; Cycle=Mid: LN TTM 203 tỷ tăng 19% ổn định - biên gộp 36.37% - P/E 6.6 | Cycle: Mid

| Chỉ tiêu | Giá trị |
|----------|---------|
| Giá / Vốn hóa | 16.050 VND / 1,195B VND |
| P/E / P/B / EV/EBITDA | 6.6x / 0.64 / 19.8x |
| ROE / ROA | 10.3% / 3.6% |
| Growth TTM (DT/LN) | +3.3% / +18.6% |
| 5Y CAGR (DT/LN) | +16.0% / +39.4% |
| Margin (Gross/Net) | 36.4% / 15.7% |
| D/E | 100.3% |
| Dividend Yield | 0.00% |
| Foreign Room còn | 48.6% (0.4% / max 49%) |
| Thanh khoản TB 1M | 5.5 tỷ/ngày |
| Khuyến nghị CTCK | **Mua 0** / Giữ 0 / Bán 0 (Target: 26,900) |
| Triển vọng 1Y / 3Y | **6** / **6** |

**Động lực:** LNST 2026F 203 tỷ +36% (BSC); BOT 319 +51% YoY nhờ kết nối KCN Amata và Long Thành; giá đá +30-35% YTD; cao tốc Biên Hòa-Vũng Tàu và Hậu Giang-Cà Mau

**Rủi ro:** Biên gộp xây lắp và đá thấp hơn BOT; thu hồi dự án Đảo Ó; thanh khoản thấp; chưa trúng thầu xây lắp mới; báo cáo gần nhất 12/2025 đã cũ

**Cảnh báo:** Upside cao (68%)

---

### 9. IJC — Bất động sản

**Tier A** — Tổng điểm **7.22/10** (base 6.56 × Lynch 1.10)
**Lynch Category:** Asset — P/B 0.46 <1, possible hidden value

| Chỉ tiêu | Giá trị |
|----------|---------|
| Giá / Vốn hóa | 5.850 VND / 4,143B VND |
| P/E / P/B / EV/EBITDA | 7.1x / 0.46 / — |
| ROE / ROA | 5.5% / 3.9% |
| Growth TTM (DT/LN) | -76.8% / -17.0% |
| 5Y CAGR (DT/LN) | -16.9% / +5.3% |
| Margin (Gross/Net) | 37.5% / 86.1% |
| D/E | 24.7% |
| Dividend Yield | 7.45% |
| Foreign Room còn | 45.0% (4.0% / max 49%) |
| Thanh khoản TB 1M | 3.7 tỷ/ngày |
| Khuyến nghị CTCK | **Mua 0** / Giữ 2 / Bán 0 (Target: 14,916) |
| Triển vọng 1Y / 3Y | **5** / **6** |

**Động lực:** IJC Green City mở bán Q4/2026; Khu tái định cư Hòa Lợi 391 căn; gia hạn BOT QL13 đến 2047; quỹ đất sạch 56 ha Bình Dương

**Rủi ro:** Q3/2026 doanh thu -77% và LNST -47% svck; dòng tiền kinh doanh âm hơn 1000 tỷ; hấp thụ IJC Green City chậm; lãi suất và tín dụng BĐS

**Cảnh báo:** Upside cao (155%); Asset Play P/B 0.46

---

### 10. IDC — Bất động sản

**Tier A** — Tổng điểm **7.17/10** (base 7.17 × Lynch 1.00)
**Lynch Category:** Asset — (AI override) KCN developer với quỹ đất lớn (KCN Vinh Quang 226ha mới) và backlog tiền thuê đất đã ký 6.199 tỷ chưa ghi nhận doanh thu — giá trị hợp đồng dài hạn tương tự các case KBC/SZC/TCH/VHM đã override Asset; ROE 31.46% cao bất thường so với Cyclical thông thường. | Cycle: Mid

| Chỉ tiêu | Giá trị |
|----------|---------|
| Giá / Vốn hóa | 34.000 VND / 14,819B VND |
| P/E / P/B / EV/EBITDA | 7.8x / 1.96 / 22.1x |
| ROE / ROA | 31.9% / 9.2% |
| Growth TTM (DT/LN) | +10.5% / -10.5% |
| 5Y CAGR (DT/LN) | +12.3% / +38.1% |
| Margin (Gross/Net) | 32.7% / 25.0% |
| D/E | 71.1% |
| Dividend Yield | 8.24% |
| Foreign Room còn | 32.7% (16.3% / max 49%) |
| Thanh khoản TB 1M | 40.3 tỷ/ngày |
| Khuyến nghị CTCK | **Mua 10** / Giữ 8 / Bán 0 (Target: 44,051) |
| Triển vọng 1Y / 3Y | **6** / **7** |

**Động lực:** LNST 2027F 2367 tỷ +11% và CAGR 17.1% giai đoạn 2026-2028F (MAS); KCN Hựu Thạnh và Phú Mỹ 2 mở rộng; Tân Phước 1 và Vinh Quang đóng góp từ nửa sau 2027; thủy điện phục hồi 2027

**Rủi ro:** 9T2026 chỉ hoàn thành 61-63% dự phóng; bàn giao đất chậm và FDI chọn lọc hơn; thủy điện giảm do El Niño; MAS hạ dự phóng 10%

---

## 4. Phân nhóm theo Peter Lynch Category

### 🚀 Fast Growers (EPS 5Y CAGR ≥20%) — 3 mã

| Mã | Ngành | Tier | Điểm | TV1Y | ROE | Growth TTM | P/E | DivYield |
|-----|-------|------|------|------|-----|-----------|-----|----------|
| **MBB** | Ngân hàng | A | 7.27 | 7 | 22% | +44% | 5.4 | 5.1% |
| **FRT** | Bán lẻ | B | 6.85 | 7 | 29% | +125% | 18.9 | — |
| **SSB** | Ngân hàng | D | 4.10 | 3 | 8% | +35% | 15.3 | — |

### 🏛️ Stalwarts (8-15% growth, large cap, ROE>12%) — 34 mã

| Mã | Ngành | Tier | Điểm | TV1Y | ROE | Growth TTM | P/E | DivYield |
|-----|-------|------|------|------|-----|-----------|-----|----------|
| **VRE** | Bất động sản | A | 8.00 | 6 | 15% | +52% | 6.8 | 4.1% |
| **SHB** | Ngân hàng | A | 7.37 | 6 | 19% | +58% | 4.0 | — |
| **SAS** | Bán lẻ | A | 7.17 | 6 | 48% | +61% | 4.3 | 14.0% |
| **BWE** | Tiện ích | B | 6.98 | 6 | 19% | +37% | 8.4 | 3.2% |
| **ACB** | Ngân hàng | B | 6.82 | 7 | 16% | +10% | 6.7 | 3.3% |
| **VPB** | Ngân hàng | B | 6.75 | 7 | 18% | +19% | 5.8 | 2.1% |
| **TPB** | Ngân hàng | B | 6.72 | 6 | 18% | +52% | 4.4 | — |
| **HDB** | Ngân hàng | B | 6.58 | 7 | 23% | +6% | 6.8 | — |
| **BMP** | Xây dựng & Vật | B | 6.56 | 6 | 41% | +4% | 8.0 | 10.4% |
| **CTG** | Ngân hàng | B | 6.49 | 5 | 22% | +28% | 5.2 | 3.0% |
| **TCB** | Ngân hàng | B | 6.49 | 7 | 16% | +24% | 6.8 | 2.1% |
| **SIP** | Bất động sản | B | 6.49 | 5 | 28% | +5% | 7.3 | 10.2% |
| **NAB** | Ngân hàng | B | 6.17 | 6 | 19% | +23% | 5.4 | — |
| **FPT** | Công nghệ | B | 6.15 | 6 | 26% | +0% | 8.6 | 3.2% |
| **DBD** | Y tế | B | 6.09 | 5 | 18% | +7% | 12.5 | 4.4% |
| **MWG** | Bán lẻ | B | 6.00 | 4 | 30% | +101% | 8.6 | 1.4% |
| **CMG** | Công nghệ | C | 5.98 | 5 | 12% | +20% | 12.4 | — |
| **NTP** | Xây dựng & Vật | C | 5.89 | 2 | 28% | +22% | 9.2 | 5.7% |
| **VCB** | Ngân hàng | C | 5.88 | 6 | 17% | +0% | 8.8 | 1.6% |
| **BID** | Ngân hàng | C | 5.84 | 6 | 19% | +40% | 6.1 | 2.5% |
| **TLG** | Hàng tiêu dùng | C | 5.74 | 4 | 20% | +20% | 10.6 | 8.5% |
| **MSB** | Ngân hàng | C | 5.70 | 7 | 14% | +29% | 11.8 | — |
| **CTR** | Xây dựng & Vật | C | 5.69 | 7 | 30% | +13% | 10.4 | 2.1% |
| **PVI** | Bảo hiểm | C | 5.68 | 5 | 15% | +7% | 11.8 | 8.2% |
| **KLB** | Ngân hàng | C | 5.63 | 6 | 22% | -13% | 10.0 | — |

### 🐢 Slow Growers (cổ tức là chính) — 7 mã

| Mã | Ngành | Tier | Điểm | TV1Y | ROE | Growth TTM | P/E | DivYield |
|-----|-------|------|------|------|-----|-----------|-----|----------|
| **VNM** | Thực phẩm & Đồ | B | 6.81 | 5 | 35% | +31% | 9.8 | 7.9% |
| **VIB** | Ngân hàng | B | 6.67 | 7 | 16% | +18% | 6.3 | 6.7% |
| **DHG** | Y tế | B | 6.49 | 7 | 23% | -3% | 12.0 | 11.1% |
| **MCM** | Thực phẩm & Đồ | B | 6.47 | 6 | 12% | +22% | 9.8 | 7.5% |
| **SAB** | Thực phẩm & Đồ | C | 5.18 | 5 | 22% | +10% | 12.1 | 11.7% |
| **OCB** | Ngân hàng | C | 5.15 | 6 | 13% | +7% | 6.9 | — |
| **TRA** | Y tế | D | 4.12 | 5 | 17% | -1% | 10.3 | 2.5% |

### 🔄 Cyclicals (theo chu kỳ ngành) — 111 mã

| Mã | Ngành | Tier | Điểm | Margin | Growth TTM | 5Y CAGR | P/E | Vị trí chu kỳ |
|-----|-------|------|------|--------|-----------|---------|-----|----------------|
| **TV2** | Hàng & DV công | A | 7.58 | 17.5% | +296% | +5.4% | 8.0 | Mid |
| **PVS** | Dầu khí | A | 7.38 | 9.6% | +38% | +25.9% | 7.4 | Mid |
| **CTI** | Xây dựng & Vật | A | 7.22 | 36.4% | +19% | +39.4% | 6.6 | Mid |
| **DPR** | Hóa chất | A | 7.08 | 42.6% | +12% | +10.3% | 7.0 | Mid |
| **VGC** | Xây dựng & Vật | A | 7.07 | 31.9% | +60% | -0.2% | 9.4 | Mid |
| **HPG** | Nguyên vật liệ | B | 6.97 | 19.2% | +91% | -1.2% | 5.6 | Mid |
| **EVF** | Dịch vụ tài ch | B | 6.96 | — | +10% | +26.7% | 8.0 | Mid |
| **NVL** | Bất động sản | B | 6.81 | 34.4% | +384% | -39.5% | 3.5 | Mid |
| **DPG** | Xây dựng & Vật | B | 6.78 | 9.8% | +19% | -2.6% | 7.4 | Mid |
| **DRI** | Hóa chất | B | 6.73 | 34.2% | +40% | +17.2% | 4.4 | Mid |
| **GMD** | Hàng & DV công | B | 6.71 | 31.8% | +68% | +31.2% | 11.2 | Mid |
| **PHP** | Hàng & DV công | B | 6.64 | 53.2% | +81% | +9.9% | 9.2 | Mid |
| **MBS** | Dịch vụ tài ch | B | 6.57 | 56.6% | +31% | +20.7% | 11.6 | Mid |
| **SSI** | Dịch vụ tài ch | B | 6.53 | 73.0% | +20% | +26.7% | 11.4 | Mid |
| **HT1** | Xây dựng & Vật | B | 6.46 | 11.6% | +90% | -19.5% | 11.5 | Mid |
| **FCN** | Xây dựng & Vật | B | 6.45 | 17.3% | +316% | +4.8% | 8.8 | Mid |
| **DHC** | Nguyên vật liệ | B | 6.43 | 20.8% | +95% | -19.2% | 5.9 | Mid |
| **PVT** | Hàng & DV công | B | 6.40 | 14.2% | +51% | +12.5% | 5.9 | Mid |
| **PHR** | Hóa chất | B | 6.40 | 15.3% | +65% | -7.8% | 5.7 | Mid |
| **SHS** | Dịch vụ tài ch | B | 6.37 | 63.1% | -46% | +43.1% | 14.2 | Mid |
| **VCI** | Dịch vụ tài ch | B | 6.33 | 69.1% | +25% | -21.5% | 12.9 | Mid |
| **VIP** | Hàng & DV công | B | 6.30 | 28.3% | -40% | +3.0% | 9.6 | Trough? |
| **LCG** | Xây dựng & Vật | B | 6.27 | 9.8% | +18% | -6.6% | 6.8 | Mid |
| **TVN** | Nguyên vật liệ | B | 6.09 | 3.8% | +156% | +9.9% | 3.3 | Mid |
| **VGS** | Nguyên vật liệ | B | 6.09 | 4.6% | +29% | +9.2% | 3.9 | Mid |

### 🩹 Turnarounds (TTM growth >100% từ đáy) — 8 mã

| Mã | Ngành | Tier | Điểm | TV1Y | ROE | Growth TTM | P/E | DivYield |
|-----|-------|------|------|------|-----|-----------|-----|----------|
| **HAG** | Thực phẩm & Đồ | A | 7.87 | 5 | 23% | +144% | 5.2 | — |
| **ABB** | Ngân hàng | B | 6.05 | 5 | 22% | +101% | 9.3 | — |
| **CTD** | Xây dựng & Vật | B | 6.04 | 6 | 8% | +22% | 9.4 | — |
| **BVB** | Ngân hàng | C | 5.30 | 6 | 9% | -19% | 13.8 | — |
| **NVB** | Ngân hàng | D | 4.94 | — | 6% | +346% | 50.4 | — |
| **HVN** | Du lịch & Giải | D | 4.87 | 1 | 48% | -48% | 15.7 | — |
| **STB** | Ngân hàng | D | 4.83 | 6 | 2% | -54% | 84.0 | — |
| **KDC** | Thực phẩm & Đồ | D | 4.53 | 4 | 11% | +361% | 19.1 | 2.4% |

### 💎 Asset Plays (P/B <0.9, tiềm năng tài sản ẩn) — 30 mã

| Mã | Ngành | Tier | Điểm | TV1Y | ROE | Growth TTM | P/E | DivYield |
|-----|-------|------|------|------|-----|-----------|-----|----------|
| **HHV** | Xây dựng & Vật | A | 7.47 | 7 | 7% | +38% | 6.7 | — |
| **IJC** | Bất động sản | A | 7.22 | 5 | 6% | -17% | 7.1 | 7.5% |
| **IDC** | Bất động sản | A | 7.17 | 6 | 32% | -11% | 7.8 | 8.2% |
| **DXP** | Hàng & DV công | B | 6.94 | 6 | 21% | +130% | 3.5 | — |
| **PAN** | Thực phẩm & Đồ | B | 6.88 | 5 | 23% | +58% | 3.3 | 16.2% |
| **ELC** | Công nghệ | B | 6.83 | 7 | 10% | +3% | 8.8 | — |
| **TCH** | Bất động sản | B | 6.75 | 7 | 7% | +42% | 13.4 | — |
| **MSN** | Thực phẩm & Đồ | B | 6.61 | 9 | 24% | +110% | 9.4 | — |
| **KDH** | Bất động sản | B | 6.49 | 6 | 9% | +67% | 8.9 | — |
| **VGT** | Hàng tiêu dùng | B | 6.43 | — | 15% | +52% | 4.2 | 5.4% |
| **LHG** | Bất động sản | B | 6.32 | 6 | 15% | -1% | 4.3 | 7.9% |
| **VCG** | Xây dựng & Vật | B | 6.21 | 7 | 9% | -69% | 7.3 | 5.9% |
| **VHM** | Bất động sản | B | 6.15 | 2 | 38% | +245% | 4.2 | 8.8% |
| **REE** | Tiện ích | C | 5.98 | 6 | 13% | +5% | 9.7 | 2.1% |
| **NLG** | Bất động sản | C | 5.87 | 6 | 4% | -61% | 17.9 | 2.3% |
| **PTB** | Nguyên vật liệ | C | 5.79 | 5 | 15% | +21% | 5.3 | 5.2% |
| **SZC** | Bất động sản | C | 5.62 | 6 | 5% | -49% | 19.0 | 5.8% |
| **PPH** | Hàng tiêu dùng | C | 5.62 | 4 | 23% | +21% | 4.0 | 9.7% |
| **GEG** | Tiện ích | C | 5.61 | 8 | 8% | -46% | 9.8 | — |
| **KBC** | Bất động sản | C | 5.51 | 4 | 7% | +15% | 13.9 | — |
| **HHS** | Ô tô & Phụ tùn | C | 5.42 | — | 2% | -92% | 24.4 | — |
| **DXG** | Bất động sản | C | 5.33 | 6 | 1% | -57% | 101.8 | — |
| **BCM** | Bất động sản | C | 5.19 | 5 | 10% | -39% | 13.4 | 2.8% |
| **NTC** | Bất động sản | C | 5.15 | 6 | 20% | -32% | 11.9 | — |
| **PNJ** | Hàng tiêu dùng | C | 5.02 | 1 | 16% | +1% | 3.6 | 3.8% |

### ❓ Unknown (không đủ dữ liệu) — 1 mã

| Mã | Ngành | Tier | Điểm | TV1Y | ROE | Growth TTM | P/E | DivYield |
|-----|-------|------|------|------|-----|-----------|-----|----------|
| **PGB** | Ngân hàng | D | 4.94 | 5 | 9% | -10% | 9.3 | — |

---

## 5. Phân nhóm theo Tier

### Tier S — Hấp dẫn nhất (0 mã)

*Không có.*

### Tier A — Tốt (13 mã)

**VRE**, **HAG**, **TV2**, **HHV**, **PVS**, **SHB**, **MBB**, **CTI**, **IJC**, **IDC**, **SAS**, **DPR**, **VGC**

### Tier B — Trung bình khá (53 mã)

**BWE**, **HPG**, **EVF**, **DXP**, **PAN**, **FRT**, **ELC**, **ACB**, **VNM**, **NVL**, **DPG**, **TCH**, **VPB**, **DRI**, **TPB**, **GMD**, **VIB**, **PHP**, **MSN**, **HDB**, **MBS**, **BMP**, **SSI**, **CTG**, **DHG**, **KDH**, **TCB**, **SIP**, **MCM**, **HT1**, **FCN**, **VGT**, **DHC**, **PVT**, **PHR**, **SHS**, **VCI**, **LHG**, **VIP**, **LCG**, **VCG**, **NAB**, **FPT**, **VHM**, **TVN**, **DBD**, **VGS**, **ABB**, **CTD**, **VCK**, **TAL**, **MWG**, **PVD**

### Tier C — Trung bình (71 mã)

**VHC**, **REE**, **CMG**, **HDG**, **TNG**, **FMC**, **NTP**, **VCB**, **NLG**, **BID**, **CSM**, **STK**, **PTB**, **DGW**, **PLX**, **GAS**, **HUT**, **TLG**, **AAA**, **VPI**, **MSB**, **HAH**, **DPM**, **CTR**, **PVI**, **VPL**, **KLB**, **SZC**, **PPH**, **ORS**, **GEG**, **CTS**, **PVP**, **BAF**, **DRC**, **NKG**, **VCP**, **KBC**, **PC1**, **SCS**, **PDR**, **HHS**, **VAB**, **QNS**, **PLC**, **DXG**, **HCM**, **VPX**, **BVB**, **VCS**, **KHG**, **DIG**, **BVH**, **BCM**, **MPC**, **SAB**, **VND**, **NTC**, **HSG**, **OCB**, **THD**, **SGN**, **MSH**, **DXS**, **HQC**, **PIV**, **PNJ**, **OIL**, **DBC**, **CII**, **POW**

### Tier D — Kém hấp dẫn (57 mã)

**FOX**, **SBT**, **HDC**, **TRC**, **VLB**, **CEO**, **SJS**, **DCM**, **SCR**, **VEF**, **LPB**, **VTP**, **NVB**, **PGB**, **DGC**, **EIB**, **HVN**, **TCX**, **STB**, **IDI**, **FTS**, **GVR**, **BSI**, **DSE**, **GEE**, **VSH**, **VIF**, **TCI**, **MCH**, **BSR**, **CC1**, **MSR**, **CRE**, **MML**, **KSF**, **ASM**, **KDC**, **TCM**, **BFC**, **NT2**, **VSC**, **VIC**, **VEA**, **HND**, **ACV**, **TRA**, **SSB**, **VJC**, **GEX**, **GEL**, **DDV**, **KOS**, **ANV**, **DCL**, **QTP**, **VIX**, **MVN**

### Tier X — Loại (thanh khoản/free float) (0 mã)

*Không có.*

---

## 6. Phân tích theo ngành

### Bất động sản (33 mã | điểm TB: 5.59 | P/E TB: 20.2)

| Mã | Lynch | Tier | Điểm | TV1Y | ROE | P/E | Giá |
|-----|-------|------|------|------|-----|-----|------|
| VRE | Stalw | A | 8.00 | 6 | 15% | 6.8 | 22.250 |
| IJC | Asset | A | 7.22 | 5 | 6% | 7.1 | 5.850 |
| IDC | Asset | A | 7.17 | 6 | 32% | 7.8 | 34.000 |
| NVL | Cycli | B | 6.81 | 9 | 13% | 3.5 | 9.140 |
| TCH | Asset | B | 6.75 | 7 | 7% | 13.4 | 10.650 |
| KDH | Asset | B | 6.49 | 6 | 9% | 8.9 | 12.200 |
| SIP | Stalw | B | 6.49 | 5 | 28% | 7.3 | 41.950 |
| LHG | Asset | B | 6.32 | 6 | 15% | 4.3 | 25.000 |
| VHM | Asset | B | 6.15 | 2 | 38% | 4.2 | 50.500 |
| TAL | Cycli | B | 6.02 | 7 | 16% | 14.3 | 24.050 |
| NLG | Asset | C | 5.87 | 6 | 4% | 17.9 | 17.600 |
| VPI | Cycli | C | 5.72 | 7 | 6% | 78.3 | 61.800 |
| SZC | Asset | C | 5.62 | 6 | 5% | 19.0 | 16.950 |
| KBC | Asset | C | 5.51 | 4 | 7% | 13.9 | 25.800 |
| PDR | Cycli | C | 5.43 | 8 | 4% | 17.5 | 9.400 |

### Thực phẩm & Đồ uống (19 mã | điểm TB: 5.52 | P/E TB: 16.8)

| Mã | Lynch | Tier | Điểm | TV1Y | ROE | P/E | Giá |
|-----|-------|------|------|------|-----|-----|------|
| HAG | Turna | A | 7.87 | 5 | 23% | 5.2 | 13.650 |
| PAN | Asset | B | 6.88 | 5 | 23% | 3.3 | 16.400 |
| VNM | Slow | B | 6.81 | 5 | 35% | 9.8 | 53.200 |
| MSN | Asset | B | 6.61 | 9 | 24% | 9.4 | 61.100 |
| MCM | Slow | B | 6.47 | 6 | 12% | 9.8 | 24.200 |
| VHC | Cycli | C | 5.99 | 5 | 12% | 7.5 | 44.200 |
| FMC | Cycli | C | 5.93 | 6 | 23% | 3.6 | 30.000 |
| BAF | Cycli | C | 5.55 | 6 | 10% | 134.9 | 30.250 |
| QNS | Cycli | C | 5.39 | 5 | 19% | 9.1 | 49.500 |
| MPC | Cycli | C | 5.19 | 5 | — | 7.2 | 11.800 |
| SAB | Slow | C | 5.18 | 5 | 22% | 12.1 | 43.900 |
| DBC | Cycli | C | 5.01 | 4 | 12% | 5.7 | 13.300 |
| SBT | Cycli | D | 5.00 | 5 | 7% | 25.0 | 21.300 |
| IDI | Cycli | D | 4.82 | 5 | 4% | 6.8 | 3.790 |
| MCH | Stalw | D | 4.66 | 5 | 40% | 21.3 | 118.000 |

### Hàng & DV công nghiệp (16 mã | điểm TB: 5.44 | P/E TB: 11.0)

| Mã | Lynch | Tier | Điểm | TV1Y | ROE | P/E | Giá |
|-----|-------|------|------|------|-----|-----|------|
| TV2 | Cycli | A | 7.58 | 8 | 16% | 8.0 | 25.000 |
| DXP | Asset | B | 6.94 | 6 | 21% | 3.5 | 11.300 |
| GMD | Cycli | B | 6.71 | 4 | 19% | 11.2 | 46.500 |
| PHP | Cycli | B | 6.64 | 7 | 21% | 9.2 | 38.600 |
| PVT | Cycli | B | 6.40 | 6 | 16% | 5.9 | 17.550 |
| VIP | Cycli | B | 6.30 | 5 | 5% | 9.6 | 9.620 |
| HAH | Cycli | C | 5.69 | 4 | 26% | 6.9 | 47.000 |
| PVP | Cycli | C | 5.58 | 3 | 16% | 5.1 | 15.850 |
| SGN | Cycli | C | 5.11 | 3 | 21% | 7.0 | 52.800 |
| VTP | Stalw | D | 4.95 | 5 | 19% | 19.9 | 36.500 |
| GEE | Cycli | D | 4.76 | 7 | 32% | 16.0 | 64.700 |
| VSC | Cycli | D | 4.40 | 7 | 5% | 15.2 | 10.350 |
| VEA | Asset | D | 4.28 | 4 | 30% | 5.1 | 30.200 |
| ACV | Stalw | D | 4.21 | 2 | 16% | 11.3 | 33.300 |
| GEX | Cycli | D | 4.07 | 6 | 5% | 21.7 | 16.500 |

### Xây dựng & Vật liệu (18 mã | điểm TB: 5.97 | P/E TB: 15.4)

| Mã | Lynch | Tier | Điểm | TV1Y | ROE | P/E | Giá |
|-----|-------|------|------|------|-----|-----|------|
| HHV | Asset | A | 7.47 | 7 | 7% | 6.7 | 8.010 |
| CTI | Cycli | A | 7.22 | 6 | 10% | 6.6 | 16.050 |
| VGC | Cycli | A | 7.07 | 7 | 21% | 9.4 | 37.450 |
| DPG | Cycli | B | 6.78 | 8 | 15% | 7.4 | 26.100 |
| BMP | Stalw | B | 6.56 | 6 | 41% | 8.0 | 122.500 |
| HT1 | Cycli | B | 6.46 | 6 | 8% | 11.5 | 12.050 |
| FCN | Cycli | B | 6.45 | 6 | 8% | 8.8 | 8.500 |
| LCG | Cycli | B | 6.27 | 8 | 6% | 6.8 | 4.990 |
| VCG | Asset | B | 6.21 | 7 | 9% | 7.3 | 11.800 |
| CTD | Turna | B | 6.04 | 6 | 8% | 9.4 | 67.500 |
| NTP | Stalw | C | 5.89 | 2 | 28% | 9.2 | 54.600 |
| CTR | Stalw | C | 5.69 | 7 | 30% | 10.4 | 54.500 |
| PC1 | Cycli | C | 5.46 | 7 | 17% | 7.0 | 16.500 |
| VCS | Cycli | C | 5.24 | 6 | 11% | 7.7 | 27.800 |
| CII | Asset | C | 5.01 | 5 | 1% | 64.0 | 10.050 |

### Dầu khí (5 mã | điểm TB: 5.76 | P/E TB: 8.7)

| Mã | Lynch | Tier | Điểm | TV1Y | ROE | P/E | Giá |
|-----|-------|------|------|------|-----|-----|------|
| PVS | Cycli | A | 7.38 | 6 | 13% | 7.4 | 25.300 |
| PVD | Cycli | B | 6.00 | 6 | 5% | 15.3 | 14.950 |
| PLX | Cycli | C | 5.78 | 6 | 15% | 8.7 | 25.850 |
| OIL | Cycli | C | 5.01 | 5 | 11% | 8.7 | 10.100 |
| BSR | Cycli | D | 4.63 | 2 | 39% | 3.4 | 18.900 |

### Ngân hàng (24 mã | điểm TB: 5.87 | P/E TB: 18.1)

| Mã | Lynch | Tier | Điểm | TV1Y | ROE | P/E | Giá |
|-----|-------|------|------|------|-----|-----|------|
| SHB | Stalw | A | 7.37 | 6 | 19% | 4.0 | 10.200 |
| MBB | Fast | A | 7.27 | 7 | 22% | 5.4 | 17.250 |
| ACB | Stalw | B | 6.82 | 7 | 16% | 6.7 | 18.550 |
| VPB | Stalw | B | 6.75 | 7 | 18% | 5.8 | 18.000 |
| TPB | Stalw | B | 6.72 | 6 | 18% | 4.4 | 11.600 |
| VIB | Slow | B | 6.67 | 7 | 16% | 6.3 | 12.950 |
| HDB | Stalw | B | 6.58 | 7 | 23% | 6.8 | 20.200 |
| CTG | Stalw | B | 6.49 | 5 | 22% | 5.2 | 28.400 |
| TCB | Stalw | B | 6.49 | 7 | 16% | 6.8 | 18.300 |
| NAB | Stalw | B | 6.17 | 6 | 19% | 5.4 | 11.700 |
| ABB | Turna | B | 6.05 | 5 | 22% | 9.3 | 15.800 |
| VCB | Stalw | C | 5.88 | 6 | 17% | 8.8 | 43.950 |
| BID | Stalw | C | 5.84 | 6 | 19% | 6.1 | 23.000 |
| MSB | Stalw | C | 5.70 | 7 | 14% | 11.8 | 15.850 |
| KLB | Stalw | C | 5.63 | 6 | 22% | 10.0 | 26.750 |

### Bán lẻ (4 mã | điểm TB: 6.45 | P/E TB: 10.0)

| Mã | Lynch | Tier | Điểm | TV1Y | ROE | P/E | Giá |
|-----|-------|------|------|------|-----|-----|------|
| SAS | Stalw | A | 7.17 | 6 | 48% | 4.3 | 29.500 |
| FRT | Fast | B | 6.85 | 7 | 29% | 18.9 | 144.000 |
| MWG | Stalw | B | 6.00 | 4 | 30% | 8.6 | 65.000 |
| DGW | Cycli | C | 5.78 | 7 | 27% | 8.2 | 34.750 |

### Hóa chất (12 mã | điểm TB: 5.44 | P/E TB: 7.2)

| Mã | Lynch | Tier | Điểm | TV1Y | ROE | P/E | Giá |
|-----|-------|------|------|------|-----|-----|------|
| DPR | Cycli | A | 7.08 | 8 | 16% | 7.0 | 16.950 |
| DRI | Cycli | B | 6.73 | 8 | 29% | 4.4 | 12.500 |
| PHR | Cycli | B | 6.40 | 8 | 24% | 5.7 | 25.800 |
| AAA | Cycli | C | 5.74 | 4 | 10% | 4.0 | 5.970 |
| DPM | Cycli | C | 5.69 | 2 | 14% | 6.9 | 16.000 |
| PLC | Cycli | C | 5.39 | 5 | 13% | 7.5 | 17.600 |
| TRC | Cycli | D | 4.99 | 2 | 13% | 7.9 | 17.950 |
| DCM | Cycli | D | 4.98 | 3 | 24% | 5.0 | 25.850 |
| DGC | Cycli | D | 4.93 | 2 | 13% | 6.4 | 31.700 |
| GVR | Cycli | D | 4.81 | 6 | 15% | 11.9 | 25.100 |
| BFC | Cycli | D | 4.48 | 5 | 18% | 14.4 | 65.000 |
| DDV | Cycli | D | 4.00 | 5 | 17% | 4.9 | 13.300 |

### Tiện ích (11 mã | điểm TB: 5.27 | P/E TB: 7.6)

| Mã | Lynch | Tier | Điểm | TV1Y | ROE | P/E | Giá |
|-----|-------|------|------|------|-----|-----|------|
| BWE | Stalw | B | 6.98 | 6 | 19% | 8.4 | 41.000 |
| REE | Asset | C | 5.98 | 6 | 13% | 9.7 | 43.000 |
| HDG | Cycli | C | 5.97 | 3 | 8% | 7.5 | 14.900 |
| GAS | Cycli | C | 5.77 | 5 | 21% | 11.0 | 67.300 |
| GEG | Asset | C | 5.61 | 8 | 8% | 9.8 | 10.850 |
| VCP | Cycli | C | 5.52 | 6 | 29% | 4.5 | 37.700 |
| POW | Cycli | C | 5.00 | 2 | 18% | 5.4 | 12.400 |
| VSH | Cycli | D | 4.75 | 4 | 17% | 11.1 | 39.750 |
| NT2 | Cycli | D | 4.41 | 4 | 28% | 4.5 | 22.750 |
| HND | Cycli | D | 4.27 | 5 | 9% | 8.0 | 7.900 |
| QTP | Cycli | D | 3.68 | 2 | 21% | 3.6 | 10.000 |

### Nguyên vật liệu (9 mã | điểm TB: 5.71 | P/E TB: 8.8)

| Mã | Lynch | Tier | Điểm | TV1Y | ROE | P/E | Giá |
|-----|-------|------|------|------|-----|-----|------|
| HPG | Cycli | B | 6.97 | 6 | 20% | 5.6 | 18.350 |
| DHC | Cycli | B | 6.43 | 5 | 25% | 5.9 | 30.100 |
| TVN | Cycli | B | 6.09 | 7 | 19% | 3.3 | 8.500 |
| VGS | Cycli | B | 6.09 | 6 | 20% | 3.9 | 17.700 |
| PTB | Asset | C | 5.79 | 5 | 15% | 5.3 | 27.850 |
| NKG | Cycli | C | 5.52 | 6 | 3% | 20.9 | 10.300 |
| HSG | Cycli | C | 5.15 | 7 | 5% | 12.5 | 9.620 |
| VIF | Cycli | D | 4.73 | — | 10% | 9.6 | 14.600 |
| MSR | Cycli | D | 4.61 | 6 | 33% | 12.0 | 49.500 |

### Dịch vụ tài chính (17 mã | điểm TB: 5.48 | P/E TB: 19.2)

| Mã | Lynch | Tier | Điểm | TV1Y | ROE | P/E | Giá |
|-----|-------|------|------|------|-----|-----|------|
| EVF | Cycli | B | 6.96 | 7 | 11% | 8.0 | 10.500 |
| MBS | Cycli | B | 6.57 | 7 | 12% | 11.6 | 14.100 |
| SSI | Cycli | B | 6.53 | 6 | 12% | 11.4 | 16.900 |
| SHS | Cycli | B | 6.37 | 6 | 6% | 14.2 | 11.500 |
| VCI | Cycli | B | 6.33 | 7 | 8% | 12.9 | 15.700 |
| VCK | Cycli | B | 6.03 | 6 | 14% | 14.4 | 25.200 |
| ORS | Cycli | C | 5.61 | 5 | 4% | 23.4 | 13.000 |
| CTS | Cycli | C | 5.60 | 5 | 13% | 51.4 | 21.050 |
| HCM | Cycli | C | 5.31 | 6 | 8% | 25.5 | 21.950 |
| VPX | Cycli | C | 5.31 | 5 | 11% | 9.2 | 12.800 |
| VND | Cycli | C | 5.17 | 5 | 10% | 8.6 | 11.900 |
| TCX | Cycli | D | 4.84 | 5 | 14% | 12.2 | 22.850 |
| FTS | Cycli | D | 4.81 | 5 | 9% | 16.6 | 17.500 |
| BSI | Cycli | D | 4.80 | 5 | 8% | 15.6 | 27.200 |
| DSE | Cycli | D | 4.78 | 5 | 3% | 54.8 | 18.550 |

### Công nghệ (3 mã | điểm TB: 6.32 | P/E TB: 9.9)

| Mã | Lynch | Tier | Điểm | TV1Y | ROE | P/E | Giá |
|-----|-------|------|------|------|-----|-----|------|
| ELC | Asset | B | 6.83 | 7 | 10% | 8.8 | 10.200 |
| FPT | Stalw | B | 6.15 | 6 | 26% | 8.6 | 47.100 |
| CMG | Stalw | C | 5.98 | 5 | 12% | 12.4 | 19.000 |

### Y tế (4 mã | điểm TB: 5.15 | P/E TB: 11.6)

| Mã | Lynch | Tier | Điểm | TV1Y | ROE | P/E | Giá |
|-----|-------|------|------|------|-----|-----|------|
| DHG | Slow | B | 6.49 | 7 | 23% | 12.0 | 78.500 |
| DBD | Stalw | B | 6.09 | 5 | 18% | 12.5 | 41.650 |
| TRA | Slow | D | 4.12 | 5 | 17% | 10.3 | 30.800 |
| DCL | Asset | D | 3.90 | 5 | -1% | -41.5 | 8.410 |

### Hàng tiêu dùng cá nhân (8 mã | điểm TB: 5.52 | P/E TB: 5.6)

| Mã | Lynch | Tier | Điểm | TV1Y | ROE | P/E | Giá |
|-----|-------|------|------|------|-----|-----|------|
| VGT | Asset | B | 6.43 | — | 15% | 4.2 | 9.800 |
| TNG | Cycli | C | 5.97 | 6 | 23% | 4.2 | 15.600 |
| STK | Cycli | C | 5.80 | 7 | -1% | -12.2 | 7.850 |
| TLG | Stalw | C | 5.74 | 4 | 20% | 10.6 | 54.100 |
| PPH | Asset | C | 5.62 | 4 | 23% | 4.0 | 26.000 |
| MSH | Cycli | C | 5.09 | 6 | 34% | 5.1 | 28.650 |
| PNJ | Asset | C | 5.02 | 1 | 16% | 3.6 | 12.050 |
| TCM | Cycli | D | 4.50 | 5 | 8% | 7.5 | 13.000 |

### Ô tô & Phụ tùng (4 mã | điểm TB: 5.64 | P/E TB: 28.0)

| Mã | Lynch | Tier | Điểm | TV1Y | ROE | P/E | Giá |
|-----|-------|------|------|------|-----|-----|------|
| CSM | Cycli | C | 5.83 | 6 | 0% | -267.6 | 9.190 |
| HUT | Cycli | C | 5.74 | 5 | 2% | 46.8 | 12.200 |
| DRC | Cycli | C | 5.55 | 6 | 5% | 12.7 | 8.200 |
| HHS | Asset | C | 5.42 | — | 2% | 24.4 | 6.800 |

### Bảo hiểm (2 mã | điểm TB: 5.44 | P/E TB: 11.3)

| Mã | Lynch | Tier | Điểm | TV1Y | ROE | P/E | Giá |
|-----|-------|------|------|------|-----|-----|------|
| PVI | Stalw | C | 5.68 | 5 | 15% | 11.8 | 60.000 |
| BVH | Stalw | C | 5.19 | 5 | 14% | 10.9 | 49.500 |

### Du lịch & Giải trí (4 mã | điểm TB: 5.02 | P/E TB: 29.0)

| Mã | Lynch | Tier | Điểm | TV1Y | ROE | P/E | Giá |
|-----|-------|------|------|------|-----|-----|------|
| VPL | Cycli | C | 5.67 | 4 | 8% | 46.6 | 91.100 |
| SCS | Stalw | C | 5.46 | 4 | 44% | 4.8 | 37.600 |
| HVN | Turna | D | 4.87 | 1 | 48% | 15.7 | 20.500 |
| VJC | Cycli | D | 4.08 | 2 | 9% | 48.8 | 139.800 |

---

## 7. Biến động tuần (Score Revision)

### 📈 Tăng điểm mạnh nhất

| Mã | Tier | Tổng | Δ tuần | Lý do chính |
|-----|------|------|--------|-------------|
| **MML** | D | 4.57 | **+1.30** | — |
| **PHR** | B | 6.40 | **+1.24** | C→B |
| **NLG** | C | 5.87 | **+1.23** | TV1Y +4, D→C |
| **DRC** | C | 5.55 | **+1.19** | — |
| **NTC** | C | 5.15 | **+1.14** | TV1Y +1, D→C |
| **DHG** | B | 6.49 | **+1.13** | — |
| **DSE** | D | 4.78 | **+1.09** | — |
| **VCG** | B | 6.21 | **+1.09** | TV1Y +6, C→B |
| **PIV** | C | 5.03 | **+1.01** | D→C |
| **GVR** | D | 4.81 | **+0.98** | — |
| **HND** | D | 4.27 | **+0.97** | — |
| **VIP** | B | 6.30 | **+0.97** | — |
| **VCK** | B | 6.03 | **+0.95** | C→B |
| **VPL** | C | 5.67 | **+0.91** | — |
| **SGN** | C | 5.11 | **+0.88** | — |

### 📉 Giảm điểm mạnh nhất

| Mã | Tier | Tổng | Δ tuần | Lý do chính |
|-----|------|------|--------|-------------|
| KBC | C | 5.51 | **-1.24** | TV1Y -3, B→C |
| KSF | D | 4.53 | **-1.20** | C→D |
| DGW | C | 5.78 | **-1.14** | TV1Y -1, B→C |
| VHM | B | 6.15 | **-1.14** | TV1Y -5, A→B |
| FTS | D | 4.81 | **-1.06** | C→D |
| PVS | A | 7.38 | **-0.87** | TV1Y -1, S→A |
| VJC | D | 4.08 | **-0.80** | — |
| HSG | C | 5.15 | **-0.79** | — |
| VSC | D | 4.40 | **-0.67** | C→D |
| MSR | D | 4.61 | **-0.65** | C→D |
| DPM | C | 5.69 | **-0.63** | TV1Y -2, B→C |
| VND | C | 5.17 | **-0.63** | — |
| ANV | D | 3.92 | **-0.58** | TV1Y -1 |
| AAA | C | 5.74 | **-0.56** | B→C |
| LCG | B | 6.27 | **-0.53** | — |

---

## 8. Thống kê

| Chỉ tiêu | Giá trị |
|----------|---------|
| Tổng số CK | 194 |
| Có định tính | 183 |
| Tier S | 0 |
| Tier A | 13 |
| Tier B | 53 |
| Tier C | 71 |
| Tier D | 57 |
| Tier X | 0 |
| P/E trung vị | 9.2x |
| Có upside >20% | 100 |
| Foreign room <5% | 34 |
| Liquidity >5B/ngày | 140 |

---

*Báo cáo tự động — 25/12/2026*