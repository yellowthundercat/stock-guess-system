# Báo Cáo Phân Tích & Xếp Hạng Cổ Phiếu Việt Nam (v2)

**Ngày:** 23/08/2026  |  **Tổng:** 181 mã  |  **Có định tính:** 181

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
| 1 | **SAS** | Bán lẻ | Slow | S | **8.85** | — | 7 | 27% | +73% | 5.5 | 34.700 | 1.0B |
| 2 | **DPR** | Hóa chất | Cycli | A | **7.91** | +1.17 | 7 | 15% | +25% | 9.0 | 37.050 | 6.8B |
| 3 | **VGC** | Xây dựng & V | Cycli | A | **7.71** | +1.16 | 8 | 16% | +18% | 12.9 | 41.100 | 17.8B |
| 4 | **LHG** | Bất động sản | Asset | A | **7.61** | +1.60 | 6 | 17% | -2% | 4.6 | 25.850 | 2.8B |
| 5 | **LCG** | Xây dựng & V | Cycli | A | **7.59** | +1.07 | 7 | 5% | +22% | 9.8 | 7.180 | 6.5B |
| 6 | **IDC** | Bất động sản | Asset | A | **7.53** | +0.87 | 7 | 31% | +33% | 6.3 | 33.000 | 39.0B |
| 7 | **IJC** | Bất động sản | Asset | A | **7.52** | +0.87 | 6 | 11% | +25% | 7.1 | 7.290 | 18.0B |
| 8 | **POW** | Tiện ích | Cycli | A | **7.48** | +1.82 | 8 | 6% | +251% | 6.8 | 13.600 | 100.1B |
| 9 | **DHC** | Nguyên vật l | Cycli | A | **7.41** | +1.13 | 7 | 15% | +93% | 7.0 | 36.450 | 13.2B |
| 10 | **VPB** | Ngân hàng | Stalw | A | **7.41** | +0.36 | 8 | 14% | +81% | 6.8 | 25.700 | 373.9B |
| 11 | **HHV** | Xây dựng & V | Asset | A | **7.40** | +1.29 | 7 | 10% | +34% | 9.3 | 10.150 | 26.9B |
| 12 | **PHR** | Hóa chất | Cycli | A | **7.37** | +1.53 | 10 | 18% | +82% | 8.9 | 61.200 | 19.0B |
| 13 | **CTI** | Xây dựng & V | Cycli | A | **7.35** | +1.90 | 8 | 11% | +15% | 7.8 | 17.100 | 3.6B |
| 14 | **ELC** | Công nghệ | Fast | A | **7.30** | -0.08 | 7 | 12% | +31% | 11.9 | 14.950 | 6.1B |
| 15 | **FRT** | Bán lẻ | Fast | A | **7.28** | +1.58 | 8 | 25% | +115% | 22.6 | 143.500 | 77.1B |
| 16 | **DGW** | Bán lẻ | Fast | A | **7.28** | +1.14 | 8 | 17% | +71% | 11.4 | 43.000 | 43.6B |
| 17 | **DXP** | Hàng & DV cô | Asset | A | **7.20** | — | 6 | 11% | +132% | 4.7 | 14.700 | 3.2B |
| 18 | **TV2** | Hàng & DV cô | Cycli | A | **7.16** | +1.52 | 8 | 4% | +176% | 10.8 | 26.200 | 3.4B |
| 19 | **VRE** | Bất động sản | Stalw | A | **7.16** | +0.27 | 6 | 11% | +65% | 7.9 | 25.300 | 155.0B |
| 20 | **HPG** | Nguyên vật l | Cycli | A | **7.15** | +1.62 | 8 | 12% | +74% | 7.9 | 21.700 | 562.0B |

---

## 3. Phân tích chi tiết Top 10

### 1. SAS — Bán lẻ

**Tier S** — Tổng điểm **8.85/10** (base 8.69 × Lynch 1.05)
**Lynch Category:** Slow — DivYield 14.0%

| Chỉ tiêu | Giá trị |
|----------|---------|
| Giá / Vốn hóa | 34.700 VND / 4,417B VND |
| P/E / P/B / EV/EBITDA | 5.5x / 2.70 / 3.0x |
| ROE / ROA | 26.8% / 18.9% |
| Growth TTM (DT/LN) | +2.9% / +72.7% |
| 5Y CAGR (DT/LN) | +35.6% / +36.0% |
| Margin (Gross/Net) | 58.1% / 13.3% |
| D/E | 0.0% |
| Dividend Yield | 13.97% |
| Foreign Room còn | 48.7% (0.3% / max 49%) |
| Thanh khoản TB 1M | 1.0 tỷ/ngày |
| Khuyến nghị CTCK | **Mua 0** / Giữ 0 / Bán 0 (Target: 52,600) |
| Triển vọng 1Y / 3Y | **7** / **8** |

**Động lực:** Chu kỳ tăng trưởng hàng không Việt Nam bùng nổ (+18% hành khách 7T/2026); vị thế độc quyền 60-70% thị phần thương mại Tân Sơn Nhất; H1/2026 LNST +67.6% svck; không nợ vay với tiền gửi 1.240 tỷ; chuyển sàn HOSE nâng tính minh bạch và thu hút vốn tổ chức; mở rộng sang sân bay Long Thành; hệ sinh thái cộng sinh ACV (49%) và IPPG (25%)

**Rủi ro:** Free-float thấp 15%; thanh khoản rất thấp (26.900 CP/ngày TB 52T); rủi ro dịch chuyển lưu lượng dài hạn từ Tân Sơn Nhất sang Long Thành; rủi ro địa chính trị ảnh hưởng lưu lượng quốc tế; áp lực chuyển đổi mô hình vận hành

**Cảnh báo:** Setup breakout (7.3/10, 31d); Upside cao (52%); Thanh khoản đủ cho position nhỏ (<50M) (1.0B/ngày)

---

### 2. DPR — Hóa chất

**Tier A** — Tổng điểm **7.91/10** (base 7.06 × Lynch 1.12)
**Lynch Category:** Cyclical — (AI override) Cùng nhóm cao su với GVR/PHR — LNST phụ thuộc giá cao su quốc tế (thâm hụt cung toàn cầu là driver hiện tại); mảng KCN Đồng Phú chỉ là bổ sung dài hạn từ 2027, core business vẫn là commodity-cycle. | Cycle: Trough

| Chỉ tiêu | Giá trị |
|----------|---------|
| Giá / Vốn hóa | 37.050 VND / 3,124B VND |
| P/E / P/B / EV/EBITDA | 9.0x / 1.18 / 1.2x |
| ROE / ROA | 15.2% / 8.5% |
| Growth TTM (DT/LN) | +38.4% / +24.9% |
| 5Y CAGR (DT/LN) | -0.4% / +10.3% |
| Margin (Gross/Net) | 38.0% / 32.1% |
| D/E | 0.0% |
| Dividend Yield | 5.56% |
| Foreign Room còn | 47.6% (2.4% / max 50%) |
| Thanh khoản TB 1M | 6.8 tỷ/ngày |
| Khuyến nghị CTCK | **Mua 4** / Giữ 1 / Bán 0 (Target: 49,104) |
| Triển vọng 1Y / 3Y | **7** / **7** |

**Động lực:** FPTS MUA target 49.400 upside +15.3%; cao su duy trì nền cao nhờ thâm hụt cung toàn cầu; KCN Bắc/Nam Đồng Phú cho thuê từ 2027 DT 1.194 tỷ/năm; EUDR/FSC mở thị trường EU premium; cổ tức tiền mặt ổn định

**Rủi ro:** Tiến độ đền bù Nông nghiệp Công nghệ cao 1.500ha có thể chậm; giá cao su biến động thị trường quốc tế; diện tích cao su thu hẹp dần do chuyển đổi KCN; thay đổi ghi nhận DT theo TT99

**Cảnh báo:** Cyclical Trough — tích lũy

---

### 3. VGC — Xây dựng & Vật liệu

**Tier A** — Tổng điểm **7.71/10** (base 7.14 × Lynch 1.08)
**Lynch Category:** Cyclical — Cyclical sector (Construction & Materials); 5Y CAGR -0.66, TTM -55.08 | Cycle: Early

