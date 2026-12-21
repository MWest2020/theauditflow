"""Manifest check (demo-runtime spec): digest-pinned images, no Secret data, runAsNonRoot."""

import re
import sys
from pathlib import Path

import yaml

root = Path(__file__).resolve().parent.parent
errors: list[str] = []
DIGEST = re.compile(r"^[\w./-]+(:[\w.-]+)?@sha256:[0-9a-f]{64}$")
PLACEHOLDER = re.compile(r"^[\w./-]+:placeholder$")

for path in sorted((root / "deploy").rglob("*.yaml")):
    for doc in yaml.safe_load_all(path.read_text(encoding="utf-8")):
        if not isinstance(doc, dict):
            continue
        rel = path.relative_to(root)
        kind = doc.get("kind")
        if kind == "Secret" and (doc.get("data") or doc.get("stringData")):
            errors.append(f"{rel}: Secret with data")
        if kind in {"Deployment", "Job", "CronJob", "StatefulSet"}:
            spec = doc["spec"]
            pod = spec["jobTemplate"]["spec"]["template"]["spec"] if kind == "CronJob" else spec["template"]["spec"]
            if not (pod.get("securityContext") or {}).get("runAsNonRoot"):
                errors.append(f"{rel}: {kind} without runAsNonRoot")
            for c in pod.get("containers", []) + pod.get("initContainers", []):
                image = c.get("image", "")
                # deploy/base may carry a placeholder that kustomize `images:` replaces by a digest.
                if not DIGEST.match(image) and not (PLACEHOLDER.match(image) and "base" in rel.parts):
                    errors.append(f"{rel}: image not pinned by digest: {image}")
                sc = c.get("securityContext") or {}
                if not sc.get("readOnlyRootFilesystem"):
                    errors.append(f"{rel}: container {c.get('name')} without readOnlyRootFilesystem")
        if kind == "Kustomization":
            for img in doc.get("images", []):
                if "digest" not in img:
                    errors.append(f"{rel}: kustomize image {img.get('name')} without digest")

if errors:
    sys.exit("\n".join(errors))
print("manifests: ok")
