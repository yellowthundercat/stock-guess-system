# Báo Cáo Phân Tích & Xếp Hạng Cổ Phiếu Việt Nam (v2)

**Ngày:** 01/05/2026  |  **Tổng:** 173 mã  |  **Có định tính:** 157

**Lưu ý:** Không khuyến nghị mua/bán. Chỉ là công cụ sàng lọc.

---

## 1. Phương pháp

| Nhóm | Trọng số | Tiêu chí |
|------|----------|----------|
| **Quality** | 25% | ROE, Growth (5Y CAGR + TTM), Margin, D/E, DivYield, Liquidity |
| **Valuation** | 20% | P/E vs ngành (7%), P/E percentile (4%), P/B vs ngành (4%), PEG (3%) |
| **Outlook** | 35% | TV1Y (13%) + TV3Y (8%) + Revision tuần (4%) |
| **Cash flow & Momentum** | 15% | Foreign room (4%) + Momentum (8%) + Breakout (3%) |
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
| 1 | **DPR** | Hóa chất | Cycli | A | **7.73** | — | 7 | 13% | -45% | 10.9 | 41.200 | 18.3B |
| 2 | **PHR** | Hóa chất | Cycli | A | **7.69** | — | 8 | 13% | -71% | 12.6 | 61.400 | 12.1B |
| 3 | **SCS** | Du lịch & Gi | Stalw | A | **7.67** | — | 7 | 48% | +11% | 7.1 | 52.500 | 7.6B |
| 4 | **HCM** | Dịch vụ tài  | Cycli | A | **7.45** | — | 8 | 10% | +40% | 23.2 | 26.750 | 418.2B |
| 5 | **IDC** | Bất động sản | Stalw | A | **7.34** | — | 7 | 32% | +26% | 8.9 | 45.200 | 97.6B |
| 6 | **VRE** | Bất động sản | Stalw | A | **7.16** | — | 6 | 14% | +145% | 10.7 | 32.300 | 228.2B |
| 7 | **HPG** | Nguyên vật l | Cycli | A | **7.16** | — | 9 | 13% | +38% | 13.8 | 27.750 | 989.3B |
| 8 | **BMP** | Xây dựng & V | Stalw | A | **7.15** | — | 7 | 42% | +13% | 9.6 | 145.600 | 31.2B |
| 9 | **TRC** | Hóa chất | Cycli | A | **7.11** | — | 7 | 13% | -69% | 7.9 | 74.000 | 2.9B |
| 10 | **TCH** | Bất động sản | Cycli | A | **7.07** | — | 8 | 3% | -83% | 85.2 | 18.150 | 194.8B |
| 11 | **PAN** | Thực phẩm &  | Fast | A | **7.05** | — | 7 | 13% | +17% | 5.7 | 31.500 | 25.8B |
| 12 | **DXG** | Bất động sản | Cycli | A | **7.03** | — | 7 | 2% | -96% | 74.0 | 15.350 | 251.3B |
| 13 | **TPB** | Ngân hàng | Stalw | B | **6.99** | — | 7 | 18% | +49% | 6.1 | 16.250 | 116.7B |
| 14 | **VPB** | Ngân hàng | Fast | B | **6.99** | — | 8 | 16% | +72% | 8.0 | 26.500 | 393.0B |
| 15 | **PDR** | Bất động sản | Cycli | B | **6.96** | — | 7 | 4% | -15% | 27.5 | 16.450 | 171.0B |
| 16 | **SHB** | Ngân hàng | Stalw | B | **6.96** | — | 7 | 19% | +14% | 6.0 | 14.550 | 1134.7B |
| 17 | **NAB** | Ngân hàng | Fast | B | **6.91** | — | 5 | 19% | +18% | 5.8 | 14.100 | 22.4B |
| 18 | **PVS** | Dầu khí | Fast | B | **6.86** | — | 6 | 13% | +46% | 10.5 | 38.000 | 173.4B |
| 19 | **GEX** | Hàng & DV cô | Cycli | B | **6.86** | — | 3 | 10% | -97% | 23.7 | 39.100 | 345.9B |
| 20 | **PVT** | Hàng & DV cô | Cycli | B | **6.86** | — | 7 | 13% | +27% | 9.9 | 22.000 | 161.1B |

---

## 3. Phân tích chi tiết Top 10

### 1. DPR — Hóa chất

**Tier A** — Tổng điểm **7.73/10** (base 6.90 × Lynch 1.12)
**Lynch Category:** Cyclical — Cyclical sector (Chemicals); 5Y CAGR -6.86, TTM -44.69 | Cycle: Trough

| Chỉ tiêu | Giá trị |
|----------|---------|
| Giá / Vốn hóa | 41.200 VND / 3,580B VND |
| P/E / P/B / EV/EBITDA | 10.9x / 1.35 / 2.1x |
| ROE / ROA | 13.1% / 7.3% |
| Growth TTM (DT/LN) | -34.0% / -44.7% |
| 5Y CAGR (DT/LN) | -0.4% / -6.9% |
| Margin (Gross/Net) | 38.8% / 24.6% |
| D/E | 0.0% |
| Dividend Yield | 4.85% |
| Foreign Room còn | 46.9% (3.1% / max 50%) |
| Thanh khoản TB 1M | 18.3 tỷ/ngày |
| Khuyến nghị CTCK | **Mua 4** / Giữ 1 / Bán 0 (Target: 48,288) |
| Triển vọng 1Y / 3Y | **7** / **7** |

**Động lực:** KCN Bắc Đồng Phú GĐ2 cho thuê từ 2026; KCN Nam Đồng Phú GĐ2 từ 2027; FPTS dự phóng DT KCN ~1.700 tỷ 2027; LNST Q3/2025 +210% YoY giá cao su +6% YoY sản lượng +7%; cổ tức ổn định 20%

**Rủi ro:** Tiến độ cho thuê KCN có thể chậm vướng pháp lý; giá cao su phụ thuộc thị trường quốc tế; diện tích cao su thu hẹp

**Cảnh báo:** Cyclical Trough — tích lũy

---

### 2. PHR — Hóa chất

**Tier A** — Tổng điểm **7.69/10** (base 6.87 × Lynch 1.12)
**Lynch Category:** Cyclical — Cyclical sector (Chemicals); 5Y CAGR -7.72, TTM -71.1 | Cycle: Trough

| Chỉ tiêu | Giá trị |
|----------|---------|
| Giá / Vốn hóa | 61.400 VND / 8,320B VND |
| P/E / P/B / EV/EBITDA | 12.6x / 1.93 / 6.0x |
| ROE / ROA | 13.0% / 8.4% |
| Growth TTM (DT/LN) | -20.4% / -71.1% |
| 5Y CAGR (DT/LN) | -2.2% / -7.7% |
| Margin (Gross/Net) | 31.4% / 14.1% |
| D/E | 0.5% |
| Dividend Yield | 2.20% |
| Foreign Room còn | 35.3% (13.7% / max 49%) |
| Thanh khoản TB 1M | 12.1 tỷ/ngày |
| Khuyến nghị CTCK | **Mua 7** / Giữ 2 / Bán 0 (Target: 71,212) |
| Triển vọng 1Y / 3Y | **8** / **8** |

**Động lực:** Vietcap LNST 2026F +103% đạt 1.044 tỷ; bồi thường KCN Bắc Tân Uyên 1 ghi nhận toàn bộ 2026-27; VSIP III; cao su giá tốt; ROE 23.2%

**Rủi ro:** Bồi thường KCN là 1 lần không lặp lại; giá cao su biến động; tiến độ pháp lý KCN; định giá P/B 1.5x dự phóng

**Cảnh báo:** Cyclical Trough — tích lũy

---

### 3. SCS — Du lịch & Giải trí