| Chỉ tiêu | Giá trị |
|----------|---------|
| Giá / Vốn hóa | 41.100 VND / 18,069B VND |
| P/E / P/B / EV/EBITDA | 12.9x / 2.19 / 11.9x |
| ROE / ROA | 15.9% / 5.5% |
| Growth TTM (DT/LN) | +14.8% / +17.8% |
| 5Y CAGR (DT/LN) | +1.2% / -0.2% |
| Margin (Gross/Net) | 21.3% / 3.6% |
| D/E | 45.4% |
| Dividend Yield | 10.92% |
| Foreign Room còn | 48.1% (0.9% / max 49%) |
| Thanh khoản TB 1M | 17.8 tỷ/ngày |
| Khuyến nghị CTCK | **Mua 6** / Giữ 3 / Bán 0 (Target: 54,612) |
| Triển vọng 1Y / 3Y | **8** / **7** |

**Động lực:** BSC/BVSC/KBSV/Vietcap/ELDIAN MUA đồng thuận mạnh; 111/125ha KCN đã ký tháng 4/2026 (89% kế hoạch); CBPG tạm thời 120 ngày kính xây dựng nhập khẩu; NOXH Kim Chung 929 sản phẩm bán hết; bê tông khí mở rộng 150→200 nghìn m3/năm; FDI 400M USD Sông Công 2

**Rủi ro:** Giá nhiên liệu và lãi suất neo cao áp lực biên; CBPG kính tạm thời hết hạn cạnh tranh TQ dài hạn; Return_3M -18.86%; thoái vốn nhà nước khó định giá tài sản Cuba; KCN tăng cạnh tranh từ chủ đầu tư mới

**Cảnh báo:** Cyclical Early — phục hồi

---

### 4. LHG — Bất động sản

**Tier A** — Tổng điểm **7.61/10** (base 7.13 × Lynch 1.10)
**Lynch Category:** Asset — P/B 0.69 <1, possible hidden value

| Chỉ tiêu | Giá trị |
|----------|---------|
| Giá / Vốn hóa | 25.850 VND / 1,425B VND |
| P/E / P/B / EV/EBITDA | 4.6x / 0.69 / 1.5x |
| ROE / ROA | 16.7% / 9.2% |
| Growth TTM (DT/LN) | +23.7% / -2.4% |
| 5Y CAGR (DT/LN) | -6.6% / +5.6% |
| Margin (Gross/Net) | 46.7% / 41.1% |
| D/E | 10.3% |
| Dividend Yield | 0.06% |
| Foreign Room còn | 41.7% (7.3% / max 49%) |
| Thanh khoản TB 1M | 2.8 tỷ/ngày |
| Khuyến nghị CTCK | **Mua 1** / Giữ 0 / Bán 0 (Target: 39,194) |
| Triển vọng 1Y / 3Y | **6** / **6** |

**Động lực:** Nhà xưởng mới 161.730m2 đi vào hoạt động từ 2026 tăng DT nhà xưởng +37% YoY; giá thuê 230-260 USD/m2 cao hơn 30% bình quân; cổ tức tiền mặt 19% đều đặn; FDI China+1; lấp đầy kỳ vọng 97% đến 2029

**Rủi ro:** Quỹ đất KCN hạn chế - LH3.1 là giai đoạn cuối; tốc độ GPMB chậm; thiếu câu chuyện đột phá dài hạn; Return_6M=-12.8%; cạnh tranh KCN lân cận

**Cảnh báo:** Upside cao (52%); Asset Play P/B 0.69; Thanh khoản đủ cho position nhỏ (<50M) (2.8B/ngày)

---

### 5. LCG — Xây dựng & Vật liệu

**Tier A** — Tổng điểm **7.59/10** (base 7.11 × Lynch 1.08)
**Lynch Category:** Cyclical — (AI override) Xây lắp EPC hạ tầng/điện; P/B 0.76 do ROE 5.76% + 5Y CAGR -9.2% (không phải tài sản ẩn); 'nợ vay cao; cạnh tranh xây lắp' (ACBS); xây dựng phục hồi; Cycle=Backlog >10.000 tỷ (~3x DT 2025) đang bắt đầu thực hiện; ROE 4.96% còn thấp; 5Y CAGR -9.2%; BOT Bắc Giang-Lạng Sơn mới sinh lãi 2025 - giai đoạn Early execution. | Cycle: Early

| Chỉ tiêu | Giá trị |
|----------|---------|
| Giá / Vốn hóa | 7.180 VND / 1,457B VND |
| P/E / P/B / EV/EBITDA | 9.8x / 0.57 / 17.7x |
| ROE / ROA | 5.0% / 2.2% |
| Growth TTM (DT/LN) | -13.5% / +21.6% |
| 5Y CAGR (DT/LN) | +19.8% / -6.6% |
| Margin (Gross/Net) | 10.5% / 7.1% |
| D/E | 43.4% |
| Dividend Yield | 9.93% |
| Foreign Room còn | 48.1% (1.9% / max 50%) |
| Thanh khoản TB 1M | 6.5 tỷ/ngày |
| Khuyến nghị CTCK | **Mua 4** / Giữ 2 / Bán 0 (Target: 11,991) |
| Triển vọng 1Y / 3Y | **7** / **7** |

**Động lực:** Backlog >10.000 tỷ gấp 3x doanh thu 2025; cao tốc Nội Bài-Lào Cai và Hữu Nghị-Chi Lăng; Vành đai 4 Hưng Yên; Đường Di Sản Hưng Yên; Quy Nhơn-Pleiku; BOT Bắc Giang-Lạng Sơn sinh lãi từ 2025

**Rủi ro:** Nợ vay cao ảnh hưởng chi phí tài chính; Q1/2026 -22% YoY thấp điểm; khan hiếm NVL đầu năm 2026; tăng vốn tối đa 1.000 tỷ pha loãng; tiến độ BĐS chậm

**Cảnh báo:** ⚠ Phá vùng tích lũy yếu (3.8/10); Upside cao (67%); Cyclical Early — phục hồi; ⚠ Phân kỳ analyst-market (1Y=7, 6M=-26%, so thị trường=-13%, penalty=-1%)

---

### 6. IDC — Bất động sản

**Tier A** — Tổng điểm **7.53/10** (base 7.53 × Lynch 1.00)
**Lynch Category:** Asset — (AI override) KCN developer với quỹ đất lớn (KCN Vinh Quang 226ha mới) và backlog tiền thuê đất đã ký 6.199 tỷ chưa ghi nhận doanh thu — giá trị hợp đồng dài hạn tương tự các case KBC/SZC/TCH/VHM đã override Asset; ROE 31.46% cao bất thường so với Cyclical thông thường. | Cycle: Mid

| Chỉ tiêu | Giá trị |
|----------|---------|
| Giá / Vốn hóa | 33.000 VND / 14,026B VND |
| P/E / P/B / EV/EBITDA | 6.3x / 2.04 / 12.1x |
| ROE / ROA | 31.5% / 9.3% |
| Growth TTM (DT/LN) | +26.2% / +33.1% |
| 5Y CAGR (DT/LN) | +12.3% / +38.1% |
| Margin (Gross/Net) | 43.8% / 34.2% |
| D/E | 49.2% |
| Dividend Yield | 8.93% |
| Foreign Room còn | 33.8% (15.2% / max 49%) |
| Thanh khoản TB 1M | 39.0 tỷ/ngày |
| Khuyến nghị CTCK | **Mua 14** / Giữ 9 / Bán 0 (Target: 47,016) |
| Triển vọng 1Y / 3Y | **7** / **8** |

**Động lực:** KH 2026 LNST 2.300 tỷ +20% svck đã được Q2/2026 xác nhận (LNST +59.5% YoY); 100ha bàn giao 2026 kế hoạch cụ thể; KCN Vinh Quang 226ha Q4/2026; FDI 5T/2026 +34.9% YoY; backlog tiền thuê đất 6.199 tỷ; cổ tức 40%

**Rủi ro:** Bàn giao KCN Q1/2026 -42% svck do TT99/2025 đổi cách hạch toán; FDI tỉnh phía Nam vẫn chậm tương đối; chi phí lãi vay +63% YoY; BSC+VPBS TRUNG LẬP; tiến độ GPMB có thể chậm

**Cảnh báo:** ⚠ Phá vùng tích lũy yếu (3.8/10)

---

### 7. IJC — Bất động sản

**Tier A** — Tổng điểm **7.52/10** (base 6.84 × Lynch 1.10)
**Lynch Category:** Asset — P/B 0.58 <1, possible hidden value

