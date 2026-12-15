"""Summarize GitHub Actions jobs pages from JSON Lines on stdin."""

import json
import sys
from collections import Counter
from datetime import datetime


def seconds(record):
    if not record.get("started_at") or not record.get("completed_at"):
        return None
    start, end = (
        datetime.fromisoformat(record[key].replace("Z", "+00:00"))
        for key in ("started_at", "completed_at")
    )
    return (end - start).total_seconds()


jobs = {}
for line in sys.stdin:
    for job in json.loads(line)["jobs"]:
        jobs[job["id"]] = job
if not jobs:
    sys.exit("没有可分析的 Job，请检查运行 ID 和输入页。")

totals = {key: Counter() for key in ("workflow", "job", "step", "outcome")}
missing = []
missing_step_lists = []
missing_steps = 0
for job_id, job in jobs.items():
    duration = seconds(job)
    if duration is None:
        missing.append(job_id)
        continue
    workflow = job.get("workflow_name") or f"run {job['run_id']}"
    name = f"{workflow} / {job['name']}"
    totals["workflow"][workflow] += duration
    totals["job"][name] += duration
    totals["outcome"][job["conclusion"]] += duration
    steps = job.get("steps")
    if steps is None:
        missing_step_lists.append(job_id)
        continue
    for step in steps:
        elapsed = seconds(step)
        if elapsed is None:
            missing_steps += 1
        else:
            totals["step"][f"{name} / {step['name']}"] += elapsed

print(json.dumps({
    "jobs": len(jobs),
    "excluded_job_ids": missing,
    "timed_job_ids_without_steps_field": missing_step_lists,
    "steps_without_time_in_timed_jobs": missing_steps,
    "job_seconds": sum(totals["job"].values()),
    "seconds_by": {key: dict(values.most_common()) for key, values in totals.items()},
}, ensure_ascii=False, indent=2))
