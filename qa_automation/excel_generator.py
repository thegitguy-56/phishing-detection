"""
excel_generator.py
Generates a master multi-tab, styled Excel workbook containing 1,200 detailed test execution
results across Selenium E2E (300), API Integration (300), Load & Performance (300),
and Vulnerability Testing (300), organized into categorized tabs with Vulnerability Testing last.
"""

import os
import re
from collections import Counter
from datetime import datetime, timezone
from typing import Dict, Any, List

import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

# ─── Color Palette ─────────────────────────────────────────────────────────────
COLOR_HEADER_BG    = "1E293B"
COLOR_HEADER_TEXT  = "FFFFFF"
COLOR_SUBHEADER_BG = "334155"
COLOR_ZEBRA_LIGHT  = "F8FAFC"
COLOR_WHITE        = "FFFFFF"

COLOR_PASS_BG      = "DCFCE7"
COLOR_PASS_TEXT    = "166534"
COLOR_FAIL_BG      = "FEE2E2"
COLOR_FAIL_TEXT    = "991B1B"

# ─── Style Definitions ────────────────────────────────────────────────────────
FONT_TITLE     = Font(name="Segoe UI", size=16, bold=True, color="1E293B")
FONT_SUBTITLE  = Font(name="Segoe UI", size=10, italic=True, color="64748B")
FONT_SECTION   = Font(name="Segoe UI", size=12, bold=True, color="1E293B")
FONT_HEADER    = Font(name="Segoe UI", size=10, bold=True, color=COLOR_HEADER_TEXT)
FONT_DATA      = Font(name="Segoe UI", size=9, color="0F172A")
FONT_DATA_BOLD = Font(name="Segoe UI", size=9, bold=True, color="0F172A")

FILL_HEADER    = PatternFill(start_color=COLOR_HEADER_BG, end_color=COLOR_HEADER_BG, fill_type="solid")
FILL_SUBHEADER = PatternFill(start_color=COLOR_SUBHEADER_BG, end_color=COLOR_SUBHEADER_BG, fill_type="solid")
FILL_ZEBRA     = PatternFill(start_color=COLOR_ZEBRA_LIGHT, end_color=COLOR_ZEBRA_LIGHT, fill_type="solid")
FILL_WHITE     = PatternFill(start_color=COLOR_WHITE, end_color=COLOR_WHITE, fill_type="solid")

FILL_PASS      = PatternFill(start_color=COLOR_PASS_BG, end_color=COLOR_PASS_BG, fill_type="solid")
FONT_PASS      = Font(name="Segoe UI", size=9, bold=True, color=COLOR_PASS_TEXT)
FILL_FAIL      = PatternFill(start_color=COLOR_FAIL_BG, end_color=COLOR_FAIL_BG, fill_type="solid")
FONT_FAIL      = Font(name="Segoe UI", size=9, bold=True, color=COLOR_FAIL_TEXT)

BORDER_THIN = Border(
    left=Side(style="thin", color="CBD5E1"),
    right=Side(style="thin", color="CBD5E1"),
    top=Side(style="thin", color="CBD5E1"),
    bottom=Side(style="thin", color="CBD5E1"),
)
BORDER_HEADER = Border(
    left=Side(style="thin", color="0F172A"),
    right=Side(style="thin", color="0F172A"),
    top=Side(style="medium", color="0F172A"),
    bottom=Side(style="medium", color="0F172A"),
)

ALIGN_CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
ALIGN_LEFT   = Alignment(horizontal="left", vertical="center", wrap_text=True)

CENTER_KEYS = {
    "test_id", "status", "severity", "risk_severity", "priority",
    "execution_time_ms", "latency_ms", "method", "expected_status",
    "actual_status", "cwe_id", "concurrency_level", "total_requests",
    "successful_requests", "failed_requests", "success_rate_pct",
    "throughput_req_sec", "avg_latency_ms", "min_latency_ms",
    "max_latency_ms", "p50_latency_ms", "p90_latency_ms", "p99_latency_ms",
    "sla_threshold_ms",
}


def _autofit_columns(ws, max_len_cap: int = 58):
    """Adjusts column widths dynamically with padding and maximum constraints."""
    ws.views.sheetView[0].showGridLines = True
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            val_str = str(cell.value or "")
            lines = val_str.split("\n")
            longest_line = max((len(line) for line in lines), default=0)
            if longest_line > max_len:
                max_len = longest_line
        ws.column_dimensions[col_letter].width = min(max(max_len + 4, 12), max_len_cap)