| Chỉ tiêu | Giá trị |
|----------|---------|
| Giá / Vốn hóa | 7.290 VND / 4,678B VND |
| P/E / P/B / EV/EBITDA | 7.1x / 0.58 / 5.7x |
| ROE / ROA | 11.1% / 7.3% |
| Growth TTM (DT/LN) | +255.0% / +24.8% |
| 5Y CAGR (DT/LN) | -16.9% / +5.3% |
| Margin (Gross/Net) | 47.9% / 37.9% |
| D/E | 21.4% |
| Dividend Yield | 13.46% |
| Foreign Room còn | 44.8% (4.2% / max 49%) |
| Thanh khoản TB 1M | 18.0 tỷ/ngày |
| Khuyến nghị CTCK | **Mua 2** / Giữ 3 / Bán 0 (Target: 14,916) |
| Triển vọng 1Y / 3Y | **6** / **7** |

**Động lực:** KH 2026 LNST +32% đạt 685 tỷ; Sun Flower II mở bán; BOT biên gộp 75%; KCN Bình Dương hưởng lợi sau sáp nhập vào TP.HCM; quỹ đất 56ha sạch tại Bình Dương; hệ sinh thái Becamex IDC hỗ trợ; Vành đai 4 và cao tốc TP.HCM-Thủ Dầu Một-Chơn Thành

**Rủi ro:** Pha loãng vốn 66.7% từ phát hành 251.8 triệu CP giá 10.000/cp; 6T2025 chỉ hoàn thành 16% KH doanh thu; tiến độ pháp lý BĐS chậm; ACBS Không Đánh Giá 4/2026; lịch sử thực thi kế hoạch kém

**Cảnh báo:** Upside cao (105%); Asset Play P/B 0.58

---

### 8. POW — Tiện ích

**Tier A** — Tổng điểm **7.48/10** (base 7.48 × Lynch 1.00)
**Lynch Category:** Cyclical — (AI override) Điện utility cyclical (thủy điện theo La Nina/El Nino, NT3&4 còn lỗ 433 tỷ); LNST 2026F +9% từ chu kỳ hydro chứ không phải turnaround thật (Vietcap); Nhơn Trạch 3&4 đi vào hoạt động; chu kỳ điện khí phục hồi; TTM +160% từ base thấp; PE 13.6x; CTCK THEO DÕI target +14.5%; doanh thu dự phóng +12%/năm ổn định; Cycle=P/E 6.84; LNST TTM +104% chủ yếu từ NT3&4 mới COD (structural addition không phải cyclical peak); 5Y CAGR 2.81% dài hạn thấp; PPA chưa ký final — uncertainty | Cycle: Mid

| Chỉ tiêu | Giá trị |
|----------|---------|
| Giá / Vốn hóa | 13.600 VND / 40,649B VND |
| P/E / P/B / EV/EBITDA | 6.8x / 1.01 / 13.6x |
| ROE / ROA | 6.2% / 2.4% |
| Growth TTM (DT/LN) | +29.6% / +250.9% |
| 5Y CAGR (DT/LN) | +7.4% / -0.1% |
| Margin (Gross/Net) | 16.4% / 12.1% |
| D/E | 76.0% |
| Dividend Yield | 0.00% |
| Foreign Room còn | 45.5% (4.5% / max 50%) |
| Thanh khoản TB 1M | 100.1 tỷ/ngày |
| Khuyến nghị CTCK | **Mua 13** / Giữ 13 / Bán 0 (Target: 16,893) |
| Triển vọng 1Y / 3Y | **8** / **7** (Δ +2 so với tuần trước) |

**Động lực:** NT3&4 vận hành đóng góp full year 2026 (~32% công suất); sản lượng 6T2026 +42.3% YoY; Nghị định 100/2025 đảm bảo Qc tối thiểu 65% điện khí; dự thảo nâng lên 75%; pipeline LNG lớn nhất VN; giá bán LNG bình quân cao 3.582đ/kWh

**Rủi ro:** PPA NT3&4 chưa ký final — 3 kịch bản giá 2.800-3.180 VND và Qc 55-75%; KBSV dự phóng EPS 2026F -18% YoY trái chiều hoàn toàn với FPTS/MAS; NT2 bảo dưỡng kéo dài Q2/26; phụ thuộc chính sách giá điện EVN

---

### 9. DHC — Nguyên vật liệu

**Tier A** — Tổng điểm **7.41/10** (base 7.41 × Lynch 1.00)
**Lynch Category:** Cyclical — (AI override) Giấy/bao bì commodity cycle; biên LNG phục hồi 16,8% cao nhất 5 năm là cycle margin recovery; 5Y CAGR -8,66% phản ánh chu kỳ giá giấy/bột giấy; phục hồi mạnh từ đáy 2023-2024; giá giấy phục hồi; LNST Q1/2026 +81% YoY; tồn kho OCC giá thấp đến T7/2026; Giao Long 3 chưa mở (2027); Gross margin 23% = cao nhất từ Q1/2021; supply tightening (factories đóng cửa Bắc Ninh), demand +10.8% YoY vs production -4.2% YoY; factories tại full capacity; Cycle=LNST +81% Q1/2026 phục hồi từ đáy dài (5Y CAGR -8.66%); biên gộp 23% cao nhất từ Q1/2021 nhưng ngành giấy còn thiếu cung; CAPEX Giao Long 3 mở rộng — tín hiệu tăng trưởng chưa đến đỉnh. | Cycle: Mid

| Chỉ tiêu | Giá trị |
|----------|---------|
| Giá / Vốn hóa | 36.450 VND / 3,671B VND |
| P/E / P/B / EV/EBITDA | 7.0x / 1.54 / 4.0x |
| ROE / ROA | 14.8% / 9.2% |
| Growth TTM (DT/LN) | +4.0% / +93.0% |
| 5Y CAGR (DT/LN) | -3.8% / -19.2% |
| Margin (Gross/Net) | 15.7% / 10.7% |
| D/E | 40.7% |
| Dividend Yield | 5.79% |
| Foreign Room còn | 15.4% (34.6% / max 50%) |
| Thanh khoản TB 1M | 13.2 tỷ/ngày |
| Khuyến nghị CTCK | **Mua 7** / Giữ 4 / Bán 0 (Target: 38,392) |
| Triển vọng 1Y / 3Y | **7** / **7** |

**Động lực:** giá giấy tăng 10% YoY 2026F nhờ thiếu hụt nguồn cung trong nước; biên LN gộp phục hồi lên ~20% từ 12-16% giai đoạn 2021-2025; lợi thế OCC giá thấp tích trữ từ cuối 2025; nhà máy Giao Long 3 vận hành Q3/2027 tăng 135% công suất

**Rủi ro:** SSI TRUNG LẬP target 35.000 và FPTS THEO DÕI target 30.800 dưới giá thị trường; avg target 38.392 chỉ nhỉnh hơn giá hiện tại; CAPEX Giao Long 3 cao 2.250 tỷ; biến động giá OCC nhập khẩu; nhà máy mới chưa đóng góp đến Q3/2027

**Cảnh báo:** 🚀 Breakout mạnh (9.1/10, 70d, vol 2.6x)

---

### 10. VPB — Ngân hàng

**Tier A** — Tổng điểm **7.41/10** (base 7.41 × Lynch 1.00)
**Lynch Category:** Stalwart — (AI override) TTM +80.6% chủ yếu base effect từ phục hồi chất lượng tài sản FE Credit (NPL giảm về 3.28%), không phải tăng trưởng core bền vững; P/B 1.11x gần đáy 10 năm — Stalwart phù hợp hơn Fast (theo pattern các bank khác đã override).

| Chỉ tiêu | Giá trị |
|----------|---------|
| Giá / Vốn hóa | 25.700 VND / 199,141B VND |
| P/E / P/B / EV/EBITDA | 6.8x / 1.14 / — |
| ROE / ROA | 14.0% / 2.0% |
| Growth TTM (DT/LN) | +32.6% / +80.6% |
| 5Y CAGR (DT/LN) | +11.3% / +16.1% |
| Margin (Gross/Net) | — / — |
| D/E | n/a (bank) |
| Dividend Yield | 1.99% |
| Foreign Room còn | 7.0% (23.0% / max 30%) |
| Thanh khoản TB 1M | 373.9 tỷ/ngày |
| Khuyến nghị CTCK | **Mua 9** / Giữ 11 / Bán 0 (Target: 35,063) |
| Triển vọng 1Y / 3Y | **8** / **8** |

