#!/usr/bin/env python3
"""
Fetch analysis reports from Simplize.vn for all tickers.

Supports incremental mode: PDF texts are cached in data/reports/{TICKER}/pdfs/
so subsequent runs only download NEW reports.

Usage:
    python3 fetch_simplize_full.py            # incremental (skip cached PDFs)
    python3 fetch_simplize_full.py --full      # re-download everything

Workflow:
1. Fetch https://simplize.vn/co-phieu/{TICKER}/bao-cao (always, to get fresh metadata)
2. Parse __NEXT_DATA__ for report metadata (target price, source, date, PDF link)
3. Download & parse PDFs that are NOT already cached
4. Save rich markdown in data/reports/{TICKER}/
5. Update data/reports/manifest.csv
6. Update Target_Price in data/companies_qualitative.csv
"""

import csv
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path

import logging

import pdfplumber
import requests

# pdfminer warns "Could not get FontBBox..." on malformed font descriptors; harmless.
logging.getLogger("pdfminer").setLevel(logging.ERROR)

BASE_DIR = Path(__file__).resolve().parent
REPORTS_DIR = BASE_DIR / "data" / "reports"
QUAL_CSV = BASE_DIR.parent / "data" / "companies_qualitative.csv"
MANIFEST_CSV = REPORTS_DIR / "manifest.csv"

TOP_N_PDF = 2          # download top N most recent PDFs per ticker
MAX_PDF_PAGES = 6      # parse first N pages of each PDF
HALF_LIFE_DAYS = 60    # for target price weighting (60d: ~3 months, 180d: ~15% weight)
MAX_WORKERS = 8        # parallel fetches
REQUEST_TIMEOUT = 30
TODAY = datetime.now()

SESSION = requests.Session()
SESSION.headers.update({
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
    "Accept": "text/html,application/xhtml+xml",
    "Accept-Language": "vi-VN,vi;q=0.9,en;q=0.8",
})


