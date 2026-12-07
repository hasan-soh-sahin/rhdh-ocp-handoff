#!/usr/bin/env python3
"""Sablonu RHDH olmadan render eder (basit ${{ values.x }} + schedule if/else), lokal test icin.

Kullanim: python3 scripts/render-local.py <ad> [schedule] [cikti-dizini] [sablon]
  sablon: python-airflow-job (varsayilan) | pyspark-airflow-job
Sonuc: <cikti>/app (uygulama reposu) ve <cikti>/dag (ortak repoya gidecek DAG dosyasi)
"""
import pathlib
import re
import shutil
import sys

name = sys.argv[1] if len(sys.argv) > 1 else "ornek-is"
schedule = sys.argv[2] if len(sys.argv) > 2 else "@daily"
out = pathlib.Path(sys.argv[3] if len(sys.argv) > 3 else f"/tmp/{name}")
template = sys.argv[4] if len(sys.argv) > 4 else "python-airflow-job"
module = name.replace("-", "_")
values = {
    "name": name, "module": module, "dagFile": f"{module}.py", "description": "Lokal test",
    "owner": "group:default/platform-team", "team": "platform-team", "schedule": schedule,
}
src = pathlib.Path(__file__).resolve().parent.parent / template


def render(text: str) -> str:
    text = re.sub(
        r'\{% if values\.schedule == "manual" %\}(.*?)\{% else %\}(.*?)\{% endif %\}',
        lambda m: m.group(1) if schedule == "manual" else m.group(2), text)
    return re.sub(r"\$\{\{ *values\.(\w+) *\}\}", lambda m: values[m.group(1)], text)


shutil.rmtree(out, ignore_errors=True)
for part, dst in (("skeleton", "app"), ("dag", "dag")):
    for f in (src / part).rglob("*"):
        if f.is_file():
            target = out / dst / render(str(f.relative_to(src / part)))
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(render(f.read_text()))
print(out)