**Động lực:** LNTT 6T2026 +68.1% YoY hoàn thành 46% kế hoạch năm; tín dụng hợp nhất +23.2% YTD cao nhất ngành; FE Credit phục hồi chất lượng tài sản — NPL giảm về 3.28%; VPBankS +44% và OPES +47% thu nhập ngoài lãi; P/B 1.11x gần đáy 10 năm; ACBS/MAS/BSC/KBSV/SHINHAN đồng loạt MUA

**Rủi ro:** NPL FE Credit tiêu dùng tiềm ẩn; NIM 5.44% tiếp tục áp lực do chi phí huy động cao; pha loãng 624 triệu CP qua cổ tức cổ phiếu và phát hành riêng lẻ; MBS KHẢ QUAN là rec gần nhất — không tính là Buy

---

## 4. Phân nhóm theo Peter Lynch Category

### 🚀 Fast Growers (EPS 5Y CAGR ≥20%) — 14 mã

| Mã | Ngành | Tier | Điểm | TV1Y | ROE | Growth TTM | P/E | DivYield |
|-----|-------|------|------|------|-----|-----------|-----|----------|
| **ELC** | Công nghệ | A | 7.30 | 7 | 12% | +31% | 11.9 | — |
| **FRT** | Bán lẻ | A | 7.28 | 8 | 25% | +115% | 22.6 | — |
| **DGW** | Bán lẻ | A | 7.28 | 8 | 17% | +71% | 11.4 | 2.4% |
| **TAL** | Bất động sản | B | 6.60 | 8 | 18% | +29% | 13.9 | 2.1% |
| **FPT** | Công nghệ | B | 6.49 | 7 | 27% | +6% | 12.3 | 2.9% |
| **VCK** | Dịch vụ tài ch | C | 5.79 | 6 | 27% | +72% | 16.5 | — |
| **HNG** | Thực phẩm & Đồ | C | 5.63 | 7 | -65% | +35% | -9.7 | — |
| **VLB** | Xây dựng & Vật | C | 5.45 | 4 | 36% | +172% | 3.7 | 10.1% |
| **PNJ** | Hàng tiêu dùng | C | 5.39 | 5 | 20% | +41% | 7.0 | 6.6% |
| **VPX** | Dịch vụ tài ch | C | 5.30 | 5 | 16% | +287% | 9.6 | — |
| **TRA** | Y tế | C | 5.09 | 6 | 18% | +17% | 11.8 | 10.6% |
| **BVH** | Bảo hiểm | C | 5.02 | 6 | 11% | +44% | 14.7 | 1.6% |
| **BFC** | Hóa chất | D | 4.73 | 5 | 26% | -7% | 10.6 | 7.3% |
| **TCX** | Dịch vụ tài ch | D | 4.58 | 5 | 15% | +85% | 18.7 | 1.2% |

### 🏛️ Stalwarts (8-15% growth, large cap, ROE>12%) — 32 mã

| Mã | Ngành | Tier | Điểm | TV1Y | ROE | Growth TTM | P/E | DivYield |
|-----|-------|------|------|------|-----|-----------|-----|----------|
| **VPB** | Ngân hàng | A | 7.41 | 8 | 14% | +81% | 6.8 | 2.0% |
| **VRE** | Bất động sản | A | 7.16 | 6 | 11% | +65% | 7.9 | 4.2% |
| **HDB** | Ngân hàng | A | 7.08 | 7 | 24% | +7% | 7.2 | — |
| **MBB** | Ngân hàng | A | 7.05 | 7 | 20% | -4% | 7.0 | 5.0% |
| **SIP** | Bất động sản | B | 6.89 | 7 | 29% | +4% | 8.4 | 10.0% |
| **BMP** | Xây dựng & Vật | B | 6.77 | 6 | 41% | +13% | 9.3 | 10.1% |
| **CTG** | Ngân hàng | B | 6.72 | 7 | 21% | +62% | 6.2 | 2.9% |
| **ACB** | Ngân hàng | B | 6.64 | 6 | 20% | +11% | 8.4 | 3.2% |
| **PHP** | Hàng & DV công | B | 6.53 | 8 | 12% | +50% | 13.0 | 3.5% |
| **TCB** | Ngân hàng | B | 6.45 | 7 | 14% | +12% | 8.3 | 5.3% |
| **SCS** | Du lịch & Giải | B | 6.33 | 5 | 49% | +5% | 5.8 | 17.6% |
| **SHB** | Ngân hàng | B | 6.32 | 6 | 19% | +50% | 5.2 | 0.0% |
| **MWG** | Bán lẻ | B | 6.27 | 8 | 20% | +105% | 11.2 | 1.4% |
| **TPB** | Ngân hàng | B | 6.25 | 6 | 17% | +10% | 5.3 | 0.1% |
| **BWE** | Tiện ích | B | 6.07 | 7 | 16% | +37% | 9.9 | 2.9% |
| **CTR** | Xây dựng & Vật | C | 5.97 | 7 | 30% | +15% | 15.1 | 4.8% |
| **NTP** | Xây dựng & Vật | C | 5.95 | 3 | 27% | +59% | 8.8 | 5.7% |
| **NAB** | Ngân hàng | C | 5.88 | 5 | 19% | +18% | 5.3 | — |
| **PVI** | Bảo hiểm | C | 5.87 | 5 | 15% | +37% | 12.9 | 8.1% |
| **VCB** | Ngân hàng | C | 5.84 | 7 | 17% | +5% | 11.9 | 1.5% |
| **MSB** | Ngân hàng | C | 5.81 | 5 | 14% | +30% | 8.4 | — |
| **TLG** | Hàng tiêu dùng | C | 5.68 | 4 | 17% | +8% | 11.0 | 8.7% |
| **DBD** | Y tế | C | 5.59 | 6 | 17% | -6% | 16.0 | 0.0% |
| **BID** | Ngân hàng | C | 5.38 | 7 | 17% | +16% | 8.9 | 2.4% |
| **MCH** | Thực phẩm & Đồ | C | 5.33 | 7 | 47% | -5% | 26.0 | 3.3% |

### 🐢 Slow Growers (cổ tức là chính) — 12 mã

| Mã | Ngành | Tier | Điểm | TV1Y | ROE | Growth TTM | P/E | DivYield |
|-----|-------|------|------|------|-----|-----------|-----|----------|
| **SAS** | Bán lẻ | S | 8.85 | 7 | 27% | +73% | 5.5 | 14.0% |
| **MCM** | Thực phẩm & Đồ | B | 6.86 | 7 | 10% | +10% | 11.4 | 7.7% |
| **VNM** | Thực phẩm & Đồ | B | 6.82 | 6 | 26% | +27% | 12.2 | 7.6% |
| **VIB** | Ngân hàng | B | 6.65 | 7 | 17% | +2% | 6.8 | 6.2% |
| **PAN** | Thực phẩm & Đồ | B | 6.27 | 5 | 12% | +42% | 4.1 | 17.4% |
| **PPH** | Hàng tiêu dùng | C | 5.99 | 5 | 22% | +30% | 3.9 | 9.6% |
| **SAB** | Thực phẩm & Đồ | C | 5.97 | 6 | 19% | +19% | 12.6 | 11.0% |
| **DHG** | Y tế | C | 5.89 | 6 | 23% | +16% | 12.9 | 5.3% |
| **HPA** | Thực phẩm & Đồ | C | 5.37 | 3 | — | — | 6.2 | 7.4% |
| **HTG** | Hàng tiêu dùng | D | 4.76 | 5 | 36% | -6% | 4.5 | 8.8% |
| **EIB** | Ngân hàng | D | 4.04 | 5 | 12% | -38% | 65.9 | — |
| **DCL** | Y tế | D | 2.74 | 4 | 2% | -104% | -1246.4 | — |

### 🔄 Cyclicals (theo chu kỳ ngành) — 81 mã