**Tier A** — Tổng điểm **7.67/10** (base 7.67 × Lynch 1.00)
**Lynch Category:** Stalwart — (AI override) Saigon Cargo Service: 'vị trí độc quyền sân bay Tân Sơn Nhất'; ROE 48.5% exceptional; LNST 2026F +7.7% ổn định; infrastructure monopoly = Stalwart, không phải Slow (SHS 2/2026)

| Chỉ tiêu | Giá trị |
|----------|---------|
| Giá / Vốn hóa | 52.500 VND / 5,359B VND |
| P/E / P/B / EV/EBITDA | 7.1x / 3.09 / 4.0x |
| ROE / ROA | 48.5% / 38.1% |
| Growth TTM (DT/LN) | +11.2% / +10.6% |
| 5Y CAGR (DT/LN) | +9.7% / +6.7% |
| Margin (Gross/Net) | 72.9% / 57.5% |
| D/E | 6.3% |
| Dividend Yield | 10.48% |
| Foreign Room còn | 19.1% (10.9% / max 30%) |
| Thanh khoản TB 1M | 7.6 tỷ/ngày |
| Khuyến nghị CTCK | **Mua 3** / Giữ 3 / Bán 0 (Target: 69,881) |
| Triển vọng 1Y / 3Y | **7** / **7** |

**Động lực:** SHS Feb 2026 KHẢ QUAN; LNST 2026F +7.7% đạt 809 tỷ; vị thế độc quyền sân bay Tân Sơn Nhất; biên LNST 62.8%; chuẩn bị tham gia Long Thành 2026; ROE >50%

**Rủi ro:** Cạnh tranh khi Long Thành đi vào hoạt động; hết ưu đãi thuế đẩy thuế suất từ 10% lên 20%; sản lượng nội địa giảm; vốn hóa nhỏ

---

### 4. HCM — Dịch vụ tài chính

**Tier A** — Tổng điểm **7.45/10** (base 6.57 × Lynch 1.08)
**Lynch Category:** Cyclical — (AI override) Chứng khoán HSC financial-cycle; 5Y CAGR chỉ 2.56% (không đủ tiêu chí Fast); 'phụ thuộc biến động TTCK; rủi ro tín dụng margin' (VPBS ĐHCĐ 4/2026); Cycle=Early: 2026F doanh thu +50%, LNTT +56%; cho vay margin bùng nổ; thành lập VIFC-HCMC | Cycle: Early

| Chỉ tiêu | Giá trị |
|----------|---------|
| Giá / Vốn hóa | 26.750 VND / 28,889B VND |
| P/E / P/B / EV/EBITDA | 23.2x / 2.01 / — |
| ROE / ROA | 10.3% / 3.0% |
| Growth TTM (DT/LN) | +18.3% / +40.5% |
| 5Y CAGR (DT/LN) | +4.2% / +2.6% |
| Margin (Gross/Net) | 39.2% / 22.8% |
| D/E | 212.4% |
| Dividend Yield | 2.99% |
| Foreign Room còn | 14.2% (34.8% / max 49%) |
| Thanh khoản TB 1M | 418.2 tỷ/ngày |
| Khuyến nghị CTCK | **Mua 2** / Giữ 1 / Bán 0 (Target: 31,027) |
| Triển vọng 1Y / 3Y | **8** / **7** |

**Động lực:** LNTT 2026 KH +56% (VPBS ĐHCĐ 4/2026); doanh thu KH +50%; cho vay margin +61%; tự doanh +30%; tư vấn TC +136%; thành lập công ty con tại VIFC-HCMC dành riêng NĐT nước ngoài

**Rủi ro:** Phụ thuộc biến động TTCK; cạnh tranh phí môi giới; rủi ro tín dụng margin chạm trần 2 lần VCSH cần tăng vốn; pha loãng EPS từ phát hành 270 triệu cổ phiếu

**Cảnh báo:** Cyclical Early — phục hồi; 🎯 Conviction mạnh (FA + catalyst + market)

---

### 5. IDC — Bất động sản

**Tier A** — Tổng điểm **7.34/10** (base 7.34 × Lynch 1.00)
**Lynch Category:** Stalwart — 5Y CAGR 17.5%, ROE 32%, large-cap

| Chỉ tiêu | Giá trị |
|----------|---------|
| Giá / Vốn hóa | 45.200 VND / 17,153B VND |
| P/E / P/B / EV/EBITDA | 8.9x / 2.66 / 22.1x |
| ROE / ROA | 31.9% / 9.2% |
| Growth TTM (DT/LN) | +10.5% / +25.6% |
| 5Y CAGR (DT/LN) | +12.3% / +17.5% |
| Margin (Gross/Net) | 32.7% / 25.0% |
| D/E | 71.1% |
| Dividend Yield | 3.32% |
| Foreign Room còn | 32.3% (16.7% / max 49%) |
| Thanh khoản TB 1M | 97.6 tỷ/ngày |
| Khuyến nghị CTCK | **Mua 14** / Giữ 6 / Bán 0 (Target: 54,165) |
| Triển vọng 1Y / 3Y | **7** / **8** |

**Động lực:** KH 2026 LNTT 2.903 tỷ (-0.5%); 100ha bàn giao 2026; Vinh Quang vào KD cuối 2026; Tân Phước 1 ký MoU Q3-Q4/2026; FDI China+1 dài hạn; cổ tức 40% duy trì

**Rủi ro:** KH 2026 LNTT -0.5%; thuế quan FDI thận trọng; 2026 chưa phải năm bứt phá theo BLĐ; phụ thuộc FDI ngắn hạn

---

### 6. VRE — Bất động sản

**Tier A** — Tổng điểm **7.16/10** (base 7.16 × Lynch 1.00)
**Lynch Category:** Stalwart — (AI override) Vincom Retail mall operator: doanh thu cho thuê BĐS recurring; tỷ lệ lấp đầy 88,9%; mở 1-5 TTTM/năm; cốt lõi +11,8% ổn định, ROE 14% (KBSV 4/2026)

| Chỉ tiêu | Giá trị |
|----------|---------|
| Giá / Vốn hóa | 32.300 VND / 73,396B VND |
| P/E / P/B / EV/EBITDA | 10.7x / 1.47 / 7.1x |
| ROE / ROA | 14.2% / 10.9% |
| Growth TTM (DT/LN) | +8.7% / +145.0% |
| 5Y CAGR (DT/LN) | +9.2% / +30.4% |
| Margin (Gross/Net) | 52.4% / 115.0% |
| D/E | 13.2% |
| Dividend Yield | 0.00% |
| Foreign Room còn | 36.7% (12.3% / max 49%) |
| Thanh khoản TB 1M | 228.2 tỷ/ngày |
| Khuyến nghị CTCK | **Mua 4** / Giữ 7 / Bán 0 (Target: 35,227) |
| Triển vọng 1Y / 3Y | **6** / **7** |

**Động lực:** ACBS MUA giá MT 36.000; Q1/2026 LNST +36% svck; LNST 2026F 5.581 tỷ; mảng cho thuê cốt lõi +11.8% loại trừ chuyển nhượng; tỷ lệ lấp đầy 88.9%; 3 TTTM mới 2025; mở mới Vincom Plaza Đan Phượng Q3/2026; 2027-2028 mở rộng 3-5 TTTM

**Rủi ro:** LNST 2026F -13.4% headline do mất khoản đột biến 2025; chậm bàn giao BĐS Quảng Ninh và Hải Phòng; TMĐT cạnh tranh; VPBS KHÁC giá MT 31.600 thấp hơn giá hiện tại

**Cảnh báo:** 🚀 Breakout mạnh (8.4/10, 39d, vol 2.9x)

---

### 7. HPG — Nguyên vật liệu