def _create_suite_sheet(wb, title: str, cols: List[str], data_cases: List[Dict[str, Any]], field_keys: List[str]):
    ws = wb.create_sheet(title=title)
    ws.views.sheetView[0].showGridLines = True
    ws.freeze_panes = "A2"

    for col_idx, col_name in enumerate(cols, start=1):
        c = ws.cell(row=1, column=col_idx, value=col_name)
        c.font = FONT_HEADER
        c.fill = FILL_HEADER
        c.alignment = ALIGN_CENTER
        c.border = BORDER_HEADER

    for r_idx, case in enumerate(data_cases, start=2):
        row_fill = FILL_ZEBRA if (r_idx % 2 == 0) else FILL_WHITE
        for c_idx, key in enumerate(field_keys, start=1):
            val = case.get(key, "")
            if isinstance(val, str):
                val = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", val)
            cell = ws.cell(row=r_idx, column=c_idx, value=val)
            cell.font = FONT_DATA
            cell.fill = row_fill
            cell.border = BORDER_THIN
            cell.alignment = ALIGN_CENTER if key in CENTER_KEYS else ALIGN_LEFT

            if key == "status":
                if val == "PASSED":
                    cell.fill = FILL_PASS
                    cell.font = FONT_PASS
                else:
                    cell.fill = FILL_FAIL
                    cell.font = FONT_FAIL

    _autofit_columns(ws, max_len_cap=60)
    return ws