| Mã | Ngành | Tier | Điểm | Margin | Growth TTM | 5Y CAGR | P/E | Vị trí chu kỳ |
|-----|-------|------|------|--------|-----------|---------|-----|----------------|
| **DPR** | Hóa chất | A | 7.91 | 38.0% | +25% | +10.3% | 9.0 | Trough? |
| **VGC** | Xây dựng & Vật | A | 7.71 | 21.3% | +18% | -0.2% | 12.9 | Mid |
| **LCG** | Xây dựng & Vật | A | 7.59 | 10.5% | +22% | -6.6% | 9.8 | Mid |
| **POW** | Tiện ích | A | 7.48 | 16.4% | +251% | -0.1% | 6.8 | Mid |
| **DHC** | Nguyên vật liệ | A | 7.41 | 15.7% | +93% | -19.2% | 7.0 | Mid |
| **PHR** | Hóa chất | A | 7.37 | 23.6% | +82% | -7.8% | 8.9 | Trough? |
| **CTI** | Xây dựng & Vật | A | 7.35 | 36.7% | +15% | +39.4% | 7.8 | Mid |
| **TV2** | Hàng & DV công | A | 7.16 | 16.0% | +176% | +5.4% | 10.8 | Mid |
| **HPG** | Nguyên vật liệ | A | 7.15 | 16.7% | +74% | -1.2% | 7.9 | Mid |
| **GMD** | Hàng & DV công | A | 7.06 | 42.7% | +58% | +31.2% | 13.0 | Mid |
| **EVF** | Dịch vụ tài ch | B | 6.88 | — | +40% | +26.7% | 9.9 | Mid |
| **PVS** | Dầu khí | B | 6.84 | 3.4% | +50% | +25.9% | 9.0 | Mid |
| **PVT** | Hàng & DV công | B | 6.81 | 13.2% | +23% | +12.5% | 7.5 | Mid |
| **SSI** | Dịch vụ tài ch | B | 6.64 | 61.3% | +58% | +26.7% | 13.0 | Mid |
| **VCI** | Dịch vụ tài ch | B | 6.64 | 52.5% | +59% | -21.5% | 17.5 | Mid |
| **HT1** | Xây dựng & Vật | B | 6.61 | 12.9% | +163% | -19.5% | 12.7 | Mid |
| **ACG** | Nguyên vật liệ | B | 6.58 | 28.5% | +18% | -2.0% | 9.0 | Mid |
| **PVD** | Dầu khí | B | 6.55 | 23.7% | +40% | +58.0% | 15.5 | Mid |
| **MBS** | Dịch vụ tài ch | B | 6.54 | 64.8% | +55% | +20.7% | 14.7 | Mid |
| **CSM** | Ô tô & Phụ tùn | B | 6.39 | 12.7% | -19% | -2.2% | 25.6 | Trough? |
| **HCM** | Dịch vụ tài ch | B | 6.32 | 41.5% | +52% | +5.4% | 26.8 | Mid |
| **VCG** | Xây dựng & Vật | B | 6.29 | 13.8% | +305% | +62.9% | 2.7 | Mid |
| **FMC** | Thực phẩm & Đồ | B | 6.24 | 14.0% | +19% | +9.7% | 5.1 | Mid |
| **GVR** | Hóa chất | B | 6.22 | 28.5% | +31% | +1.9% | 18.0 | Trough? |
| **CII** | Xây dựng & Vật | B | 6.15 | 48.7% | -28% | +18.9% | 89.5 | Mid |

### 🩹 Turnarounds (TTM growth >100% từ đáy) — 14 mã

| Mã | Ngành | Tier | Điểm | TV1Y | ROE | Growth TTM | P/E | DivYield |
|-----|-------|------|------|------|-----|-----------|-----|----------|
| **HAG** | Thực phẩm & Đồ | A | 7.02 | 5 | 14% | +155% | 5.3 | — |
| **CTD** | Xây dựng & Vật | B | 6.98 | 8 | 8% | +88% | 8.9 | 1.6% |
| **OCB** | Ngân hàng | B | 6.36 | 6 | 12% | +254% | 7.5 | 0.1% |
| **DPG** | Xây dựng & Vật | B | 6.28 | 8 | 15% | +33% | 9.6 | 2.0% |
| **HDG** | Bất động sản | B | 6.27 | 6 | 9% | +20% | 9.1 | 3.1% |
| **BVB** | Ngân hàng | B | 6.22 | 7 | 8% | +1090% | 10.0 | — |
| **DXG** | Bất động sản | C | 5.85 | 7 | 3% | -25% | 76.2 | — |
| **ABB** | Ngân hàng | C | 5.66 | 6 | 15% | +206% | 7.0 | — |
| **HVN** | Du lịch & Giải | C | 5.02 | 4 | -203% | -44% | 15.6 | — |
| **STB** | Ngân hàng | D | 4.80 | 5 | 40% | +32% | 45.7 | — |
| **PLC** | Hóa chất | D | 4.77 | 5 | 9% | +50% | 11.7 | 0.0% |
| **CAP** | Nguyên vật liệ | D | 4.68 | 5 | 14% | +472% | 9.5 | 7.1% |
| **KDC** | Thực phẩm & Đồ | D | 4.63 | 5 | 2% | +413% | 28.6 | 2.3% |
| **HHP** | Nguyên vật liệ | D | 4.56 | 5 | 5% | +28% | 27.9 | — |

### 💎 Asset Plays (P/B <0.9, tiềm năng tài sản ẩn) — 26 mã

| Mã | Ngành | Tier | Điểm | TV1Y | ROE | Growth TTM | P/E | DivYield |
|-----|-------|------|------|------|-----|-----------|-----|----------|
| **LHG** | Bất động sản | A | 7.61 | 6 | 17% | -2% | 4.6 | 0.1% |
| **IDC** | Bất động sản | A | 7.53 | 7 | 31% | +33% | 6.3 | 8.9% |
| **IJC** | Bất động sản | A | 7.52 | 6 | 11% | +25% | 7.1 | 13.5% |
| **HHV** | Xây dựng & Vật | A | 7.40 | 7 | 10% | +34% | 9.3 | — |
| **DXP** | Hàng & DV công | A | 7.20 | 6 | 11% | +132% | 4.7 | 0.1% |
| **ADS** | Hàng tiêu dùng | B | 6.91 | 6 | 10% | +18% | 6.5 | 12.2% |
| **VHM** | Bất động sản | B | 6.56 | 6 | 12% | +144% | 7.4 | 8.8% |
| **MSN** | Thực phẩm & Đồ | B | 6.55 | 9 | 10% | +82% | 14.4 | — |
| **VGS** | Nguyên vật liệ | B | 6.17 | 6 | 19% | +53% | 4.6 | 5.6% |
| **NVL** | Bất động sản | B | 6.15 | 3 | -10% | +24% | 7.6 | — |
| **TVN** | Nguyên vật liệ | B | 6.13 | 7 | 8% | +88% | 8.6 | — |
| **HDC** | Bất động sản | B | 6.12 | 4 | 25% | +682% | 4.2 | — |
| **KDH** | Bất động sản | B | 6.07 | 6 | 5% | +212% | 11.5 | — |
| **REE** | Tiện ích | B | 6.04 | 7 | 13% | +10% | 10.9 | 2.2% |
| **NLG** | Bất động sản | C | 5.96 | 6 | 9% | -39% | 18.9 | 2.2% |
| **TCH** | Bất động sản | C | 5.79 | 7 | 2% | -62% | 37.9 | — |
| **NTC** | Bất động sản | C | 5.73 | 6 | 34% | +3% | 9.5 | 4.7% |
| **KBC** | Bất động sản | C | 5.44 | 7 | 7% | -18% | 22.3 | — |
| **FCN** | Xây dựng & Vật | C | 5.40 | 6 | 1% | +280% | 22.4 | 3.6% |
| **BCM** | Bất động sản | C | 5.29 | 6 | 18% | -42% | 20.6 | 2.6% |
| **ITC** | Bất động sản | C | 5.20 | 6 | 3% | +170% | 14.1 | — |
| **HHS** | Ô tô & Phụ tùn | C | 5.20 | 5 | 53% | -97% | 102.0 | — |
| **VEA** | Hàng & DV công | C | 5.07 | 4 | 27% | +5% | 6.0 | 13.5% |
| **SZC** | Bất động sản | C | 5.05 | 7 | 10% | -56% | 22.2 | 5.1% |
| **DRC** | Ô tô & Phụ tùn | D | 4.64 | 6 | 7% | -13% | 13.0 | 4.8% |

### ❓ Unknown (không đủ dữ liệu) — 2 mã

| Mã | Ngành | Tier | Điểm | TV1Y | ROE | Growth TTM | P/E | DivYield |
|-----|-------|------|------|------|-----|-----------|-----|----------|
| **GEG** | Tiện ích | D | 4.95 | 3 | 14% | -39% | 12.0 | — |
| **F88** | Dịch vụ tài ch | D | 4.86 | 6 | — | — | 14.5 | — |

