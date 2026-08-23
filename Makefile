.PHONY: help install daily weekly biweekly quarterly fetch fundamentals lynch report update-companies sync-universe clean-cache clean-backtest backtest backtest-fetch ai-qualitative ai-lynch ai-cycle ai-list schedule

.DEFAULT_GOAL := help

# ─── Help ────────────────────────────────────────────────────────────────────

help:
	@echo "Stock Guess System — VN stock screener"
	@echo ""
	@echo "Periodic targets:"
	@echo "  daily       — T2-T6 sau 16h: giá, momentum, target px (~5 phút)"
	@echo "  weekly      — T7 sáng: + fundamentals, Lynch (~10 phút)"
	@echo "  biweekly    — CN (mỗi 2 tuần): + báo cáo CTCK + AI batch (manual)"
	@echo "  quarterly   — Sau BCTC: + refresh universe (~15 phút)"
	@echo ""
	@echo "Individual:"
	@echo "  fetch | fundamentals | lynch | report | update-companies"
	@echo "  (snapshot is auto-saved by 'report' — no separate target needed)"
	@echo ""
	@echo "Backtest (Phase 1, technical-only):"
	@echo "  backtest-fetch  — build 4y price cache (~3-5 phút lần đầu)"
	@echo "  backtest        — run sim, in summary"
	@echo "  python simple/backtest.py run --detail   # per-month detail"
	@echo ""
	@echo "AI tasks (manual — paste prompt vào Claude/GPT/etc):"
	@echo "  ai-list           — list all AI tasks + prompt files"
	@echo "  ai-qualitative    — biweekly: outlook + drivers + risks từ báo cáo CTCK"
	@echo "  ai-lynch          — quarterly: review Lynch classification, override khi rule-based sai"
	@echo "  ai-cycle          — biweekly: cycle position cho Cyclicals"
	@echo ""
	@echo "Setup: make install"

# ─── Setup ───────────────────────────────────────────────────────────────────

install:
	pip install -r requirements.txt

# ─── Periodic tasks (4 cadences) ─────────────────────────────────────────────

# Schedule status
schedule:
	@python scripts/check_schedule.py

# Daily — after market close (~16:00 ICT, T2-T6)
daily: fetch report
	@echo "✓ Daily run complete"
	@python scripts/check_schedule.py --mark daily

# Weekly — Saturday morning (snapshot auto-saved by report target)
weekly: fundamentals lynch fetch report
	@echo "✓ Weekly run complete"
	@python scripts/check_schedule.py --mark weekly

# Biweekly — Sunday (every 2 weeks): triggers manual AI workflow
biweekly: weekly
	@echo ""
	@echo "═══════════════════════════════════════════════════════════════════"
	@echo " BIWEEKLY — manual AI steps (run in order; có dependency)"
	@echo "═══════════════════════════════════════════════════════════════════"
	@echo ""
	@echo " 1. Download CTCK reports:"
	@echo "      cd analyze && python fetch_simplize_full.py"
	@echo ""
	@echo " 2. Update qualitative outlook (independent, run first):"
	@echo "      make ai-qualitative   # ~\$$10, Sonnet 4.6"
	@echo ""
	@echo " 3. Update cycle position for Cyclicals (uses Lynch from previous quarterly):"
	@echo "      make ai-cycle         # ~\$$3, Sonnet 4.6"
	@echo ""
	@echo " 4. Re-generate report:"
	@echo "      make report"
	@echo ""
	@echo " (ai-lynch chạy quarterly — không cần biweekly)"

# Quarterly — after BCTC publication (~45 days after quarter end)
quarterly: update-companies fundamentals lynch fetch sync-universe report
	@python scripts/check_schedule.py --mark quarterly
	@echo ""
	@echo "═══════════════════════════════════════════════════════════════════"
	@echo " QUARTERLY — script tasks done. Next: AI updates for new universe."
	@echo "═══════════════════════════════════════════════════════════════════"
	@echo ""
	@echo " Universe vừa đổi → mã mới chưa có outlook, mã cũ có thể stale."
	@echo " AI tasks recommended — chạy theo THỨ TỰ NÀY (có dependency):"
	@echo ""
	@echo "  1. make ai-qualitative (~\$$10, Sonnet 4.6) — outlook + drivers + risks"
	@echo "                          (independent — đọc CTCK PDFs)"
	@echo "  2. make ai-lynch       (~\$$4, Opus 4.7) — review classification"
	@echo "                          (dùng outlook tươi từ bước 1 để judgment tốt hơn)"
	@echo "  3. make ai-cycle       (~\$$3, Sonnet 4.6) — cycle position"
	@echo "                          (chỉ những Cyclical đã confirmed ở bước 2)"
	@echo "  4. make report          — re-score với AI data mới"
	@echo ""
	@echo " Tổng manual time: ~20-30 phút"

