from behave.formatter.base import Formatter
from html_report_modern_formatter.renderer import render_report
import datetime
import os

class ModernHTMLFormatter(Formatter):
    def __init__(self, stream, config):
        super().__init__(stream, config)
        self.features = []
        self.current_feature = None
        self.current_scenario = None
        self.current_step = None
        self.start_time = datetime.datetime.now()
        self.stats = {"passed": 0, "failed": 0, "skipped": 0, "error": 0, "total": 0}
        # flag de controle para evitar dupla contabilização
        self._scenario_finalized = True

    def feature(self, feature):
        self.current_feature = {
            "name": feature.name,
            "description": feature.description,
            "scenarios": []
        }
        self.features.append(self.current_feature)

    def scenario(self, scenario):
        # finalize cenário anterior antes de iniciar um novo
        if self.current_scenario and not self._scenario_finalized:
            self.finalize_current_scenario()

        self.current_scenario = {
            "name": scenario.name,
            "steps": [],
            "status": "PASSED",  # default até recebermos resultados reais
            "start_time": datetime.datetime.now(),
            "end_time": None,
            "duration": None,
            "tags": list(getattr(scenario, "tags", []))
        }
        self.current_feature["scenarios"].append(self.current_scenario)
        self._scenario_finalized = False

    def step(self, step):
        step_data = {
            "name": step.name,
            "keyword": step.keyword,
            "status": None,
            "screenshot": getattr(step, "screenshot", None)
        }
        self.current_scenario["steps"].append(step_data)
        self.current_step = step_data

    def result(self, step_result):
        status_name = step_result.status.name.upper()
        self.current_step["status"] = status_name

        # screenshot por step (se o after_step tiver setado)
        if hasattr(step_result, "screenshot"):
            self.current_step["screenshot"] = step_result.screenshot

        # promove status do cenário conforme os resultados dos steps
        if status_name == "FAILED":
            self.current_scenario["status"] = "FAILED"
        elif status_name in ("SKIPPED", "UNDEFINED", "PENDING"):
            # só marca como SKIPPED se ainda não falhou
            if self.current_scenario["status"] != "FAILED":
                self.current_scenario["status"] = "SKIPPED"
        elif status_name == "ERROR":
            # alguns runners podem reportar ERROR em step_result
            self.current_scenario["status"] = "ERROR"

    def finalize_current_scenario(self):
        # completa tempos/duração
        self.current_scenario["end_time"] = datetime.datetime.now()
        self.current_scenario["duration"] = str(
            self.current_scenario["end_time"] - self.current_scenario["start_time"]
        )

        # se o Behave definiu um status final, respeita
        behave_status = getattr(getattr(self, "_behave_current_scenario", None), "status", None)
        # NOTA: alguns formatos não têm acesso direto ao objeto do behave aqui; se tiver, use-o.
        # Como fallback, usamos o status acumulado pelos steps e/ou pela tag:

        # força SKIPPED se tiver tag skip e não houver FAILED
        if "skip" in self.current_scenario.get("tags", []) and self.current_scenario["status"] != "FAILED":
            self.current_scenario["status"] = "SKIPPED"

        status = self.current_scenario["status"]

        # contabiliza
        if status == "FAILED":
            self.stats["failed"] += 1
        elif status == "PASSED":
            self.stats["passed"] += 1
        elif status == "SKIPPED":
            self.stats["skipped"] += 1
        elif status == "ERROR":
            self.stats["error"] += 1
        else:
            # cenários sem steps (ou estados não mapeados) tratamos como SKIPPED
            self.stats["skipped"] += 1

        self.stats["total"] += 1
        self._scenario_finalized = True

    def close(self):
        # finaliza cenário pendente
        if self.current_scenario and not self._scenario_finalized:
            self.finalize_current_scenario()

        end_time = datetime.datetime.now()
        execution_time = str(end_time - self.start_time)
        execution_date = end_time.strftime("%d/%m/%Y %H:%M:%S")

        html = render_report(
            self.features,
            stats=self.stats,
            execution_date=execution_date,
            execution_time=execution_time
        )

        if self.stream:
            self.stream.write(html)
        else:
            os.makedirs("reports", exist_ok=True)
            with open("reports/report.html", "w", encoding="utf-8") as f:
                f.write(html)