**Tier A** — Tổng điểm **7.16/10** (base 6.63 × Lynch 1.08)
**Lynch Category:** Cyclical — Cyclical sector (Basic Resources); 5Y CAGR -22.27, TTM 37.56 | Cycle: Early

| Chỉ tiêu | Giá trị |
|----------|---------|
| Giá / Vốn hóa | 27.750 VND / 212,994B VND |
| P/E / P/B / EV/EBITDA | 13.8x / 1.65 / 20.8x |
| ROE / ROA | 12.5% / 6.3% |
| Growth TTM (DT/LN) | +33.9% / +37.6% |
| 5Y CAGR (DT/LN) | +0.7% / -22.3% |
| Margin (Gross/Net) | 13.8% / 8.4% |
| D/E | 70.2% |
| Dividend Yield | 0.00% |
| Foreign Room còn | 26.3% (22.7% / max 49%) |
| Thanh khoản TB 1M | 989.3 tỷ/ngày |
| Khuyến nghị CTCK | **Mua 26** / Giữ 4 / Bán 0 (Target: 35,469) |
| Triển vọng 1Y / 3Y | **9** / **8** |

**Động lực:** LNST 2026F KH +42% 22.000 tỷ (YUANTA 4/2026); Q1/2026 LNST 9.000 tỷ vượt KH; DQ2 sản lượng +28% YoY; thép đường ray COD Q2/2027; giá bán bình quân cải thiện

**Rủi ro:** Chi phí đầu vào quặng/than biến động; cạnh tranh thép TQ dư thừa công suất; lợi nhuận Q1 bao gồm 3.800 tỷ bất thường KCN Phố Nối; phụ thuộc giá thép toàn cầu

**Cảnh báo:** Cyclical Early — phục hồi

---

### 8. BMP — Xây dựng & Vật liệu

**Tier A** — Tổng điểm **7.15/10** (base 7.15 × Lynch 1.00)
**Lynch Category:** Stalwart — (AI override) Bình Minh Plastics: Revenue 5Y CAGR chỉ 1.4% (flat); NetProfit CAGR 27.89% là margin expansion từ PVC giá rẻ, KHÔNG phải structural growth; 2026F revenue +4%, 2027F LNST +2% — profile Stalwart (dominant market, ROE 41%, net cash); DivYield 9% là bonus, ROE 41% loại trừ Slow

| Chỉ tiêu | Giá trị |
|----------|---------|
| Giá / Vốn hóa | 145.600 VND / 11,919B VND |
| P/E / P/B / EV/EBITDA | 9.6x / 3.75 / 5.7x |
| ROE / ROA | 41.6% / 33.9% |
| Growth TTM (DT/LN) | +22.2% / +13.2% |
| 5Y CAGR (DT/LN) | +1.4% / +27.9% |
| Margin (Gross/Net) | 47.0% / 20.3% |
| D/E | 1.9% |
| Dividend Yield | 8.76% |
| Foreign Room còn | 19.5% (80.5% / max 100%) |
| Thanh khoản TB 1M | 31.2 tỷ/ngày |
| Khuyến nghị CTCK | **Mua 12** / Giữ 11 / Bán 0 (Target: 175,615) |
| Triển vọng 1Y / 3Y | **7** / **7** |

**Động lực:** Sản lượng 2025 +18% svck; biên LNG cao nhờ giá PVC thấp; LNST 2026F +16% đạt 1.424 tỷ; cổ tức tiền mặt 8.7%; ROE 47%; nợ vay/TS chỉ 1.6%

**Rủi ro:** Biến động giá PVC toàn cầu; chi phí chiết khấu tăng mạnh 14.9%; cạnh tranh ống nhựa nội địa; tăng trưởng phụ thuộc BĐS và hạ tầng

---

### 9. TRC — Hóa chất

**Tier A** — Tổng điểm **7.11/10** (base 6.55 × Lynch 1.12)
**Lynch Category:** Cyclical — Cyclical sector (Chemicals); 5Y CAGR 31.83, TTM -68.8 | Cycle: Trough

| Chỉ tiêu | Giá trị |
|----------|---------|
| Giá / Vốn hóa | 74.000 VND / 2,220B VND |
| P/E / P/B / EV/EBITDA | 7.9x / 1.00 / 4.3x |
| ROE / ROA | 12.9% / 11.2% |
| Growth TTM (DT/LN) | -16.8% / -68.8% |
| 5Y CAGR (DT/LN) | +17.4% / +31.8% |
| Margin (Gross/Net) | 30.3% / 15.2% |
| D/E | 0.0% |
| Dividend Yield | 3.38% |
| Foreign Room còn | 48.3% (0.7% / max 49%) |
| Thanh khoản TB 1M | 2.9 tỷ/ngày |
| Khuyến nghị CTCK | **Mua 2** / Giữ 0 / Bán 0 (Target: 86,463) |
| Triển vọng 1Y / 3Y | **7** / **6** |

**Động lực:** ABS Mar 2026 MUA giá MT 84300 upside 15.5%; LNST 2025 +17.5% đạt 260 tỷ; doanh thu kỷ lục 844 tỷ; giá cao su neo cao do thiếu hụt nguồn cung; biên LNG cao

**Rủi ro:** Không có dự phóng 2026F số cụ thể; biên LN Q4/2025 giảm mạnh xuống 30.3%; biến động giá cao su; thời tiết; cạnh tranh cao su tổng hợp

**Cảnh báo:** Setup breakout (7.9/10, 32d); Cyclical Trough — tích lũy; Thanh khoản đủ cho position nhỏ (<50M) (2.9B/ngày)

---

### 10. TCH — Bất động sản

**Tier A** — Tổng điểm **7.07/10** (base 6.54 × Lynch 1.12)
**Lynch Category:** Cyclical — Cyclical sector (Real Estate); 5Y CAGR 6.59, TTM -82.9 | Cycle: Trough

| Chỉ tiêu | Giá trị |
|----------|---------|
| Giá / Vốn hóa | 18.150 VND / 16,555B VND |
| P/E / P/B / EV/EBITDA | 85.2x / 1.44 / 25.4x |
| ROE / ROA | 3.0% / 1.8% |
| Growth TTM (DT/LN) | -79.7% / -82.9% |
| 5Y CAGR (DT/LN) | +7.0% / +6.6% |
| Margin (Gross/Net) | 7.5% / 16.2% |
| D/E | 2.7% |
| Dividend Yield | 0.00% |
| Foreign Room còn | 37.2% (13.8% / max 51%) |
| Thanh khoản TB 1M | 194.8 tỷ/ngày |
| Khuyến nghị CTCK | **Mua 1** / Giữ 2 / Bán 0 (Target: 20,951) |
| Triển vọng 1Y / 3Y | **8** / **7** |

**Động lực:** VCBS Mar 2026 MUA giá MT 22206 upside 33%; LNST 2026F 1625 tỷ (+60%); Hoàng Huy Commerce/Green River bàn giao; Swan Lake và Prince Park ghi nhận doanh thu; quỹ đất Hải Phòng

**Rủi ro:** Tiến độ bàn giao phụ thuộc pháp lý; thị trường BĐS Hải Phòng; lãi suất tăng ảnh hưởng cầu; Return_6M -12.1%

**Cảnh báo:** Cyclical Trough — tích lũy; ⚠ Phân kỳ analyst-market (1Y=8, 6M=-12%); 🎯 Conviction mạnh (FA + catalyst + market)

---

## 4. Phân nhóm theo Peter Lynch Category

### 🚀 Fast Growers (EPS 5Y CAGR ≥20%) — 18 mã

