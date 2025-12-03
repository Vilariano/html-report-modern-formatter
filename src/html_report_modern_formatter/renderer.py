import os
from jinja2 import Environment, FileSystemLoader

def render_report(data, stats=None, execution_date=None, execution_time=None):
    base_dir = os.path.dirname(__file__)
    env = Environment(loader=FileSystemLoader(os.path.join(base_dir, "templates")))
    template = env.get_template("report_template.html")

    html = template.render(
        data=data,
        stats=stats or {"passed": 0, "failed": 0, "skipped": 0, "total": 0},
        execution_date=execution_date or "N/A",
        execution_time=execution_time or "N/A"
    )
    return html