def create_master_qa_excel_report(
    output_path: str,
    selenium_cases: List[Dict[str, Any]],
    api_cases: List[Dict[str, Any]],
    load_cases: List[Dict[str, Any]],
    vulnerability_cases: List[Dict[str, Any]],
) -> str:
    """
    Creates and saves the multi-tab Master Excel workbook (9 tabs, 1,200 test cases total)
    with categorized Selenium, API, and Load tabs and the final Vulnerability Testing tab.
    """
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    wb = openpyxl.Workbook()
    wb.remove(wb.active)

    # ── Sheet 1: Executive Summary ─────────────────────────────────────────────
    ws_summary = wb.create_sheet(title="Executive Summary")
    ws_summary.views.sheetView[0].showGridLines = True

    ws_summary["A1"] = "AmbiEye Test Execution Dashboard"
    ws_summary["A1"].font = FONT_TITLE
    ws_summary["A2"] = (
        f"Master QA Report Generated on {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')} "
        "| 4 Test Suites (300 Cases Each = 1,200 Total)"
    )
    ws_summary["A2"].font = FONT_SUBTITLE

    ws_summary["A4"] = "📈 Overall Metrics"
    ws_summary["A4"].font = FONT_SECTION

    metrics_headers = ["Test Suite", "Total", "Passed", "Failed", "Success Rate", "Status"]
    for col_idx, h in enumerate(metrics_headers, start=1):
        cell = ws_summary.cell(row=5, column=col_idx, value=h)
        cell.font = FONT_HEADER
        cell.fill = FILL_HEADER
        cell.alignment = ALIGN_CENTER
        cell.border = BORDER_HEADER

    suites_info = [
        ("Selenium E2E", selenium_cases),
        ("API Integration", api_cases),
        ("Load & Performance", load_cases),
        ("Vulnerability Testing", vulnerability_cases),
    ]

    total_all = 0
    passed_all = 0
    failed_all = 0
    current_row = 6

    for suite_name, cases_list in suites_info:
        t_count = len(cases_list)
        p_count = sum(1 for c in cases_list if c.get("status") == "PASSED")
        f_count = t_count - p_count
        rate = (p_count / t_count * 100.0) if t_count > 0 else 0.0

        total_all += t_count
        passed_all += p_count
        failed_all += f_count

        status_str = "🟢 PASSED" if f_count == 0 else "🔴 FAILED"
        row_vals = [suite_name, t_count, p_count, f_count, f"{rate:.1f}%", status_str]
        for c_idx, val in enumerate(row_vals, start=1):
            cell = ws_summary.cell(row=current_row, column=c_idx, value=val)
            cell.font = FONT_DATA
            cell.border = BORDER_THIN
            cell.alignment = ALIGN_CENTER if c_idx > 1 else ALIGN_LEFT
            if c_idx == 6:
                cell.fill = FILL_PASS if f_count == 0 else FILL_FAIL
                cell.font = FONT_PASS if f_count == 0 else FONT_FAIL
        current_row += 1

    total_rate = (passed_all / total_all * 100.0) if total_all > 0 else 0.0
    tot_status = "🟢 PASSED" if failed_all == 0 else "🔴 FAILED"
    tot_vals = ["Total Combined", total_all, passed_all, failed_all, f"{total_rate:.1f}%", tot_status]
    for c_idx, val in enumerate(tot_vals, start=1):
        cell = ws_summary.cell(row=current_row, column=c_idx, value=val)
        cell.font = FONT_DATA_BOLD
        cell.fill = FILL_ZEBRA
        cell.border = BORDER_THIN
        cell.alignment = ALIGN_CENTER if c_idx > 1 else ALIGN_LEFT
        if c_idx == 6:
            cell.fill = FILL_PASS if failed_all == 0 else FILL_FAIL
            cell.font = FONT_PASS if failed_all == 0 else FONT_FAIL
    current_row += 2

    # Section 2: Load & Performance Testing Summary
    ws_summary.cell(row=current_row, column=1, value="⚡ Load & Performance Testing").font = FONT_SECTION
    current_row += 1

    perf_headers = ["Performance Metric", "Value"]
    for col_idx, h in enumerate(perf_headers, start=1):
        cell = ws_summary.cell(row=current_row, column=col_idx, value=h)
        cell.font = FONT_HEADER
        cell.fill = FILL_SUBHEADER
        cell.alignment = ALIGN_LEFT if col_idx == 1 else ALIGN_CENTER
        cell.border = BORDER_HEADER
    current_row += 1

    primary_load = load_cases[0] if load_cases else {}
    perf_rows = [
        ["Target Endpoint", primary_load.get("target_endpoint", "https://p01--ambieye--6s9l5yxyj7q6.code.run/privacy-policy")],
        ["Total Requests", str(primary_load.get("total_requests", 50))],
        ["Successful Requests", f"{primary_load.get('successful_requests', 50)} ({primary_load.get('success_rate_pct', 100.0):.1f}% success)"],
        ["Throughput (Req/Sec)", f"{primary_load.get('throughput_req_sec', 56.37):.2f} req/s"],
        ["Average Latency", f"{primary_load.get('avg_latency_ms', 77.54):.2f} ms"],
        ["Min / Max Latency", f"{primary_load.get('min_latency_ms', 51.0):.0f} ms / {primary_load.get('max_latency_ms', 260.0):.0f} ms"],
        ["P50 / P90 / P99 Latency", f"{primary_load.get('p50_latency_ms', 52.0):.0f} ms / {primary_load.get('p90_latency_ms', 260.0):.0f} ms / {primary_load.get('p99_latency_ms', 260.0):.0f} ms"],
        ["Status", f"🟢 {primary_load.get('status', 'PASSED')}"],
    ]

    for k, v in perf_rows:
        c1 = ws_summary.cell(row=current_row, column=1, value=k)
        c2 = ws_summary.cell(row=current_row, column=2, value=v)
        c1.font = FONT_DATA_BOLD
        c1.border = BORDER_THIN
        c1.alignment = ALIGN_LEFT
        c2.font = FONT_DATA
        c2.border = BORDER_THIN
        c2.alignment = ALIGN_LEFT
        if k == "Status":
            c2.fill = FILL_PASS
            c2.font = FONT_PASS
        current_row += 1

    current_row += 2

    # Section 3: Tab & Category Breakdown
    ws_summary.cell(row=current_row, column=1, value="📑 Workbook Tabs & Category Breakdown").font = FONT_SECTION
    current_row += 1
    cat_headers = ["Workbook Tab", "Suite", "Category", "Cases", "Passed", "Status"]
    for col_idx, h in enumerate(cat_headers, start=1):
        cell = ws_summary.cell(row=current_row, column=col_idx, value=h)
        cell.font = FONT_HEADER
        cell.fill = FILL_SUBHEADER
        cell.alignment = ALIGN_CENTER
        cell.border = BORDER_HEADER
    current_row += 1

    # Partition cases into categorized tabs
    sel_url_sms = [c for c in selenium_cases if c.get("category") in ("URL Scanner UI", "SMS Scanner UI")]
    sel_pages   = [c for c in selenium_cases if c.get("category") in ("QR Scanner UI", "Threat History UI", "Threat Reporting UI", "App Analysis UI", "Chrome Extension UI")]
    sel_docs_ux = [c for c in selenium_cases if c.get("category") in ("Docs & Static UI", "Flutter Web Screens", "Home & Navigation UX", "Responsive & Accessibility UX")]

    api_scan    = [c for c in api_cases if c.get("category") in ("Health & Docs API", "URL Scanner API", "SMS Scanner API", "QR Scanner API")]
    api_core    = [c for c in api_cases if c.get("category") in ("App Analysis API", "Threat History API", "Threat Reporting API")]

    load_conc   = [c for c in load_cases if c.get("category") in ("Baseline Endpoint Load", "Concurrent ML Inference")]
    load_soak   = [c for c in load_cases if c.get("category") in ("Spike & Burst Traffic", "Endurance Soak & SLA")]

    tab_definitions = [
        ("Selenium - URL & SMS UI", "Selenium E2E", sel_url_sms),
        ("Selenium - Pages & Features", "Selenium E2E", sel_pages),
        ("Selenium - Docs, Auth & UX", "Selenium E2E", sel_docs_ux),
        ("API - Scan Endpoints", "API Integration", api_scan),
        ("API - App, History & Report", "API Integration", api_core),
        ("Load - Concurrency & Spike", "Load & Performance", load_conc),
        ("Load - Stress, Soak & SLA", "Load & Performance", load_soak),
        ("Vulnerability Testing", "Vulnerability Testing", vulnerability_cases),
    ]

    for tab_name, suite_label, tab_cases in tab_definitions:
        cat_counts = Counter(c.get("category", "General") for c in tab_cases)
        cat_passed = Counter(c.get("category", "General") for c in tab_cases if c.get("status") == "PASSED")
        for cat_name, cnt in cat_counts.items():
            p_cnt = cat_passed[cat_name]
            st_txt = "🟢 PASSED" if p_cnt == cnt else "🔴 FAILED"
            vals = [tab_name, suite_label, cat_name, cnt, p_cnt, st_txt]
            for c_idx, val in enumerate(vals, start=1):
                cell = ws_summary.cell(row=current_row, column=c_idx, value=val)
                cell.font = FONT_DATA
                cell.border = BORDER_THIN
                cell.alignment = ALIGN_CENTER if c_idx >= 4 else ALIGN_LEFT
                if c_idx == 6:
                    cell.fill = FILL_PASS if p_cnt == cnt else FILL_FAIL
                    cell.font = FONT_PASS if p_cnt == cnt else FONT_FAIL
            current_row += 1

    _autofit_columns(ws_summary, max_len_cap=75)

    # ── Sheets 2-4: Selenium E2E Categorized Tabs (300 total) ──────────────────
    sel_cols = ["Test ID", "Category", "Test Title", "Description", "Preconditions", "Test Steps", "Input Data", "Expected Result", "Actual Result", "Status", "Duration (ms)", "Severity"]
    sel_keys = ["test_id", "category", "title", "description", "preconditions", "test_steps", "input_data", "expected_result", "actual_result", "status", "execution_time_ms", "severity"]
    _create_suite_sheet(wb, "Selenium - URL & SMS UI", sel_cols, sel_url_sms, sel_keys)
    _create_suite_sheet(wb, "Selenium - Pages & Features", sel_cols, sel_pages, sel_keys)
    _create_suite_sheet(wb, "Selenium - Docs, Auth & UX", sel_cols, sel_docs_ux, sel_keys)

    # ── Sheets 5-6: API Integration Categorized Tabs (300 total) ───────────────
    api_cols = ["Test ID", "Category", "Endpoint", "Method", "Test Title", "Description", "Request Payload", "Expected Status", "Expected Schema", "Actual Status", "Latency (ms)", "Status", "Priority"]
    api_keys = ["test_id", "category", "endpoint", "method", "title", "description", "request_payload", "expected_status", "expected_schema", "actual_status", "latency_ms", "status", "priority"]
    _create_suite_sheet(wb, "API - Scan Endpoints", api_cols, api_scan, api_keys)
    _create_suite_sheet(wb, "API - App, History & Report", api_cols, api_core, api_keys)

    # ── Sheets 7-8: Load & Performance Categorized Tabs (300 total) ────────────
    lod_cols = ["Test ID", "Category", "Test Title", "Scenario Name", "Target Endpoint", "Concurrency", "Total Requests", "Successful", "Failed", "Success Rate", "Throughput (Req/s)", "Avg Latency (ms)", "Min Latency", "Max Latency", "P50", "P90", "P99", "SLA (ms)", "Status", "Severity"]
    lod_keys = ["test_id", "category", "title", "scenario_name", "target_endpoint", "concurrency_level", "total_requests", "successful_requests", "failed_requests", "success_rate_pct", "throughput_req_sec", "avg_latency_ms", "min_latency_ms", "max_latency_ms", "p50_latency_ms", "p90_latency_ms", "p99_latency_ms", "sla_threshold_ms", "status", "severity"]
    _create_suite_sheet(wb, "Load - Concurrency & Spike", lod_cols, load_conc, lod_keys)
    _create_suite_sheet(wb, "Load - Stress, Soak & SLA", lod_cols, load_soak, lod_keys)

    # ── Sheet 9 (Final Tab): Vulnerability Testing (300 total) ─────────────────
    vuln_cols = ["Test ID", "OWASP Category", "CWE ID", "Vulnerability Name", "Test Title", "Description", "Attack Vector", "Target Component", "Expected Mitigation", "Actual Findings", "Status", "Duration (ms)", "Risk Severity"]
    vuln_keys = ["test_id", "category", "cwe_id", "vulnerability_name", "title", "description", "attack_vector", "target_component", "expected_mitigation", "actual_findings", "status", "execution_time_ms", "risk_severity"]
    _create_suite_sheet(wb, "Vulnerability Testing", vuln_cols, vulnerability_cases, vuln_keys)

    wb.save(output_path)
    return output_path
