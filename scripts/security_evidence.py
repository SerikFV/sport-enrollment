"""Summarize redacted scanner artifacts, failing when a report is missing."""
import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path

folder = Path(sys.argv[1])
trivy = json.loads((folder / "trivy.json").read_text())
gitleaks = json.loads((folder / "gitleaks.json").read_text())
findings = [v for result in trivy.get("Results", []) for v in result.get("Vulnerabilities", [])]
rows = []
for tool, version, scope, count in [
    ("Trivy", "0.69.3", "tracked dependency manifests; HIGH,CRITICAL", len(findings)),
    ("Gitleaks", "8.28.0", "full Git history; redacted", len(gitleaks)),
]:
    rows.append({"tool": tool, "version": version, "date": datetime.now(UTC).isoformat(),
                 "commit_sha": os.environ["SCAN_SHA"], "scope": scope, "finding_count": count,
                 "severity": "HIGH/CRITICAL" if tool == "Trivy" else "secret",
                 "result": "pass" if count == 0 else "fail", "workflow_run_url": os.environ["SCAN_RUN_URL"]})
(folder / "security-scans.json").write_text(json.dumps(rows, indent=2) + "\n")
print("SECURITY_EVIDENCE=" + json.dumps(rows))
if findings or gitleaks:
    sys.exit("Security findings require remediation")