---

## 5. Phân nhóm theo Tier

### Tier S — Hấp dẫn nhất (1 mã)

**SAS**

### Tier A — Tốt (23 mã)

**DPR**, **VGC**, **LHG**, **LCG**, **IDC**, **IJC**, **POW**, **DHC**, **VPB**, **HHV**, **PHR**, **CTI**, **ELC**, **FRT**, **DGW**, **DXP**, **TV2**, **VRE**, **HPG**, **HDB**, **GMD**, **MBB**, **HAG**

### Tier B — Trung bình khá (50 mã)

**CTD**, **ADS**, **SIP**, **EVF**, **MCM**, **PVS**, **VNM**, **PVT**, **BMP**, **CTG**, **VIB**, **SSI**, **ACB**, **VCI**, **HT1**, **TAL**, **ACG**, **VHM**, **PVD**, **MSN**, **MBS**, **PHP**, **FPT**, **TCB**, **CSM**, **OCB**, **SCS**, **HCM**, **SHB**, **VCG**, **DPG**, **HDG**, **PAN**, **MWG**, **TPB**, **FMC**, **BVB**, **GVR**, **VGS**, **NVL**, **CII**, **TVN**, **HDC**, **AAA**, **KDH**, **BWE**, **TNG**, **REE**, **PDR**, **CTS**

### Tier C — Trung bình (66 mã)

**VIX**, **PPH**, **CTR**, **SAB**, **NLG**, **NTP**, **DCM**, **DHG**, **NAB**, **GEL**, **PVI**, **VHC**, **DXG**, **VCB**, **VPI**, **DDV**, **MSB**, **ANV**, **TCH**, **VCK**, **HAH**, **NTC**, **BAF**, **VCP**, **TLG**, **ABB**, **HNG**, **PLX**, **VIP**, **DBD**, **DPM**, **SGN**, **DXS**, **SHS**, **MSR**, **DRI**, **VND**, **VLB**, **KBC**, **PC1**, **FCN**, **PNJ**, **BID**, **HPA**, **DBC**, **MCH**, **GAS**, **BSR**, **MSH**, **VPX**, **BCM**, **ITC**, **HHS**, **GEE**, **PTB**, **DIG**, **FTS**, **NT2**, **TRA**, **VEA**, **SZC**, **VSC**, **TCI**, **HVN**, **BVH**, **IDI**

### Tier D — Kém hấp dẫn (41 mã)

**TCM**, **DSE**, **ACV**, **GEG**, **GEX**, **QNS**, **PPC**, **TRC**, **F88**, **CMG**, **HSG**, **BSI**, **STB**, **VTP**, **PLC**, **HTG**, **IMP**, **VJC**, **BFC**, **VIC**, **ND2**, **CAP**, **DRC**, **KDC**, **NKG**, **PIV**, **TCX**, **HHP**, **KOS**, **OIL**, **C4G**, **FOX**, **SBT**, **VPL**, **SSB**, **LPB**, **QTP**, **EIB**, **SJS**, **DGC**, **DCL**

### Tier X — Loại (thanh khoản/free float) (0 mã)

*Không có.*

---

## 6. Phân tích theo ngành

### Bán lẻ (4 mã | điểm TB: 7.42 | P/E TB: 12.7)

| Mã | Lynch | Tier | Điểm | TV1Y | ROE | P/E | Giá |
|-----|-------|------|------|------|-----|-----|------|
| SAS | Slow | S | 8.85 | 7 | 27% | 5.5 | 34.700 |
| FRT | Fast | A | 7.28 | 8 | 25% | 22.6 | 143.500 |
| DGW | Fast | A | 7.28 | 8 | 17% | 11.4 | 43.000 |
| MWG | Stalw | B | 6.27 | 8 | 20% | 11.2 | 75.000 |

### Hóa chất (12 mã | điểm TB: 5.72 | P/E TB: 8.6)

| Mã | Lynch | Tier | Điểm | TV1Y | ROE | P/E | Giá |
|-----|-------|------|------|------|-----|-----|------|
| DPR | Cycli | A | 7.91 | 7 | 15% | 9.0 | 37.050 |
| PHR | Cycli | A | 7.37 | 10 | 18% | 8.9 | 61.200 |
| GVR | Cycli | B | 6.22 | 6 | 12% | 18.0 | 32.100 |
| AAA | Cycli | B | 6.09 | 3 | 7% | 5.2 | 7.120 |
| DCM | Cycli | C | 5.90 | 8 | 18% | 6.3 | 31.400 |
| DDV | Cycli | C | 5.81 | 5 | 29% | 4.5 | 18.200 |
| DPM | Cycli | C | 5.59 | 8 | 8% | 8.5 | 22.200 |
| DRI | Cycli | C | 5.51 | 5 | 24% | 4.6 | 14.100 |
| TRC | Cycli | D | 4.92 | 6 | 17% | 8.5 | 81.500 |
| PLC | Turna | D | 4.77 | 5 | 9% | 11.7 | 20.300 |
| BFC | Fast | D | 4.73 | 5 | 26% | 10.6 | 48.250 |
| DGC | Cycli | D | 3.80 | 2 | 22% | 7.5 | 43.050 |

### Xây dựng & Vật liệu (17 mã | điểm TB: 6.34 | P/E TB: 16.0)

| Mã | Lynch | Tier | Điểm | TV1Y | ROE | P/E | Giá |
|-----|-------|------|------|------|-----|-----|------|
| VGC | Cycli | A | 7.71 | 8 | 16% | 12.9 | 41.100 |
| LCG | Cycli | A | 7.59 | 7 | 5% | 9.8 | 7.180 |
| HHV | Asset | A | 7.40 | 7 | 10% | 9.3 | 10.150 |
| CTI | Cycli | A | 7.35 | 8 | 11% | 7.8 | 17.100 |
| CTD | Turna | B | 6.98 | 8 | 8% | 8.9 | 62.500 |
| BMP | Stalw | B | 6.77 | 6 | 41% | 9.3 | 145.500 |
| HT1 | Cycli | B | 6.61 | 7 | 4% | 12.7 | 12.900 |
| VCG | Cycli | B | 6.29 | 4 | 45% | 2.7 | 15.900 |
| DPG | Turna | B | 6.28 | 8 | 15% | 9.6 | 30.000 |
| CII | Cycli | B | 6.15 | 7 | 1% | 89.5 | 14.700 |
| CTR | Stalw | C | 5.97 | 7 | 30% | 15.1 | 77.000 |
| NTP | Stalw | C | 5.95 | 3 | 27% | 8.8 | 51.000 |
| GEL | Cycli | C | 5.88 | 6 | — | 0.0 | 30.550 |
| VLB | Fast | C | 5.45 | 4 | 36% | 3.7 | 48.500 |
| PC1 | Cycli | C | 5.42 | 4 | 10% | 7.2 | 20.600 |

### Bất động sản (27 mã | điểm TB: 5.89 | P/E TB: 19.7)

| Mã | Lynch | Tier | Điểm | TV1Y | ROE | P/E | Giá |
|-----|-------|------|------|------|-----|-----|------|
| LHG | Asset | A | 7.61 | 6 | 17% | 4.6 | 25.850 |
| IDC | Asset | A | 7.53 | 7 | 31% | 6.3 | 33.000 |
| IJC | Asset | A | 7.52 | 6 | 11% | 7.1 | 7.290 |
| VRE | Stalw | A | 7.16 | 6 | 11% | 7.9 | 25.300 |
| SIP | Stalw | B | 6.89 | 7 | 29% | 8.4 | 49.900 |
| TAL | Fast | B | 6.60 | 8 | 18% | 13.9 | 24.300 |
| VHM | Asset | B | 6.56 | 6 | 12% | 7.4 | 71.700 |
| HDG | Turna | B | 6.27 | 6 | 9% | 9.1 | 16.350 |
| NVL | Asset | B | 6.15 | 3 | -10% | 7.6 | 13.350 |
| HDC | Asset | B | 6.12 | 4 | 25% | 4.2 | 12.150 |
| KDH | Asset | B | 6.07 | 6 | 5% | 11.5 | 18.000 |
| PDR | Cycli | B | 6.03 | 6 | 5% | 20.0 | 12.300 |
| NLG | Asset | C | 5.96 | 6 | 9% | 18.9 | 24.000 |
| DXG | Turna | C | 5.85 | 7 | 3% | 76.2 | 11.550 |
| VPI | Cycli | C | 5.83 | 7 | 7% | 52.0 | 65.000 |