| Mã | Ngành | Tier | Điểm | TV1Y | ROE | Growth TTM | P/E | DivYield |
|-----|-------|------|------|------|-----|-----------|-----|----------|
| **PAN** | Thực phẩm & Đồ | A | 7.05 | 7 | 13% | +17% | 5.7 | 1.6% |
| **VPB** | Ngân hàng | B | 6.99 | 8 | 16% | +72% | 8.0 | 1.9% |
| **NAB** | Ngân hàng | B | 6.91 | 5 | 19% | +18% | 5.8 | — |
| **PVS** | Dầu khí | B | 6.86 | 6 | 13% | +46% | 10.5 | — |
| **HDB** | Ngân hàng | B | 6.84 | 7 | 25% | +64% | 7.8 | — |
| **TNG** | Hàng tiêu dùng | B | 6.58 | 7 | 20% | +50% | 6.6 | 10.9% |
| **PNJ** | Hàng tiêu dùng | B | 6.56 | 7 | 23% | +66% | 9.5 | 3.6% |
| **MBB** | Ngân hàng | B | 6.44 | 7 | 21% | +39% | 7.6 | 1.1% |
| **FPT** | Công nghệ | B | 6.42 | 7 | 27% | +20% | 13.3 | 2.6% |
| **ABB** | Ngân hàng | B | 6.31 | 7 | 18% | +128% | 7.9 | — |
| **GEG** | Tiện ích | B | 6.31 | 2 | 14% | +169% | 7.1 | — |
| **MSH** | Hàng tiêu dùng | B | 6.16 | 5 | 34% | +19% | 6.7 | 10.7% |
| **TCB** | Ngân hàng | B | 6.08 | 7 | 16% | +98% | 9.2 | 3.0% |
| **VCP** | Tiện ích | B | 6.07 | — | 23% | +22% | 4.5 | 2.5% |
| **LPB** | Ngân hàng | B | 6.00 | 5 | 26% | +40% | 12.7 | 5.3% |
| **FRT** | Bán lẻ | C | 5.97 | 8 | 26% | +161% | 35.5 | — |
| **BID** | Ngân hàng | C | 5.62 | 7 | 19% | +56% | 9.5 | 1.1% |
| **TCX** | Dịch vụ tài ch | D | 5.00 | — | 16% | +119% | 20.1 | 1.0% |

### 🏛️ Stalwarts (8-15% growth, large cap, ROE>12%) — 28 mã

| Mã | Ngành | Tier | Điểm | TV1Y | ROE | Growth TTM | P/E | DivYield |
|-----|-------|------|------|------|-----|-----------|-----|----------|
| **SCS** | Du lịch & Giải | A | 7.67 | 7 | 48% | +11% | 7.1 | 10.5% |
| **IDC** | Bất động sản | A | 7.34 | 7 | 32% | +26% | 8.9 | 3.3% |
| **VRE** | Bất động sản | A | 7.16 | 6 | 14% | +145% | 10.7 | — |
| **BMP** | Xây dựng & Vật | A | 7.15 | 7 | 42% | +13% | 9.6 | 8.8% |
| **TPB** | Ngân hàng | B | 6.99 | 7 | 18% | +49% | 6.1 | 6.2% |
| **SHB** | Ngân hàng | B | 6.96 | 7 | 19% | +14% | 6.0 | 3.4% |
| **MSB** | Ngân hàng | B | 6.86 | 6 | 14% | +14% | 6.6 | — |
| **NTP** | Xây dựng & Vật | B | 6.77 | 7 | 25% | -6% | 9.7 | 4.3% |
| **SIP** | Bất động sản | B | 6.74 | 7 | 28% | +12% | 11.1 | 2.8% |
| **PHP** | Hàng & DV công | B | 6.72 | 7 | 13% | +45% | 11.9 | 1.7% |
| **HAH** | Hàng & DV công | B | 6.60 | 6 | 29% | +10% | 8.6 | 1.8% |
| **BWE** | Tiện ích | B | 6.52 | 6 | 18% | +91% | 9.7 | 3.0% |
| **TLG** | Hàng tiêu dùng | B | 6.52 | 6 | 18% | +88% | 10.8 | 10.0% |
| **ACB** | Ngân hàng | B | 6.50 | 7 | 17% | -39% | 7.4 | 4.3% |
| **CTG** | Ngân hàng | B | 6.47 | 7 | 21% | +13% | 7.1 | 1.3% |
| **QNS** | Thực phẩm & Đồ | B | 6.42 | 5 | 19% | -3% | 8.7 | 8.8% |
| **MWG** | Bán lẻ | B | 6.35 | 8 | 23% | +145% | 15.0 | 1.2% |
| **DBD** | Y tế | C | 5.74 | 7 | 17% | -2% | 16.2 | 4.0% |
| **CTR** | Xây dựng & Vật | C | 5.60 | 6 | 29% | +5% | 15.7 | 2.5% |
| **IMP** | Y tế | C | 5.50 | 7 | 16% | -11% | 21.9 | 1.0% |
| **BVH** | Bảo hiểm | C | 5.37 | 6 | 12% | +60% | 17.7 | 1.5% |
| **VCB** | Ngân hàng | C | 5.35 | 6 | 16% | +1% | 13.9 | 0.8% |
| **PVI** | Bảo hiểm | C | 5.32 | 5 | 13% | +33% | 16.1 | 4.1% |
| **CMG** | Công nghệ | C | 5.19 | 6 | 13% | +6% | 16.3 | — |
| **SSB** | Ngân hàng | C | 5.15 | 5 | 14% | -91% | 15.2 | — |

### 🐢 Slow Growers (cổ tức là chính) — 15 mã

| Mã | Ngành | Tier | Điểm | TV1Y | ROE | Growth TTM | P/E | DivYield |
|-----|-------|------|------|------|-----|-----------|-----|----------|
| **VNM** | Thực phẩm & Đồ | B | 6.67 | 6 | 29% | +34% | 13.5 | 8.0% |
| **OCB** | Ngân hàng | B | 6.11 | 7 | 12% | +12% | 7.0 | 6.2% |
| **VIB** | Ngân hàng | B | 6.08 | 7 | 16% | -14% | 7.3 | 5.5% |
| **SAB** | Thực phẩm & Đồ | C | 5.97 | 5 | 20% | +10% | 12.7 | 10.5% |
| **TRA** | Y tế | C | 5.72 | — | 17% | -11% | 12.8 | 5.2% |
| **VHC** | Thực phẩm & Đồ | C | 5.55 | 5 | 14% | -48% | 9.2 | 3.3% |
| **PPH** | Hàng tiêu dùng | C | 5.25 | — | 23% | +26% | 4.6 | 7.1% |
| **GAS** | Tiện ích | D | 4.70 | 7 | 17% | -33% | 15.6 | 2.8% |
| **HTG** | Hàng tiêu dùng | D | 4.69 | 5 | 31% | -43% | 4.7 | 5.9% |
| **REE** | Tiện ích | D | 4.49 | 6 | 13% | -9% | 12.4 | 1.7% |
| **FTS** | Dịch vụ tài ch | D | 4.46 | 6 | 9% | -20% | 22.4 | 1.9% |
| **EIB** | Ngân hàng | D | 4.45 | 5 | 4% | -78% | 54.2 | — |
| **SBT** | Thực phẩm & Đồ | D | 3.95 | 5 | 8% | -7% | 24.0 | — |
| **TNH** | Y tế | D | 3.80 | 5 | -6% | -307% | -18.0 | — |
| **STK** | Hàng tiêu dùng | D | 3.45 | — | 3% | -46% | -91.9 | — |

### 🔄 Cyclicals (theo chu kỳ ngành) — 75 mã