def parse_date(date_str: str) -> datetime | None:
    for fmt in ("%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(date_str, fmt)
        except ValueError:
            continue
    return None


def get_cached_pdf_path(ticker: str, report_id: int) -> Path:
    """Path to cached PDF text for a specific report."""
    return REPORTS_DIR / ticker / "pdfs" / f"{report_id}.txt"


def load_cached_pdf(ticker: str, report_id: int) -> str | None:
    """Load previously cached PDF text. Returns None if not cached."""
    path = get_cached_pdf_path(ticker, report_id)
    if path.exists():
        return path.read_text(encoding="utf-8")
    return None


def save_cached_pdf(ticker: str, report_id: int, text: str):
    """Cache extracted PDF text for future runs."""
    path = get_cached_pdf_path(ticker, report_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def fetch_reports_metadata(ticker: str) -> list[dict]:
    """Fetch the bao-cao page and extract analysis reports from __NEXT_DATA__."""
    url = f"https://simplize.vn/co-phieu/{ticker}/bao-cao"
    try:
        resp = SESSION.get(url, timeout=REQUEST_TIMEOUT)
        resp.raise_for_status()
    except Exception as e:
        print(f"  [{ticker}] HTML fetch error: {e}", file=sys.stderr)
        return []

    html = resp.text
    marker = '__NEXT_DATA__" type="application/json">'
    start = html.find(marker)
    if start == -1:
        print(f"  [{ticker}] __NEXT_DATA__ not found", file=sys.stderr)
        return []

    start = html.find(">", start) + 1
    end = html.find("</script>", start)
    try:
        data = json.loads(html[start:end])
    except json.JSONDecodeError as e:
        print(f"  [{ticker}] JSON parse error: {e}", file=sys.stderr)
        return []

    return data.get("props", {}).get("pageProps", {}).get("analysisReports", [])


def download_pdf_text(url: str, max_pages: int = MAX_PDF_PAGES) -> str | None:
    """Download a PDF and extract text from first max_pages pages."""
    try:
        resp = SESSION.get(url, timeout=60)
        resp.raise_for_status()
        if "pdf" not in resp.headers.get("content-type", "").lower():
            return None
    except Exception as e:
        print(f"  PDF download error {url}: {e}", file=sys.stderr)
        return None

    tmp_path = f"/tmp/simplize_pdf_{os.getpid()}_{time.time_ns()}.pdf"
    try:
        with open(tmp_path, "wb") as f:
            f.write(resp.content)
        texts = []
        with pdfplumber.open(tmp_path) as pdf:
            for i, page in enumerate(pdf.pages):
                if i >= max_pages:
                    break
                text = page.extract_text()
                if text:
                    texts.append(text)
        return "\n\n---\n\n".join(texts) if texts else None
    except Exception as e:
        print(f"  PDF parse error {url}: {e}", file=sys.stderr)
        return None
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass


def calc_weighted_target_price(reports: list[dict]) -> int:
    """Calculate recency-weighted average target price. Returns 0 if no valid data."""
    valid = []
    for r in reports:
        tp = r.get("targetPrice")
        date = parse_date(r.get("issueDate", ""))
        if tp and tp > 0 and date:
            days_ago = (TODAY - date).days
            if days_ago > 540:
                continue
            weight = 0.5 ** (days_ago / HALF_LIFE_DAYS)
            valid.append((tp, weight))

    if not valid:
        return 0
    total_w = sum(w for _, w in valid)
    if total_w == 0:
        return 0
    return round(sum(tp * w for tp, w in valid) / total_w)


def process_ticker(ticker: str, force_download: bool = False) -> dict:
    """Process one ticker: fetch metadata, download or load cached PDFs."""
    result = {
        "ticker": ticker,
        "reports": [],
        "target_price": 0,
        "pdf_texts": {},
        "new_downloads": 0,
        "cache_hits": 0,
        "error": None,
    }

    reports = fetch_reports_metadata(ticker)
    if not reports:
        result["error"] = "no reports found"
        return result

    result["reports"] = reports
    result["target_price"] = calc_weighted_target_price(reports)

    collected = 0
    for r in reports:
        if collected >= TOP_N_PDF:
            break
        rid = r["id"]
        pdf_url = r.get("attachedLink", "")
        if not pdf_url or not pdf_url.endswith(".pdf"):
            continue

        # Check cache first
        if not force_download:
            cached = load_cached_pdf(ticker, rid)
            if cached:
                result["pdf_texts"][rid] = cached
                result["cache_hits"] += 1
                collected += 1
                continue

        # Download and cache
        text = download_pdf_text(pdf_url)
        if text:
            save_cached_pdf(ticker, rid, text)
            result["pdf_texts"][rid] = text
            result["new_downloads"] += 1
            collected += 1

    return result


def save_ticker_report(ticker: str, reports: list[dict], pdf_texts: dict, target_price: int):
    """Save a rich markdown report for a ticker."""
    ticker_dir = REPORTS_DIR / ticker
    ticker_dir.mkdir(parents=True, exist_ok=True)

    date_str = TODAY.strftime("%Y-%m-%d")
    md_path = ticker_dir / f"{date_str}_Simplize_bao_cao.md"

    lines = [
        f"# Báo cáo phân tích {ticker}",
        f"*Cập nhật: {date_str} | Nguồn: Simplize.vn*",
        "",
        f"## Tổng hợp giá mục tiêu",
        f"- **Giá mục tiêu trung bình (có trọng số):** {target_price:,} VND" if target_price else "- **Giá mục tiêu:** Không có dữ liệu",
        "",
        "## Danh sách báo cáo phân tích",
        "",
        "| # | Ngày | CTCK | Khuyến nghị | Giá MT | Tiêu đề |",
        "|---|------|------|-------------|--------|---------|",
    ]

    for i, r in enumerate(reports, 1):
        tp = f"{r['targetPrice']:,}" if r.get("targetPrice") else "N/A"
        rec = r.get("recommend", "N/A")
        title = r.get("title", "N/A")[:80]
        date = r.get("issueDate", "N/A")
        source = r.get("source", "N/A")
        lines.append(f"| {i} | {date} | {source} | {rec} | {tp} | {title} |")

    lines.append("")

    for r in reports:
        rid = r["id"]
        if rid in pdf_texts:
            title = r.get("title", "Báo cáo")
            source = r.get("source", "N/A")
            date = r.get("issueDate", "N/A")
            lines.extend([
                f"---",
                f"",
                f"## [{source}] {title}",
                f"*Ngày: {date}*",
                f"",
                "```",
                pdf_texts[rid],
                "```",
                "",
            ])

    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return md_path


def update_manifest(all_results: list[dict]):
    """Update manifest.csv with all report entries."""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    rows = []
    for res in all_results:
        ticker = res["ticker"]
        for r in res["reports"]:
            date = parse_date(r.get("issueDate", ""))
            date_str = date.strftime("%Y-%m-%d") if date else r.get("issueDate", "")
            has_cached = get_cached_pdf_path(ticker, r["id"]).exists()
            rows.append({
                "Ticker": ticker,
                "Report_ID": r["id"],
                "Date": date_str,
                "Source": r.get("source", ""),
                "Report_Title": r.get("title", ""),
                "Target_Price": r.get("targetPrice", ""),
                "Recommend": r.get("recommend", ""),
                "PDF_URL": r.get("attachedLink", ""),
                "PDF_Cached": "Y" if has_cached else "",
            })

    with open(MANIFEST_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["Ticker", "Report_ID", "Date", "Source",
                                                "Report_Title", "Target_Price", "Recommend",
                                                "PDF_URL", "PDF_Cached"])
        writer.writeheader()
        writer.writerows(rows)
    print(f"Manifest updated: {len(rows)} entries for {len(all_results)} tickers")


def update_qualitative_csv(all_results: list[dict]):
    """Update Target_Price column in companies_qualitative.csv."""
    tp_map = {r["ticker"]: r["target_price"] for r in all_results}

    rows = []
    with open(QUAL_CSV, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fieldnames = list(reader.fieldnames)
        if "Target_Price" not in fieldnames:
            fieldnames.append("Target_Price")
        for row in reader:
            ticker = row["Ticker"]
            if ticker in tp_map and tp_map[ticker] > 0:
                row["Target_Price"] = tp_map[ticker]
            rows.append(row)

    with open(QUAL_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    updated = sum(1 for r in all_results if r["target_price"] > 0)
    print(f"CSV updated: {updated}/{len(all_results)} tickers with target prices")


def main():
    force = "--full" in sys.argv

    with open(QUAL_CSV, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        tickers = [r["Ticker"] for r in reader]

    mode = "FULL (re-download all)" if force else "INCREMENTAL (skip cached PDFs)"
    print(f"Mode: {mode}")
    print(f"Processing {len(tickers)} tickers, top {TOP_N_PDF} PDFs each, max {MAX_PDF_PAGES} pages")
    print()

    all_results = []
    done = 0

    def do_ticker(t):
        return process_ticker(t, force_download=force)

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
        futures = {pool.submit(do_ticker, t): t for t in tickers}
        for future in as_completed(futures):
            ticker = futures[future]
            try:
                result = future.result()
                all_results.append(result)
            except Exception as e:
                print(f"  [{ticker}] FAILED: {e}", file=sys.stderr)
                all_results.append({"ticker": ticker, "reports": [], "target_price": 0,
                                    "pdf_texts": {}, "new_downloads": 0, "cache_hits": 0,
                                    "error": str(e)})

            done += 1
            r = all_results[-1]
            n_reports = len(r["reports"])
            n_pdfs = len(r["pdf_texts"])
            tp = r["target_price"]
            new_dl = r["new_downloads"]
            cached = r["cache_hits"]
            status = f"reports={n_reports} pdfs={n_pdfs}(new={new_dl} cached={cached}) TP={tp}"
            if r.get("error"):
                status += f" ERR={r['error']}"
            print(f"  [{done}/{len(tickers)}] {ticker}: {status}")

    print(f"\nSaving reports...")
    for res in all_results:
        if res["reports"]:
            save_ticker_report(res["ticker"], res["reports"], res["pdf_texts"], res["target_price"])

    print("Updating manifest...")
    update_manifest(all_results)

    print("Updating qualitative CSV...")
    update_qualitative_csv(all_results)

    # Summary
    total_reports = sum(1 for r in all_results if r["reports"])
    total_pdfs = sum(1 for r in all_results if r["pdf_texts"])
    total_tp = sum(1 for r in all_results if r["target_price"] > 0)
    total_errors = sum(1 for r in all_results if r.get("error"))
    total_new = sum(r["new_downloads"] for r in all_results)
    total_cached = sum(r["cache_hits"] for r in all_results)

    print(f"\n=== SUMMARY ===")
    print(f"Total tickers:  {len(tickers)}")
    print(f"With reports:   {total_reports}")
    print(f"With PDFs:      {total_pdfs}")
    print(f"  New downloads: {total_new}")
    print(f"  From cache:    {total_cached}")
    print(f"With TP:        {total_tp}")
    print(f"Errors:         {total_errors}")


if __name__ == "__main__":
    main()