### Tiện ích (10 mã | điểm TB: 5.43 | P/E TB: 8.7)

| Mã | Lynch | Tier | Điểm | TV1Y | ROE | P/E | Giá |
|-----|-------|------|------|------|-----|-----|------|
| POW | Cycli | A | 7.48 | 8 | 6% | 6.8 | 13.600 |
| BWE | Stalw | B | 6.07 | 7 | 16% | 9.9 | 42.650 |
| REE | Asset | B | 6.04 | 7 | 13% | 10.9 | 46.100 |
| VCP | Cycli | C | 5.70 | 6 | 22% | 3.4 | 23.200 |
| GAS | Cycli | C | 5.32 | 6 | 19% | 15.8 | 83.500 |
| NT2 | Cycli | C | 5.13 | 5 | 15% | 4.9 | 21.400 |
| GEG | Unkno | D | 4.95 | 3 | 14% | 12.0 | 12.700 |
| PPC | Cycli | D | 4.93 | 3 | 5% | 10.6 | 8.990 |
| ND2 | Cycli | D | 4.68 | 5 | 21% | 8.4 | 33.300 |
| QTP | Cycli | D | 4.05 | 6 | 11% | 4.2 | 11.100 |

### Nguyên vật liệu (11 mã | điểm TB: 5.71 | P/E TB: 13.3)

| Mã | Lynch | Tier | Điểm | TV1Y | ROE | P/E | Giá |
|-----|-------|------|------|------|-----|-----|------|
| DHC | Cycli | A | 7.41 | 7 | 15% | 7.0 | 36.450 |
| HPG | Cycli | A | 7.15 | 8 | 12% | 7.9 | 21.700 |
| ACG | Cycli | B | 6.58 | 6 | 11% | 9.0 | 31.200 |
| VGS | Asset | B | 6.17 | 6 | 19% | 4.6 | 18.200 |
| TVN | Asset | B | 6.13 | 7 | 8% | 8.6 | 9.600 |
| MSR | Cycli | C | 5.53 | 6 | -4% | 19.8 | 43.500 |
| PTB | Cycli | C | 5.17 | 5 | 16% | 6.0 | 32.000 |
| HSG | Cycli | D | 4.82 | 4 | 4% | 13.4 | 10.850 |
| CAP | Turna | D | 4.68 | 5 | 14% | 9.5 | 44.000 |
| NKG | Cycli | D | 4.60 | 3 | 3% | 32.2 | 10.900 |
| HHP | Turna | D | 4.56 | 5 | 5% | 27.9 | 15.100 |

### Ngân hàng (20 mã | điểm TB: 5.95 | P/E TB: 13.1)

| Mã | Lynch | Tier | Điểm | TV1Y | ROE | P/E | Giá |
|-----|-------|------|------|------|-----|-----|------|
| VPB | Stalw | A | 7.41 | 8 | 14% | 6.8 | 25.700 |
| HDB | Stalw | A | 7.08 | 7 | 24% | 7.2 | 27.300 |
| MBB | Stalw | A | 7.05 | 7 | 20% | 7.0 | 20.850 |
| CTG | Stalw | B | 6.72 | 7 | 21% | 6.2 | 32.150 |
| VIB | Slow | B | 6.65 | 7 | 17% | 6.8 | 14.750 |
| ACB | Stalw | B | 6.64 | 6 | 20% | 8.4 | 22.750 |
| TCB | Stalw | B | 6.45 | 7 | 14% | 8.3 | 31.650 |
| OCB | Turna | B | 6.36 | 6 | 12% | 7.5 | 10.900 |
| SHB | Stalw | B | 6.32 | 6 | 19% | 5.2 | 11.900 |
| TPB | Stalw | B | 6.25 | 6 | 17% | 5.3 | 14.800 |
| BVB | Turna | B | 6.22 | 7 | 8% | 10.0 | 12.200 |
| NAB | Stalw | C | 5.88 | 5 | 19% | 5.3 | 11.600 |
| VCB | Stalw | C | 5.84 | 7 | 17% | 11.9 | 59.100 |
| MSB | Stalw | C | 5.81 | 5 | 14% | 8.4 | 15.900 |
| ABB | Turna | C | 5.66 | 6 | 15% | 7.0 | 17.000 |

### Công nghệ (3 mã | điểm TB: 6.20 | P/E TB: 12.9)

| Mã | Lynch | Tier | Điểm | TV1Y | ROE | P/E | Giá |
|-----|-------|------|------|------|-----|-----|------|
| ELC | Fast | A | 7.30 | 7 | 12% | 11.9 | 14.950 |
| FPT | Fast | B | 6.49 | 7 | 27% | 12.3 | 72.000 |
| CMG | Stalw | D | 4.83 | 6 | 13% | 14.6 | 24.500 |

### Hàng & DV công nghiệp (14 mã | điểm TB: 5.84 | P/E TB: 13.0)

| Mã | Lynch | Tier | Điểm | TV1Y | ROE | P/E | Giá |
|-----|-------|------|------|------|-----|-----|------|
| DXP | Asset | A | 7.20 | 6 | 11% | 4.7 | 14.700 |
| TV2 | Cycli | A | 7.16 | 8 | 4% | 10.8 | 26.200 |
| GMD | Cycli | A | 7.06 | 7 | 11% | 13.0 | 77.400 |
| PVT | Cycli | B | 6.81 | 8 | 12% | 7.5 | 20.450 |
| PHP | Stalw | B | 6.53 | 8 | 12% | 13.0 | 48.500 |
| HAH | Cycli | C | 5.79 | 7 | 31% | 7.3 | 48.400 |
| VIP | Cycli | C | 5.62 | 6 | 9% | 12.6 | 9.750 |
| SGN | Cycli | C | 5.59 | 3 | 22% | 8.5 | 54.000 |
| GEE | Cycli | C | 5.18 | 5 | 48% | 12.3 | 68.200 |
| VEA | Asset | C | 5.07 | 4 | 27% | 6.0 | 35.200 |
| VSC | Cycli | C | 5.04 | 5 | 9% | 16.7 | 15.300 |
| ACV | Stalw | D | 4.98 | 3 | 19% | 13.3 | 41.500 |
| GEX | Cycli | D | 4.95 | 3 | 14% | 25.0 | 26.250 |
| VTP | Stalw | D | 4.77 | 6 | 23% | 31.4 | 54.600 |

### Thực phẩm & Đồ uống (18 mã | điểm TB: 5.76 | P/E TB: 18.4)

| Mã | Lynch | Tier | Điểm | TV1Y | ROE | P/E | Giá |
|-----|-------|------|------|------|-----|-----|------|
| HAG | Turna | A | 7.02 | 5 | 14% | 5.3 | 14.150 |
| MCM | Slow | B | 6.86 | 7 | 10% | 11.4 | 26.950 |
| VNM | Slow | B | 6.82 | 6 | 26% | 12.2 | 63.800 |
| MSN | Asset | B | 6.55 | 9 | 10% | 14.4 | 69.800 |
| PAN | Slow | B | 6.27 | 5 | 12% | 4.1 | 19.950 |
| FMC | Cycli | B | 6.24 | 6 | 15% | 5.1 | 33.850 |
| SAB | Slow | C | 5.97 | 6 | 19% | 12.6 | 46.800 |
| VHC | Cycli | C | 5.87 | 7 | 17% | 7.7 | 53.000 |
| ANV | Cycli | C | 5.80 | 5 | 24% | 5.3 | 17.150 |
| BAF | Cycli | C | 5.70 | 7 | 13% | 125.3 | 32.500 |
| HNG | Fast | C | 5.63 | 7 | -65% | -9.7 | 6.700 |
| HPA | Slow | C | 5.37 | 3 | — | 6.2 | 28.450 |
| DBC | Cycli | C | 5.34 | 4 | 22% | 6.1 | 16.450 |
| MCH | Stalw | C | 5.33 | 7 | 47% | 26.0 | 139.500 |
| IDI | Cycli | C | 5.01 | 5 | 3% | 8.1 | 4.910 |

### Hàng tiêu dùng cá nhân (8 mã | điểm TB: 5.63 | P/E TB: 6.5)