# ─── Individual targets ──────────────────────────────────────────────────────

fetch:
	cd simple && python main.py

fundamentals:
	cd simple && python update_fundamentals.py

lynch:
	cd simple && python classify_lynch.py

report:
	cd simple && python generate_report_vn.py

update-companies:
	cd simple && python update_companies.py

sync-universe:
	python scripts/sync_universe.py

# ─── AI tasks (manual workflow) ──────────────────────────────────────────────

# List all AI tasks
ai-list:
	@echo "AI tasks — 2 cách chạy:"
	@echo ""
	@echo "  A. Slash command trong Claude Code (khuyến nghị):"
	@echo "       /ai-qualitative   — biweekly, Sonnet 4.6"
	@echo "       /ai-lynch         — quarterly, Opus 4.7"
	@echo "       /ai-cycle         — biweekly cyclical, Sonnet 4.6"
	@echo "       (định nghĩa: .claude/commands/ai-*.md)"
	@echo ""
	@echo "  B. Copy-paste prompt vào Claude.ai/web (khi không dùng Claude Code):"
	@echo ""
	@echo "┌──────────────────────┬────────────────────┬─────────────────────────────┐"
	@echo "│ Task                 │ Model recommended  │ Cost ước tính / lần        │"
	@echo "├──────────────────────┼────────────────────┼─────────────────────────────┤"
	@echo "│ ai-qualitative       │ Sonnet 4.6         │ \$$5-15  (168 mã, biweekly)  │"
	@echo "│ ai-lynch             │ Opus 4.7           │ \$$3-5   (30-50 mã, quarterly)│"
	@echo "│ ai-cycle             │ Sonnet 4.6         │ \$$2-4   (50 mã, biweekly)   │"
	@echo "└──────────────────────┴────────────────────┴─────────────────────────────┘"
	@echo ""
	@echo "  1. Biweekly outlook update (largest):"
	@echo "       analyze/docs/update_qualitative_prompt.md"
	@echo "       → cập nhật Outlook_1Y/3Y, Growth_Drivers, Key_Risks"
	@echo "       → Model: Sonnet 4.6 (balance cost/quality cho task lặp)"
	@echo ""
	@echo "  2. Lynch classification review (quarterly):"
	@echo "       analyze/docs/lynch_review_prompt.md"
	@echo "       → override Lynch_Override khi rule-based phân loại sai"
	@echo "       → Model: Opus 4.7 (judgment-heavy, low volume)"
	@echo ""
	@echo "  3. Cycle position for Cyclicals (biweekly):"
	@echo "       analyze/docs/cycle_position_prompt.md"
	@echo "       → Cycle_Position = Trough/Early/Mid/Late/Peak"
	@echo "       → Model: Sonnet 4.6 (industry analysis vừa phải)"
	@echo ""
	@echo "All update vào: data/companies_qualitative.csv"
	@echo "Sau đó chạy: make report"

# AI: update qualitative outlook from CTCK reports (biweekly)
ai-qualitative:
	@echo ""
	@echo "═══════════════════════════════════════════════════════════════════"
	@echo " AI TASK — Update qualitative outlook (biweekly)"
	@echo "═══════════════════════════════════════════════════════════════════"
	@echo ""
	@echo " 🤖 Model: Claude Sonnet 4.6 (claude-sonnet-4-6)"
	@echo "    Lý do: balance cost/quality cho 168 mã × 4 batch song song."
	@echo "    Cost ước tính: \$$5-15/lần chạy"
	@echo "    Alternative rẻ:  Haiku 4.5 (chấp nhận sai sót cao hơn)"
	@echo "    Alternative cao: Opus 4.7 (đắt 5x — chỉ dùng quý quan trọng)"
	@echo ""
	@echo " Workflow:"
	@echo "  1. python analyze/fetch_simplize_full.py  # download new CTCK PDFs"
	@echo "  2. Mở prompt: analyze/docs/update_qualitative_prompt.md"
	@echo "  3. Paste prompt + run trên 4 AI agents song song (chia 4 batch ~42 mã)"
	@echo "  4. Merge output → data/companies_qualitative.csv"
	@echo "  5. make report"
	@echo ""
	@echo " Prompt chi tiết:"
	@echo "  ▶ open analyze/docs/update_qualitative_prompt.md"
	@echo ""
	@if [ ! -f analyze/docs/update_qualitative_prompt.md ]; then \
		echo " ⚠ Prompt file missing!"; exit 1; \
	fi
	@echo " Sau khi AI xong: python scripts/check_schedule.py --mark ai_qualitative"