| Mã | Ngành | Tier | Điểm | Margin | Growth TTM | 5Y CAGR | P/E | Vị trí chu kỳ |
|-----|-------|------|------|--------|-----------|---------|-----|----------------|
| **DPR** | Hóa chất | A | 7.73 | 38.8% | -45% | -6.9% | 10.9 | Trough? |
| **PHR** | Hóa chất | A | 7.69 | 31.4% | -71% | -7.7% | 12.6 | Trough? |
| **HCM** | Dịch vụ tài ch | A | 7.45 | 39.2% | +40% | +2.6% | 23.2 | Mid |
| **HPG** | Nguyên vật liệ | A | 7.16 | 13.8% | +38% | -22.3% | 13.8 | Mid |
| **TRC** | Hóa chất | A | 7.11 | 30.3% | -69% | +31.8% | 7.9 | Trough? |
| **TCH** | Bất động sản | A | 7.07 | 7.5% | -83% | +6.6% | 85.2 | Trough? |
| **DXG** | Bất động sản | A | 7.03 | 58.5% | -96% | -30.9% | 74.0 | Trough? |
| **PDR** | Bất động sản | B | 6.96 | 80.5% | -15% | -42.3% | 27.5 | Trough? |
| **GEX** | Hàng & DV công | B | 6.86 | 22.9% | -97% | +19.2% | 23.7 | Trough? |
| **PVT** | Hàng & DV công | B | 6.86 | 15.0% | +27% | +10.8% | 9.9 | Mid |
| **SSI** | Dịch vụ tài ch | B | 6.86 | 51.4% | +91% | +14.6% | 15.2 | Mid |
| **DHC** | Nguyên vật liệ | B | 6.82 | 19.3% | +175% | -8.7% | 8.8 | Mid |
| **FMC** | Thực phẩm & Đồ | B | 6.73 | 18.1% | +44% | +8.7% | 7.0 | Mid |
| **VCI** | Dịch vụ tài ch | B | 6.68 | 59.4% | +103% | -2.7% | 21.7 | Mid |
| **CSV** | Hóa chất | B | 6.67 | 22.5% | -31% | -4.7% | 14.4 | Trough? |
| **VPI** | Bất động sản | B | 6.60 | 41.5% | +25% | -2.3% | 50.3 | Mid |
| **CTD** | Xây dựng & Vật | B | 6.59 | 4.3% | +217% | +67.3% | 11.5 | Mid |
| **HSG** | Nguyên vật liệ | B | 6.59 | 11.2% | -62% | -39.2% | 15.8 | Trough? |
| **DBC** | Thực phẩm & Đồ | B | 6.54 | 12.1% | -38% | +30.1% | 5.8 | Mid |
| **MBS** | Dịch vụ tài ch | B | 6.50 | 69.5% | +86% | +18.5% | 16.8 | Mid |
| **CII** | Xây dựng & Vật | B | 6.48 | 56.9% | +1162% | +18.9% | 102.2 | Mid |
| **VSC** | Hàng & DV công | B | 6.45 | 39.1% | -62% | +6.7% | 29.2 | Trough? |
| **GMD** | Hàng & DV công | B | 6.44 | 47.4% | +119% | +22.8% | 17.0 | Mid |
| **POW** | Tiện ích | B | 6.44 | 12.0% | +160% | +2.8% | 16.0 | Mid |
| **LCG** | Xây dựng & Vật | B | 6.41 | 8.0% | +60% | -9.2% | 13.7 | Mid |

### 🩹 Turnarounds (TTM growth >100% từ đáy) — 10 mã

| Mã | Ngành | Tier | Điểm | TV1Y | ROE | Growth TTM | P/E | DivYield |
|-----|-------|------|------|------|-----|-----------|-----|----------|
| **TV2** | Hàng & DV công | B | 6.57 | 9 | 6% | +144% | 17.6 | 2.9% |
| **MSN** | Thực phẩm & Đồ | B | 6.52 | 7 | 12% | +113% | 23.5 | — |
| **HAG** | Thực phẩm & Đồ | B | 6.32 | 6 | 19% | +336% | 9.7 | — |
| **STB** | Ngân hàng | B | 6.06 | 6 | 10% | -57% | 27.5 | — |
| **HDG** | Bất động sản | C | 5.69 | 8 | 11% | +85% | 12.4 | 1.9% |
| **KDC** | Thực phẩm & Đồ | C | 5.30 | 5 | 8% | +78908% | 24.4 | 2.7% |
| **HVN** | Du lịch & Giải | D | 4.97 | 5 | 2349% | -57% | 9.8 | — |
| **F88** | Dịch vụ tài ch | D | 4.83 | — | — | +110% | 0.0 | — |
| **NVL** | Bất động sản | D | 4.78 | 4 | 4% | +142% | 26.3 | — |
| **APF** | Thực phẩm & Đồ | D | 4.37 | — | 14% | +98% | 10.0 | 5.2% |

### 💎 Asset Plays (P/B <0.9, tiềm năng tài sản ẩn) — 21 mã

| Mã | Ngành | Tier | Điểm | TV1Y | ROE | Growth TTM | P/E | DivYield |
|-----|-------|------|------|------|-----|-----------|-----|----------|
| **KSB** | Xây dựng & Vật | B | 6.48 | 6 | 6% | +107% | 12.1 | — |
| **HHV** | Xây dựng & Vật | B | 6.44 | 6 | 10% | +90% | 11.8 | — |
| **HHS** | Ô tô & Phụ tùn | B | 6.43 | 5 | 45% | -93% | 1.6 | — |
| **VHM** | Bất động sản | B | 6.21 | 7 | 19% | +132% | 9.3 | — |
| **SZC** | Bất động sản | B | 6.08 | 7 | 11% | +37% | 20.8 | 3.7% |
| **CTI** | Xây dựng & Vật | B | 6.07 | 7 | 12% | +83% | 9.8 | — |
| **KBC** | Bất động sản | B | 6.07 | 6 | 9% | +773% | 20.7 | — |
| **LHG** | Bất động sản | C | 5.97 | 6 | 16% | +4% | 4.8 | 6.7% |
| **IJC** | Bất động sản | C | 5.94 | 6 | 9% | -23% | 9.7 | 4.9% |
| **AAA** | Hóa chất | C | 5.90 | — | 7% | +13% | 6.0 | 4.1% |
| **VIP** | Hàng & DV công | C | 5.70 | 5 | 7% | -81% | 11.1 | 8.7% |
| **NLG** | Bất động sản | C | 5.66 | 6 | 7% | -30% | 20.4 | 1.8% |
| **BCM** | Bất động sản | C | 5.42 | 6 | 16% | -10% | 15.8 | 2.1% |
| **KDH** | Bất động sản | C | 5.37 | 8 | 6% | +25% | 23.7 | — |
| **VEA** | Hàng & DV công | C | 5.31 | 4 | 26% | -13% | 5.8 | 14.1% |
| **VGG** | Hàng tiêu dùng | C | 5.27 | — | 19% | +15% | 4.4 | 5.9% |
| **NTC** | Bất động sản | C | 5.26 | 7 | 28% | -46% | 11.6 | 4.2% |
| **ITC** | Bất động sản | D | 4.98 | 5 | 3% | -40% | 25.0 | — |
| **HND** | Tiện ích | D | 4.80 | — | 7% | +32% | 15.6 | 0.9% |
| **TCI** | Dịch vụ tài ch | D | 4.73 | — | 2% | -104% | -541.5 | — |
| **C4G** | Xây dựng & Vật | D | 4.34 | 4 | 2% | +43% | 30.5 | — |

### ❓ Unknown (không đủ dữ liệu) — 6 mã

