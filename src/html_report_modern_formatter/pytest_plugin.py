import pytest
from html_report_modern_formatter.renderer import render_report

def pytest_addoption(parser):
    parser.addoption("--modern-html", action="store", default="reports/report.html")

def pytest_sessionfinish(session, exitstatus):
    results = []
    for item in session.items:
        outcome = getattr(item._report_sections[-1][2], "outcome", "unknown")
        results.append({
            "name": item.name,
            "status": outcome
        })
    output_path = session.config.getoption("--modern-html")
    render_report(results, output_path)