| Mã | Lynch | Tier | Điểm | TV1Y | ROE | P/E | Giá |
|-----|-------|------|------|------|-----|-----|------|
| ADS | Asset | B | 6.91 | 6 | 10% | 6.5 | 8.230 |
| TNG | Cycli | B | 6.04 | 7 | 19% | 5.0 | 16.900 |
| PPH | Slow | C | 5.99 | 5 | 22% | 3.9 | 25.900 |
| TLG | Stalw | C | 5.68 | 4 | 17% | 11.0 | 52.600 |
| PNJ | Fast | C | 5.39 | 5 | 20% | 7.0 | 39.900 |
| MSH | Cycli | C | 5.31 | 6 | 32% | 5.0 | 30.200 |
| TCM | Cycli | D | 5.00 | 3 | 12% | 8.8 | 16.500 |
| HTG | Slow | D | 4.76 | 5 | 36% | 4.5 | 34.150 |

### Dịch vụ tài chính (17 mã | điểm TB: 5.68 | P/E TB: 20.6)

| Mã | Lynch | Tier | Điểm | TV1Y | ROE | P/E | Giá |
|-----|-------|------|------|------|-----|-----|------|
| EVF | Cycli | B | 6.88 | 7 | 9% | 9.9 | 12.550 |
| SSI | Cycli | B | 6.64 | 7 | 13% | 13.0 | 20.750 |
| VCI | Cycli | B | 6.64 | 7 | 9% | 17.5 | 22.100 |
| MBS | Cycli | B | 6.54 | 6 | 14% | 14.7 | 18.100 |
| HCM | Cycli | B | 6.32 | 6 | 10% | 26.8 | 26.300 |
| CTS | Cycli | B | 6.02 | 5 | 25% | 16.8 | 23.300 |
| VIX | Cycli | C | 6.00 | 5 | 24% | 8.8 | 13.500 |
| VCK | Fast | C | 5.79 | 6 | 27% | 16.5 | 30.400 |
| SHS | Cycli | C | 5.53 | 3 | 12% | 14.2 | 15.900 |
| VND | Cycli | C | 5.47 | 4 | 10% | 9.5 | 16.900 |
| VPX | Fast | C | 5.30 | 5 | 16% | 9.6 | 25.550 |
| FTS | Cycli | C | 5.13 | 5 | 10% | 20.8 | 23.000 |
| TCI | Cycli | C | 5.04 | 5 | 9% | 82.3 | 10.000 |
| DSE | Cycli | D | 4.99 | 5 | 7% | 41.4 | 23.100 |
| F88 | Unkno | D | 4.86 | 6 | — | 14.5 | 63.400 |

### Dầu khí (5 mã | điểm TB: 5.76 | P/E TB: 13.9)

| Mã | Lynch | Tier | Điểm | TV1Y | ROE | P/E | Giá |
|-----|-------|------|------|------|-----|-----|------|
| PVS | Cycli | B | 6.84 | 7 | 11% | 9.0 | 37.000 |
| PVD | Cycli | B | 6.55 | 7 | 5% | 15.5 | 18.600 |
| PLX | Cycli | C | 5.62 | 7 | 10% | 15.0 | 37.950 |
| BSR | Cycli | C | 5.32 | 7 | 4% | 6.8 | 26.850 |
| OIL | Cycli | D | 4.49 | 5 | 4% | 23.0 | 13.500 |

### Ô tô & Phụ tùng (3 mã | điểm TB: 5.41 | P/E TB: 46.9)

| Mã | Lynch | Tier | Điểm | TV1Y | ROE | P/E | Giá |
|-----|-------|------|------|------|-----|-----|------|
| CSM | Cycli | B | 6.39 | 6 | 6% | 25.6 | 13.950 |
| HHS | Asset | C | 5.20 | 5 | 53% | 102.0 | 10.450 |
| DRC | Asset | D | 4.64 | 6 | 7% | 13.0 | 10.550 |

### Du lịch & Giải trí (4 mã | điểm TB: 5.09 | P/E TB: 27.9)

| Mã | Lynch | Tier | Điểm | TV1Y | ROE | P/E | Giá |
|-----|-------|------|------|------|-----|-----|------|
| SCS | Stalw | B | 6.33 | 5 | 49% | 5.8 | 45.500 |
| HVN | Turna | C | 5.02 | 4 | -203% | 15.6 | 23.050 |
| VJC | Cycli | D | 4.73 | 2 | 8% | 44.0 | 124.500 |
| VPL | Cycli | D | 4.29 | 5 | 7% | 46.2 | 76.900 |

### Y tế (5 mã | điểm TB: 4.81 | P/E TB: 14.2)

| Mã | Lynch | Tier | Điểm | TV1Y | ROE | P/E | Giá |
|-----|-------|------|------|------|-----|-----|------|
| DHG | Slow | C | 5.89 | 6 | 23% | 12.9 | 94.900 |
| DBD | Stalw | C | 5.59 | 6 | 17% | 16.0 | 49.200 |
| TRA | Fast | C | 5.09 | 6 | 18% | 11.8 | 36.900 |
| IMP | Stalw | D | 4.76 | 6 | 17% | 16.1 | 37.650 |
| DCL | Slow | D | 2.74 | 4 | 2% | -1246.4 | 38.500 |

### Bảo hiểm (2 mã | điểm TB: 5.44 | P/E TB: 13.8)

| Mã | Lynch | Tier | Điểm | TV1Y | ROE | P/E | Giá |
|-----|-------|------|------|------|-----|-----|------|
| PVI | Stalw | C | 5.87 | 5 | 15% | 12.9 | 67.000 |
| BVH | Fast | C | 5.02 | 6 | 11% | 14.7 | 65.900 |

---

## 7. Biến động tuần (Score Revision)

### 📈 Tăng điểm mạnh nhất

| Mã | Tier | Tổng | Δ tuần | Lý do chính |
|-----|------|------|--------|-------------|
| **CTI** | A | 7.35 | **+1.90** | C→A |
| **POW** | A | 7.48 | **+1.82** | TV1Y +2, C→A |
| **PPH** | C | 5.99 | **+1.72** | — |
| **CTD** | B | 6.98 | **+1.68** | C→B |
| **PVS** | B | 6.84 | **+1.65** | C→B |
| **HPG** | A | 7.15 | **+1.62** | C→A |
| **PVT** | B | 6.81 | **+1.61** | TV1Y +1, C→B |
| **LHG** | A | 7.61 | **+1.60** | B→A |
| **FRT** | A | 7.28 | **+1.58** | C→A |
| **FMC** | B | 6.24 | **+1.54** | C→B |
| **PHR** | A | 7.37 | **+1.53** | B→A |
| **TV2** | A | 7.16 | **+1.52** | C→A |
| **MWG** | B | 6.27 | **+1.49** | C→B |
| **HAG** | A | 7.02 | **+1.48** | C→A |
| **GVR** | B | 6.22 | **+1.47** | C→B |

### 📉 Giảm điểm mạnh nhất

| Mã | Tier | Tổng | Δ tuần | Lý do chính |
|-----|------|------|--------|-------------|
| SJS | D | 3.95 | **-2.23** | B→D |
| FTS | C | 5.13 | **-1.44** | B→C |
| KOS | D | 4.49 | **-1.39** | C→D |
| SBT | D | 4.38 | **-1.33** | C→D |
| GEX | D | 4.95 | **-1.30** | TV1Y -1, B→D |
| HSG | D | 4.82 | **-1.18** | B→D |
| TCM | D | 5.00 | **-1.03** | B→D |
| VIC | D | 4.71 | **-1.00** | C→D |
| VSC | C | 5.04 | **-1.00** | B→C |
| NKG | D | 4.60 | **-0.90** | C→D |
| STB | D | 4.80 | **-0.87** | C→D |
| BAF | C | 5.70 | **-0.87** | B→C |
| KDC | D | 4.63 | **-0.75** | C→D |
| SCS | B | 6.33 | **-0.73** | TV1Y -1, A→B |
| VJC | D | 4.73 | **-0.67** | TV1Y -1, C→D |

---

## 8. Thống kê

| Chỉ tiêu | Giá trị |
|----------|---------|
| Tổng số CK | 181 |
| Có định tính | 181 |
| Tier S | 1 |
| Tier A | 23 |
| Tier B | 50 |
| Tier C | 66 |
| Tier D | 41 |
| Tier X | 0 |
| P/E trung vị | 10.7x |
| Có upside >20% | 87 |
| Foreign room <5% | 28 |
| Liquidity >5B/ngày | 138 |

---

*Báo cáo tự động — 23/08/2026*