| Mã | Ngành | Tier | Điểm | TV1Y | ROE | Growth TTM | P/E | DivYield |
|-----|-------|------|------|------|-----|-----------|-----|----------|
| **DGW** | Bán lẻ | B | 6.59 | 8 | 17% | +14% | 15.0 | 1.1% |
| **MIG** | Bảo hiểm | B | 6.59 | 7 | 13% | -78% | 11.4 | 2.8% |
| **ELC** | Công nghệ | C | 5.89 | — | 10% | -9% | 15.2 | — |
| **BVB** | Ngân hàng | C | 5.36 | 6 | 6% | -59% | 15.1 | — |
| **TCM** | Hàng tiêu dùng | D | 4.98 | 4 | 11% | -24% | 10.0 | 2.2% |
| **VPL** | Du lịch & Giải | D | 4.54 | — | 3% | — | 61.0 | — |

---

## 5. Phân nhóm theo Tier

### Tier S — Hấp dẫn nhất (0 mã)

*Không có.*

### Tier A — Tốt (12 mã)

**DPR**, **PHR**, **SCS**, **HCM**, **IDC**, **VRE**, **HPG**, **BMP**, **TRC**, **TCH**, **PAN**, **DXG**

### Tier B — Trung bình khá (74 mã)

**TPB**, **VPB**, **PDR**, **SHB**, **NAB**, **PVS**, **GEX**, **PVT**, **SSI**, **MSB**, **HDB**, **DHC**, **NTP**, **SIP**, **FMC**, **PHP**, **VCI**, **CSV**, **VNM**, **VPI**, **HAH**, **DGW**, **CTD**, **MIG**, **HSG**, **TNG**, **TV2**, **PNJ**, **DBC**, **BWE**, **MSN**, **TLG**, **ACB**, **MBS**, **CII**, **KSB**, **CTG**, **VSC**, **GMD**, **MBB**, **POW**, **HHV**, **HHS**, **FPT**, **QNS**, **LCG**, **MWG**, **HAG**, **ABB**, **BFC**, **GEG**, **BAF**, **VHM**, **CSM**, **MSH**, **PLC**, **DPG**, **CTS**, **OCB**, **SZC**, **VIB**, **TCB**, **VND**, **VCP**, **CTI**, **KBC**, **STB**, **DRI**, **KOS**, **VGC**, **MSR**, **ACG**, **BSR**, **LPB**

### Tier C — Trung bình (55 mã)

**PPC**, **SAB**, **LHG**, **EVF**, **FRT**, **IJC**, **AAA**, **OIL**, **ELC**, **HT1**, **VJC**, **NKG**, **VIX**, **DBD**, **GEE**, **TRA**, **VIP**, **HDG**, **SJS**, **DVP**, **NLG**, **BID**, **CTR**, **DPM**, **VGS**, **DSE**, **DRC**, **VHC**, **ACV**, **PTB**, **PC1**, **PVD**, **IMP**, **SHS**, **DXS**, **BCM**, **VIC**, **BVH**, **KDH**, **PLX**, **BVB**, **VCB**, **PVI**, **VEA**, **KDC**, **VGG**, **NTC**, **PPH**, **CMG**, **DDV**, **SSB**, **DIG**, **DCM**, **CDN**, **CAP**

### Tier D — Kém hấp dẫn (32 mã)

**TCX**, **ITC**, **TCM**, **MML**, **HVN**, **HDC**, **BSI**, **VTP**, **F88**, **FOX**, **HND**, **NVL**, **ANV**, **MCH**, **TCI**, **GAS**, **HTG**, **GVR**, **VPL**, **REE**, **FTS**, **EIB**, **APF**, **C4G**, **IDI**, **VCG**, **SBT**, **NT2**, **TNH**, **QTP**, **DGC**, **STK**

### Tier X — Loại (thanh khoản/free float) (0 mã)

*Không có.*

---

## 6. Phân tích theo ngành

### Hóa chất (13 mã | điểm TB: 5.97 | P/E TB: 20.2)

| Mã | Lynch | Tier | Điểm | TV1Y | ROE | P/E | Giá |
|-----|-------|------|------|------|-----|-----|------|
| DPR | Cycli | A | 7.73 | 7 | 13% | 10.9 | 41.200 |
| PHR | Cycli | A | 7.69 | 8 | 13% | 12.6 | 61.400 |
| TRC | Cycli | A | 7.11 | 7 | 13% | 7.9 | 74.000 |
| CSV | Cycli | B | 6.67 | 5 | 14% | 14.4 | 25.950 |
| BFC | Cycli | B | 6.31 | 3 | 23% | 12.5 | 67.600 |
| PLC | Cycli | B | 6.16 | 6 | 1% | 130.5 | 21.900 |
| DRI | Cycli | B | 6.06 | — | 23% | 6.5 | 14.000 |
| AAA | Asset | C | 5.90 | — | 7% | 6.0 | 7.310 |
| DPM | Cycli | C | 5.59 | 4 | 10% | 16.8 | 26.500 |
| DDV | Cycli | C | 5.16 | 4 | 31% | 6.1 | 26.400 |
| DCM | Cycli | C | 5.11 | 5 | 18% | 9.7 | 42.700 |
| GVR | Cycli | D | 4.60 | 4 | 10% | 21.4 | 33.700 |
| DGC | Cycli | D | 3.45 | 2 | 20% | 7.8 | 53.600 |

### Du lịch & Giải trí (4 mã | điểm TB: 5.76 | P/E TB: 30.1)

| Mã | Lynch | Tier | Điểm | TV1Y | ROE | P/E | Giá |
|-----|-------|------|------|------|-----|-----|------|
| SCS | Stalw | A | 7.67 | 7 | 48% | 7.1 | 52.500 |
| VJC | Cycli | C | 5.85 | 6 | 9% | 42.7 | 180.000 |
| HVN | Turna | D | 4.97 | 5 | 2349% | 9.8 | 22.600 |
| VPL | Unkno | D | 4.54 | — | 3% | 61.0 | 85.700 |

### Dịch vụ tài chính (15 mã | điểm TB: 5.76 | P/E TB: 17.8)

| Mã | Lynch | Tier | Điểm | TV1Y | ROE | P/E | Giá |
|-----|-------|------|------|------|-----|-----|------|
| HCM | Cycli | A | 7.45 | 8 | 10% | 23.2 | 26.750 |
| SSI | Cycli | B | 6.86 | 7 | 14% | 15.2 | 27.650 |
| VCI | Cycli | B | 6.68 | 7 | 10% | 21.7 | 26.200 |
| MBS | Cycli | B | 6.50 | 7 | 15% | 16.8 | 19.400 |
| CTS | Cycli | B | 6.14 | 5 | 22% | 10.3 | 26.100 |
| VND | Cycli | B | 6.08 | 5 | 10% | 11.2 | 16.100 |
| EVF | Cycli | C | 5.97 | 7 | 11% | 10.7 | 13.000 |
| VIX | Cycli | C | 5.75 | 5 | 29% | 7.9 | 16.700 |
| DSE | Cycli | C | 5.58 | 5 | 6% | 42.6 | 22.950 |
| SHS | Cycli | C | 5.49 | 5 | 11% | 11.6 | 16.900 |
| TCX | Fast | D | 5.00 | — | 16% | 20.1 | 50.600 |
| BSI | Cycli | D | 4.94 | 5 | 9% | 17.1 | 35.050 |
| F88 | Turna | D | 4.83 | — | — | 0.0 | 164.000 |
| TCI | Asset | D | 4.73 | — | 2% | -541.5 | 10.450 |
| FTS | Slow | D | 4.46 | 6 | 9% | 22.4 | 26.050 |

### Bất động sản (25 mã | điểm TB: 5.96 | P/E TB: 28.4)