# AI: review Lynch classification (quarterly)
ai-lynch:
	@echo ""
	@echo "═══════════════════════════════════════════════════════════════════"
	@echo " AI TASK — Lynch classification review (quarterly)"
	@echo "═══════════════════════════════════════════════════════════════════"
	@echo ""
	@echo " 🤖 Model: Claude Opus 4.7 (claude-opus-4-7)"
	@echo "    Lý do: judgment-heavy task (Asset hidden, Turnaround thật vs"
	@echo "           base effect, Cyclical nhầm Fast). Low volume (~30-50 mã)"
	@echo "           → đáng dùng model mạnh."
	@echo "    Cost ước tính: \$$3-5/lần chạy"
	@echo "    Alternative cheaper: Sonnet 4.6 (đủ tốt cho 80% trường hợp)"
	@echo ""
	@echo " Mục đích: rule-based ở simple/classify_lynch.py có thể nhầm với:"
	@echo "  • Asset Play ẩn (DN BĐS có quỹ đất, holding có cty con niêm yết)"
	@echo "  • Turnaround thật vs base effect"
	@echo "  • Cyclical bị nhầm Fast trong giai đoạn phục hồi mạnh"
	@echo ""
	@echo " Workflow:"
	@echo "  1. Mở prompt: analyze/docs/lynch_review_prompt.md"
	@echo "  2. AI đọc data/companies_lynch.csv + companies_fundamental.csv"
	@echo "  3. Override vào data/companies_qualitative.csv (cột Lynch_Override + Lynch_Reason)"
	@echo "  4. make report"
	@echo ""
	@echo " Prompt chi tiết:"
	@echo "  ▶ open analyze/docs/lynch_review_prompt.md"
	@echo ""
	@if [ ! -f analyze/docs/lynch_review_prompt.md ]; then \
		echo " ⚠ Prompt file missing!"; exit 1; \
	fi
	@echo " Sau khi AI xong: python scripts/check_schedule.py --mark ai_lynch"

# AI: cycle position for Cyclicals (biweekly)
ai-cycle:
	@echo ""
	@echo "═══════════════════════════════════════════════════════════════════"
	@echo " AI TASK — Cycle position for Cyclicals (biweekly)"
	@echo "═══════════════════════════════════════════════════════════════════"
	@echo ""
	@echo " 🤖 Model: Claude Sonnet 4.6 (claude-sonnet-4-6)"
	@echo "    Lý do: industry analysis vừa phải (margin trend, capacity, giá"
	@echo "           hàng hóa), ~50 mã Cyclical biweekly. Sonnet đủ chất lượng"
	@echo "           và rẻ hơn Opus đáng kể cho task lặp."
	@echo "    Cost ước tính: \$$2-4/lần chạy"
	@echo "    Alternative cao: Opus 4.7 cho ngành phức tạp (BĐS với chu kỳ"
	@echo "                     lãi suất + chính sách + pháp lý)"
	@echo ""
	@echo " Mục đích: với mã Lynch=Cyclical, AI đánh giá vị trí trong chu kỳ"
	@echo " (Trough/Early/Mid/Late/Peak) → tín hiệu mua/bán quan trọng nhất"
	@echo " cho đầu tư cyclical theo Peter Lynch."
	@echo ""
	@echo " Số mã cần review: ~50 mã Cyclical"
	@echo ""
	@echo " Workflow:"
	@echo "  1. Mở prompt: analyze/docs/cycle_position_prompt.md"
	@echo "  2. AI dùng margin trend, PE, capacity, giá hàng hóa, báo cáo CTCK"
	@echo "  3. Update Cycle_Position vào data/companies_qualitative.csv"
	@echo "  4. make report  (warning sẽ hiển thị mã ở Late/Peak ⚠)"
	@echo ""
	@echo " Prompt chi tiết:"
	@echo "  ▶ open analyze/docs/cycle_position_prompt.md"
	@echo ""
	@if [ ! -f analyze/docs/cycle_position_prompt.md ]; then \
		echo " ⚠ Prompt file missing!"; exit 1; \
	fi
	@echo " Sau khi AI xong: python scripts/check_schedule.py --mark ai_cycle"

# ─── Backtest (Phase 1) ──────────────────────────────────────────────────────

backtest-fetch:
	cd simple && python backtest.py fetch

backtest:
	cd simple && python backtest.py run --output ../data/backtest_phase1.csv

# ─── Maintenance ─────────────────────────────────────────────────────────────

clean-cache:
	rm -rf simple/data/.cache simple/data/.cache_fundamental
	@echo "✓ Caches cleared (backtest cache preserved — use clean-backtest to clear)"

clean-backtest:
	rm -rf simple/data/.cache_backtest
	@echo "✓ Backtest cache cleared"
