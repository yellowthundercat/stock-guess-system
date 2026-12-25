---
name: ai-qualitative
description: Cập nhật outlook 1Y/3Y, growth drivers, key risks từ báo cáo CTCK Simplize cho toàn bộ universe. Biweekly task. Sonnet 5.6, agent song song mỗi batch ~13 mã.
argument-hint: "[TICKER,TICKER,...] (bỏ trống = toàn bộ)"
allowed-tools: [Read, Write, Glob, Grep, Agent, Bash(python3 scripts/ai_qualitative.py:*), Bash(python3 scripts/check_schedule.py:*), Bash(python3 fetch_simplize_full.py:*), Bash(make report:*), Bash(ls:*), Bash(wc:*)]
model: claude-sonnet-5-6
effort: medium
---

Cập nhật outlook định tính trong `data/companies_qualitative.csv` từ báo cáo CTCK. Người dùng dùng điểm này để xếp hạng cổ phiếu, nên điều quan trọng nhất là mọi mã được chấm theo cùng một quy tắc và mọi số đều truy được về báo cáo.

Tham số: `$ARGUMENTS` là danh sách mã cần chạy lại; bỏ trống thì chạy toàn bộ.

## Phân công

- `scripts/ai_qualitative.py` làm phần máy móc: tạo batch (kèm thang điểm cho agent), tính `Outlook_1Y`, merge, kiểm tra. Muốn đổi quy tắc chấm thì sửa hàm `header` và `outlook_from_forecast` trong đó, đồng thời cập nhật [update_qualitative_prompt.md](analyze/docs/update_qualitative_prompt.md). Không cần đọc script để chạy.
- Subagent đọc báo cáo, trích số dự phóng và chấm các cột định tính.
- Bạn điều phối, kiểm tra kết quả bất thường và báo cáo.

`<work>` bên dưới là một thư mục tạm (dùng scratchpad nếu có).

## Các bước

1. **Báo cáo mới.** Nếu `analyze/data/reports/manifest.csv` không được cập nhật hôm nay, chạy `python3 fetch_simplize_full.py` từ thư mục `analyze/` (cần `pdfplumber`). Nếu `companies_insight.csv` có giá bằng 0, báo người dùng vì upside sẽ sai.
2. **Tạo batch.** `python3 scripts/ai_qualitative.py build --work <work>` (thêm `--tickers` khi có tham số).
3. **Chấm.** Mỗi file `batch_N.txt` giao cho một agent `model: sonnet`, gọi tất cả trong cùng một lượt:
   > Read <work>/batch_N.txt completely (in parts if needed) and follow the instructions at the top of the file. In your final reply, list only the tickers that needed a judgment call and why.
4. **Merge.** Khi agent xong: `python3 scripts/ai_qualitative.py merge --work <work> N`. Dòng báo `!` là dòng chưa được merge: sửa file kết quả rồi merge lại batch đó.
5. **Kiểm tra.** `python3 scripts/ai_qualitative.py check --work <work>`. Với mỗi mã đổi `Outlook_1Y` từ 2 điểm trở lên, đối chiếu số dự phóng trong `Fwd_Sources` (file `batch_N_results.*`) với báo cáo gốc bằng Grep; sửa nếu sai.
6. **Sinh báo cáo.** `make report`, rồi `python3 scripts/check_schedule.py --mark ai_qualitative`.

Ghi đè chỉ áp dụng cho các cột outlook, drivers, risks, catalyst, structural risk và EPS growth. `Sector`, `Target_Price` và các cột Lynch/Cycle do script fetch, `/ai-lynch` và `/ai-cycle` quản lý.

Nếu gặp tình huống quy tắc không nói tới và nó ảnh hưởng nhiều mã (vd phải đổi năm dự phóng), nêu lựa chọn cho người dùng trước khi áp dụng thay vì tự đặt quy tắc mới giữa chừng.

## Báo cáo cuối

Nêu: số mã đã chấm và số mã không có báo cáo; top 5 thay đổi kèm lý do; mọi quyết định bạn hoặc agent tự đưa ra; số nào chưa kiểm tra lại với báo cáo gốc; lỗi dữ liệu phát hiện được.