| Mã | Lynch | Tier | Điểm | TV1Y | ROE | P/E | Giá |
|-----|-------|------|------|------|-----|-----|------|
| IDC | Stalw | A | 7.34 | 7 | 32% | 8.9 | 45.200 |
| VRE | Stalw | A | 7.16 | 6 | 14% | 10.7 | 32.300 |
| TCH | Cycli | A | 7.07 | 8 | 3% | 85.2 | 18.150 |
| DXG | Cycli | A | 7.03 | 7 | 2% | 74.0 | 15.350 |
| PDR | Cycli | B | 6.96 | 7 | 4% | 27.5 | 16.450 |
| SIP | Stalw | B | 6.74 | 7 | 28% | 11.1 | 60.700 |
| VPI | Cycli | B | 6.60 | 7 | 8% | 50.3 | 61.400 |
| VHM | Asset | B | 6.21 | 7 | 19% | 9.3 | 146.000 |
| SZC | Asset | B | 6.08 | 7 | 11% | 20.8 | 27.200 |
| KBC | Asset | B | 6.07 | 6 | 9% | 20.7 | 33.900 |
| KOS | Cycli | B | 6.05 | 5 | 1% | 435.3 | 38.100 |
| LHG | Asset | C | 5.97 | 6 | 16% | 4.8 | 28.450 |
| IJC | Asset | C | 5.94 | 6 | 9% | 9.7 | 10.150 |
| HDG | Turna | C | 5.69 | 8 | 11% | 12.4 | 25.900 |
| SJS | Cycli | C | 5.67 | 5 | 10% | 36.5 | 57.700 |

### Nguyên vật liệu (9 mã | điểm TB: 6.06 | P/E TB: 19.2)

| Mã | Lynch | Tier | Điểm | TV1Y | ROE | P/E | Giá |
|-----|-------|------|------|------|-----|-----|------|
| HPG | Cycli | A | 7.16 | 9 | 13% | 13.8 | 27.750 |
| DHC | Cycli | B | 6.82 | 6 | 18% | 8.8 | 35.800 |
| HSG | Cycli | B | 6.59 | 4 | 6% | 15.8 | 15.950 |
| MSR | Cycli | B | 6.04 | 9 | 0% | 55.1 | 38.600 |
| ACG | Cycli | B | 6.02 | 6 | 12% | 9.5 | 33.500 |
| NKG | Cycli | C | 5.81 | 5 | 3% | 32.6 | 14.350 |
| VGS | Cycli | C | 5.58 | 6 | 18% | 7.0 | 24.500 |
| PTB | Cycli | C | 5.52 | 5 | 17% | 8.1 | 50.100 |
| CAP | Cycli | C | 5.03 | — | 26% | 22.4 | 45.900 |

### Xây dựng & Vật liệu (15 mã | điểm TB: 6.01 | P/E TB: 19.0)

| Mã | Lynch | Tier | Điểm | TV1Y | ROE | P/E | Giá |
|-----|-------|------|------|------|-----|-----|------|
| BMP | Stalw | A | 7.15 | 7 | 42% | 9.6 | 145.600 |
| NTP | Stalw | B | 6.77 | 7 | 25% | 9.7 | 58.500 |
| CTD | Cycli | B | 6.59 | 8 | 7% | 11.5 | 86.800 |
| CII | Cycli | B | 6.48 | 7 | 2% | 102.2 | 19.300 |
| KSB | Asset | B | 6.48 | 6 | 6% | 12.1 | 16.100 |
| HHV | Asset | B | 6.44 | 6 | 10% | 11.8 | 12.500 |
| LCG | Cycli | B | 6.41 | 7 | 6% | 13.7 | 9.950 |
| DPG | Cycli | B | 6.16 | 8 | 15% | 16.2 | 44.750 |
| CTI | Asset | B | 6.07 | 7 | 12% | 9.8 | 21.500 |
| VGC | Cycli | B | 6.05 | 7 | 16% | 14.7 | 42.600 |
| HT1 | Cycli | C | 5.88 | 8 | 6% | 15.7 | 14.800 |
| CTR | Stalw | C | 5.60 | 6 | 29% | 15.7 | 85.900 |
| PC1 | Cycli | C | 5.51 | 4 | 18% | 7.7 | 19.550 |
| C4G | Asset | D | 4.34 | 4 | 2% | 30.5 | 7.000 |
| VCG | Cycli | D | 4.19 | 4 | 41% | 3.6 | 22.150 |

### Thực phẩm & Đồ uống (17 mã | điểm TB: 5.67 | P/E TB: 17.9)

| Mã | Lynch | Tier | Điểm | TV1Y | ROE | P/E | Giá |
|-----|-------|------|------|------|-----|-----|------|
| PAN | Fast | A | 7.05 | 7 | 13% | 5.7 | 31.500 |
| FMC | Cycli | B | 6.73 | 8 | 17% | 7.0 | 38.250 |
| VNM | Slow | B | 6.67 | 6 | 29% | 13.5 | 60.900 |
| DBC | Cycli | B | 6.54 | 7 | 20% | 5.8 | 22.600 |
| MSN | Turna | B | 6.52 | 7 | 12% | 23.5 | 76.800 |
| QNS | Stalw | B | 6.42 | 5 | 19% | 8.7 | 45.200 |
| HAG | Turna | B | 6.32 | 6 | 19% | 9.7 | 16.300 |
| BAF | Cycli | B | 6.26 | 7 | 2% | 86.6 | 36.050 |
| SAB | Slow | C | 5.97 | 5 | 20% | 12.7 | 47.500 |
| VHC | Slow | C | 5.55 | 5 | 14% | 9.2 | 61.200 |
| KDC | Turna | C | 5.30 | 5 | 8% | 24.4 | 43.800 |
| MML | Cycli | D | 4.97 | 6 | 12% | 18.9 | 31.600 |
| ANV | Cycli | D | 4.78 | 6 | 30% | 6.0 | 23.900 |
| MCH | Stalw | D | 4.74 | 6 | 40% | 25.9 | 137.000 |
| APF | Turna | D | 4.37 | — | 14% | 10.0 | 48.200 |

### Ngân hàng (20 mã | điểm TB: 6.18 | P/E TB: 12.1)

| Mã | Lynch | Tier | Điểm | TV1Y | ROE | P/E | Giá |
|-----|-------|------|------|------|-----|-----|------|
| TPB | Stalw | B | 6.99 | 7 | 18% | 6.1 | 16.250 |
| VPB | Fast | B | 6.99 | 8 | 16% | 8.0 | 26.500 |
| SHB | Stalw | B | 6.96 | 7 | 19% | 6.0 | 14.550 |
| NAB | Fast | B | 6.91 | 5 | 19% | 5.8 | 14.100 |
| MSB | Stalw | B | 6.86 | 6 | 14% | 6.6 | 12.500 |
| HDB | Fast | B | 6.84 | 7 | 25% | 7.8 | 26.600 |
| ACB | Stalw | B | 6.50 | 7 | 17% | 7.4 | 23.500 |
| CTG | Stalw | B | 6.47 | 7 | 21% | 7.1 | 34.950 |
| MBB | Fast | B | 6.44 | 7 | 21% | 7.6 | 26.050 |
| ABB | Fast | B | 6.31 | 7 | 18% | 7.9 | 14.900 |
| OCB | Slow | B | 6.11 | 7 | 12% | 7.0 | 11.250 |
| VIB | Slow | B | 6.08 | 7 | 16% | 7.3 | 16.300 |
| TCB | Fast | B | 6.08 | 7 | 16% | 9.2 | 33.850 |
| STB | Turna | B | 6.06 | 6 | 10% | 27.5 | 67.500 |
| LPB | Fast | B | 6.00 | 5 | 26% | 12.7 | 47.300 |

### Dầu khí (5 mã | điểm TB: 5.93 | P/E TB: 17.5)

| Mã | Lynch | Tier | Điểm | TV1Y | ROE | P/E | Giá |
|-----|-------|------|------|------|-----|-----|------|
| PVS | Fast | B | 6.86 | 6 | 13% | 10.5 | 38.000 |
| BSR | Cycli | B | 6.02 | 8 | 9% | 9.0 | 23.600 |
| OIL | Cycli | C | 5.89 | 7 | 4% | 33.5 | 14.100 |
| PVD | Cycli | C | 5.51 | 6 | 6% | 16.6 | 31.000 |
| PLX | Cycli | C | 5.36 | 6 | 10% | 17.6 | 37.150 |

### Hàng & DV công nghiệp (14 mã | điểm TB: 6.03 | P/E TB: 15.2)

| Mã | Lynch | Tier | Điểm | TV1Y | ROE | P/E | Giá |
|-----|-------|------|------|------|-----|-----|------|
| GEX | Cycli | B | 6.86 | 3 | 10% | 23.7 | 39.100 |
| PVT | Cycli | B | 6.86 | 7 | 13% | 9.9 | 22.000 |
| PHP | Stalw | B | 6.72 | 7 | 13% | 11.9 | 35.900 |
| HAH | Stalw | B | 6.60 | 6 | 29% | 8.6 | 55.100 |
| TV2 | Turna | B | 6.57 | 9 | 6% | 17.6 | 34.650 |
| VSC | Cycli | B | 6.45 | 5 | 7% | 29.2 | 21.350 |
| GMD | Cycli | B | 6.44 | 7 | 13% | 17.0 | 75.300 |
| GEE | Cycli | C | 5.73 | 5 | 44% | 18.9 | 174.900 |
| VIP | Asset | C | 5.70 | 5 | 7% | 11.1 | 11.450 |
| DVP | Cycli | C | 5.67 | 5 | 25% | 8.8 | 73.800 |
| ACV | Cycli | C | 5.54 | 3 | 18% | 14.6 | 44.000 |
| VEA | Asset | C | 5.31 | 4 | 26% | 5.8 | 33.400 |
| CDN | Cycli | C | 5.08 | — | 19% | 7.2 | 29.900 |
| VTP | Stalw | D | 4.86 | 6 | 24% | 29.0 | 68.000 |

### Bán lẻ (3 mã | điểm TB: 6.30 | P/E TB: 21.8)

| Mã | Lynch | Tier | Điểm | TV1Y | ROE | P/E | Giá |
|-----|-------|------|------|------|-----|-----|------|
| DGW | Unkno | B | 6.59 | 8 | 17% | 15.0 | 43.450 |
| MWG | Stalw | B | 6.35 | 8 | 23% | 15.0 | 84.000 |
| FRT | Fast | C | 5.97 | 8 | 26% | 35.5 | 149.000 |

### Bảo hiểm (3 mã | điểm TB: 5.76 | P/E TB: 15.1)

| Mã | Lynch | Tier | Điểm | TV1Y | ROE | P/E | Giá |
|-----|-------|------|------|------|-----|-----|------|
| MIG | Unkno | B | 6.59 | 7 | 13% | 11.4 | 17.600 |
| BVH | Stalw | C | 5.37 | 6 | 12% | 17.7 | 70.500 |
| PVI | Stalw | C | 5.32 | 5 | 13% | 16.1 | 77.000 |

### Hàng tiêu dùng cá nhân (9 mã | điểm TB: 5.50 | P/E TB: 7.2)

| Mã | Lynch | Tier | Điểm | TV1Y | ROE | P/E | Giá |
|-----|-------|------|------|------|-----|-----|------|
| TNG | Fast | B | 6.58 | 7 | 20% | 6.6 | 21.000 |
| PNJ | Fast | B | 6.56 | 7 | 23% | 9.5 | 67.300 |
| TLG | Stalw | B | 6.52 | 6 | 18% | 10.8 | 50.000 |
| MSH | Fast | B | 6.16 | 5 | 34% | 6.7 | 37.300 |
| VGG | Asset | C | 5.27 | — | 19% | 4.4 | 0 |
| PPH | Slow | C | 5.25 | — | 23% | 4.6 | 28.000 |
| TCM | Unkno | D | 4.98 | 4 | 11% | 10.0 | 22.950 |
| HTG | Slow | D | 4.69 | 5 | 31% | 4.7 | 42.100 |
| STK | Slow | D | 3.45 | — | 3% | -91.9 | 13.150 |

### Tiện ích (10 mã | điểm TB: 5.29 | P/E TB: 10.7)

| Mã | Lynch | Tier | Điểm | TV1Y | ROE | P/E | Giá |
|-----|-------|------|------|------|-----|-----|------|
| BWE | Stalw | B | 6.52 | 6 | 18% | 9.7 | 43.500 |
| POW | Cycli | B | 6.44 | 6 | 7% | 16.0 | 12.650 |
| GEG | Fast | B | 6.31 | 2 | 14% | 7.1 | 14.300 |
| VCP | Fast | B | 6.07 | — | 23% | 4.5 | 23.800 |
| PPC | Cycli | C | 5.98 | 5 | 4% | 15.2 | 9.900 |
| HND | Asset | D | 4.80 | — | 7% | 15.6 | 10.700 |
| GAS | Slow | D | 4.70 | 7 | 17% | 15.6 | 75.200 |
| REE | Slow | D | 4.49 | 6 | 13% | 12.4 | 60.300 |
| NT2 | Cycli | D | 3.94 | 3 | 23% | 5.5 | 24.200 |
| QTP | Cycli | D | 3.64 | 5 | 19% | 5.3 | 12.400 |

### Ô tô & Phụ tùng (3 mã | điểm TB: 6.06 | P/E TB: 14.4)

| Mã | Lynch | Tier | Điểm | TV1Y | ROE | P/E | Giá |
|-----|-------|------|------|------|-----|-----|------|
| HHS | Asset | B | 6.43 | 5 | 45% | 1.6 | 13.000 |
| CSM | Cycli | B | 6.21 | 7 | 4% | 25.8 | 12.250 |
| DRC | Cycli | C | 5.55 | 6 | 6% | 15.9 | 12.900 |

### Công nghệ (3 mã | điểm TB: 5.83 | P/E TB: 14.9)

| Mã | Lynch | Tier | Điểm | TV1Y | ROE | P/E | Giá |
|-----|-------|------|------|------|-----|-----|------|
| FPT | Fast | B | 6.42 | 7 | 27% | 13.3 | 75.500 |
| ELC | Unkno | C | 5.89 | — | 10% | 15.2 | 17.600 |
| CMG | Stalw | C | 5.19 | 6 | 13% | 16.3 | 27.800 |

### Y tế (4 mã | điểm TB: 5.19 | P/E TB: 17.0)

| Mã | Lynch | Tier | Điểm | TV1Y | ROE | P/E | Giá |
|-----|-------|------|------|------|-----|-----|------|
| DBD | Stalw | C | 5.74 | 7 | 17% | 16.2 | 49.900 |
| TRA | Slow | C | 5.72 | — | 17% | 12.8 | 77.000 |
| IMP | Stalw | C | 5.50 | 7 | 16% | 21.9 | 50.800 |
| TNH | Slow | D | 3.80 | 5 | -6% | -18.0 | 10.100 |

---

## 8. Thống kê

| Chỉ tiêu | Giá trị |
|----------|---------|
| Tổng số CK | 173 |
| Có định tính | 157 |
| Tier S | 0 |
| Tier A | 12 |
| Tier B | 74 |
| Tier C | 55 |
| Tier D | 32 |
| Tier X | 0 |
| P/E trung vị | 12.6x |
| Có upside >20% | 67 |
| Foreign room <5% | 26 |
| Liquidity >5B/ngày | 142 |

---

*Báo cáo tự động — 01/05/2026*