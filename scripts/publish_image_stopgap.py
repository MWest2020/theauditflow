"""Stopgap image publisher, until the image job runs in CI (deploy/ci/verify.yml, waiting on the owner).

Builds the same final image as the Dockerfile without a container runtime: the official
python:3.12-slim base plus one layer with the app's dependencies (installed for linux/amd64 into
/app/lib), the norm packs, the sample set and the built web page. Pushes it to
ghcr.io/mwest2020/theauditflow:sha-<commit> with the `gh` login (needs write:packages) and prints
the digest-pinned reference. Run from a clean checkout of main:

    uv run python scripts/publish_image_stopgap.py
"""

from __future__ import annotations

import gzip
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path
from typing import Any

import httpx

ROOT = Path(__file__).resolve().parent.parent
TARGET = "mwest2020/theauditflow"
HUB = "https://registry-1.docker.io/v2/library/python"
DOCKER_MANIFEST = "application/vnd.docker.distribution.manifest.v2+json"
ACCEPT_INDEX = "application/vnd.docker.distribution.manifest.list.v2+json,application/vnd.oci.image.index.v1+json"
ACCEPT_MANIFEST = f"{DOCKER_MANIFEST},application/vnd.oci.image.manifest.v1+json"
LAYER = "application/vnd.docker.image.rootfs.diff.tar.gzip"
ENV = {
    "PATH": "/usr/local/bin:/usr/local/sbin:/usr/sbin:/usr/bin:/sbin:/bin",
    "PYTHONPATH": "/app/lib",
    "PYTHONDONTWRITEBYTECODE": "1",
    "PYTHONUNBUFFERED": "1",
    "THEAUDITFLOW_IMAGE": "1",
    "NORMPACK_DIR": "/app/normpacks",
    "LLM_MODELS_FILE": "/app/models/profiles.yaml",
    "SAMPLE_DIR": "/app/eval/demo",
    "WEB_DIR": "/app/web/dist",
    "SITE_DIR": "/app/site",
    "HOME": "/tmp",
}


def run(*cmd: str, cwd: Path = ROOT) -> str:
    return subprocess.run(cmd, cwd=cwd, check=True, capture_output=True, text=True).stdout


def stage(tmp: Path) -> Path:
    lib = tmp / "lib"
    req = tmp / "requirements.txt"
    req.write_text(run("uv", "export", "--frozen", "--no-dev", "--no-hashes", "--no-emit-project", "-q"))
    common = ["--target", str(lib), "--python-platform", "x86_64-manylinux_2_28", "--python-version", "3.12", "-q"]
    run("uv", "pip", "install", *common, "-r", str(req))
    run("uv", "pip", "install", *common, "--no-deps", ".")
    shutil.rmtree(lib / "bin", ignore_errors=True)
    run("npm", "ci", "--no-audit", "--no-fund", "--silent", cwd=ROOT / "web")
    run("npm", "run", "--silent", "build", cwd=ROOT / "web")
    return lib


def app_layer(lib: Path) -> bytes:
    raw = io.BytesIO()

    def add(tf: tarfile.TarFile, src: Path, arc: str) -> None:
        info = tf.gettarinfo(str(src), arc)
        info.uid = info.gid = 0
        info.uname = info.gname = "root"
        info.mtime = 0
        if src.is_dir():
            info.mode = 0o755
            tf.addfile(info)
            for child in sorted(src.iterdir()):
                add(tf, child, f"{arc}/{child.name}")
        else:
            info.mode = 0o755 if os.access(src, os.X_OK) else 0o644
            with src.open("rb") as fh:
                tf.addfile(info, fh)

    with tarfile.open(fileobj=raw, mode="w", format=tarfile.PAX_FORMAT) as tf:
        for d in ("app", "app/eval", "app/eval/demo", "app/eval/demo/documents", "app/web"):
            info = tarfile.TarInfo(d)
            info.type, info.mode, info.mtime = tarfile.DIRTYPE, 0o755, 0
            tf.addfile(info)
        add(tf, lib, "app/lib")
        add(tf, ROOT / "normpacks", "app/normpacks")
        add(tf, ROOT / "models", "app/models")
        add(tf, ROOT / "eval/demo/documents/text", "app/eval/demo/documents/text")
        add(tf, ROOT / "eval/demo/sample.yaml", "app/eval/demo/sample.yaml")
        add(tf, ROOT / "eval/demo/expected.yaml", "app/eval/demo/expected.yaml")
        add(tf, ROOT / "eval/demo/documents/files", "app/eval/demo/documents/files")
        add(tf, ROOT / "web/dist", "app/web/dist")
        add(tf, ROOT / "site", "app/site")
        add(tf, ROOT / "LICENSE", "app/LICENSE")
    return raw.getvalue()


def digest(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def main() -> int:
    if run("git", "status", "--porcelain").strip():
        sys.exit("working tree not clean; publish only committed code")
    commit = run("git", "rev-parse", "HEAD").strip()
    tag = f"sha-{commit[:7]}"
    c = httpx.Client(timeout=300, follow_redirects=True)

    hub_token = c.get(
        "https://auth.docker.io/token",
        params={"service": "registry.docker.io", "scope": "repository:library/python:pull"},
    ).json()["token"]
    hub = {"Authorization": f"Bearer {hub_token}"}
    index = c.get(f"{HUB}/manifests/3.12-slim", headers={**hub, "Accept": ACCEPT_INDEX})
    index.raise_for_status()
    base_digest = index.headers["docker-content-digest"]
    amd64 = next(
        m["digest"]
        for m in index.json()["manifests"]
        if m["platform"]["architecture"] == "amd64" and m["platform"]["os"] == "linux"
    )
    base: dict[str, Any] = c.get(f"{HUB}/manifests/{amd64}", headers={**hub, "Accept": ACCEPT_MANIFEST}).json()
    config: dict[str, Any] = json.loads(c.get(f"{HUB}/blobs/{base['config']['digest']}", headers=hub).content)

    with tempfile.TemporaryDirectory() as tmp:
        raw = app_layer(stage(Path(tmp)))
    layer = gzip.compress(raw, mtime=0)

    cfg = config["config"]
    env = [e for e in cfg.get("Env", []) if e.split("=", 1)[0] not in ENV]
    cfg.update(
        {
            "Env": env + [f"{k}={v}" for k, v in ENV.items()],
            "User": "10001:10001",
            "WorkingDir": "/app",
            "Entrypoint": ["python", "-m", "theauditflow.cli"],
            "Cmd": ["api"],
            "ExposedPorts": {"8000/tcp": {}},
            "Labels": {
                "org.opencontainers.image.source": "https://github.com/MWest2020/theauditflow",
                "org.opencontainers.image.revision": commit,
                "org.opencontainers.image.licenses": "EUPL-1.2",
                "org.opencontainers.image.base.digest": base_digest,
            },
        }
    )
    config["rootfs"]["diff_ids"].append(digest(raw))
    config.setdefault("history", []).append({"created": "1970-01-01T00:00:00Z", "created_by": "app layer"})
    config["created"] = "1970-01-01T00:00:00Z"
    config_bytes = json.dumps(config, separators=(",", ":")).encode()

    gh_token = run("gh", "auth", "token").strip()
    ghcr_token = c.get(
        "https://ghcr.io/token",
        params={"scope": f"repository:{TARGET}:pull,push", "service": "ghcr.io"},
        auth=("MWest2020", gh_token),
    ).json()["token"]
    ghcr = {"Authorization": f"Bearer {ghcr_token}"}
    repo = f"https://ghcr.io/v2/{TARGET}"

    def push(d: str, data: bytes) -> None:
        if c.head(f"{repo}/blobs/{d}", headers=ghcr).status_code == 200:
            return
        r = c.post(f"{repo}/blobs/uploads/", headers=ghcr)
        r.raise_for_status()
        loc = r.headers["location"]
        loc = loc if loc.startswith("http") else f"https://ghcr.io{loc}"
        c.put(
            loc, params={"digest": d}, content=data, headers={**ghcr, "Content-Type": "application/octet-stream"}
        ).raise_for_status()

    for blob in base["layers"]:
        if c.head(f"{repo}/blobs/{blob['digest']}", headers=ghcr).status_code != 200:
            push(blob["digest"], c.get(f"{HUB}/blobs/{blob['digest']}", headers=hub).content)
    push(digest(layer), layer)
    push(digest(config_bytes), config_bytes)
    manifest = {
        "schemaVersion": 2,
        "mediaType": DOCKER_MANIFEST,
        "config": {
            "mediaType": "application/vnd.docker.container.image.v1+json",
            "size": len(config_bytes),
            "digest": digest(config_bytes),
        },
        "layers": [{"mediaType": LAYER, "size": b["size"], "digest": b["digest"]} for b in base["layers"]]
        + [{"mediaType": LAYER, "size": len(layer), "digest": digest(layer)}],
    }
    body = json.dumps(manifest, separators=(",", ":")).encode()
    c.put(f"{repo}/manifests/{tag}", content=body, headers={**ghcr, "Content-Type": DOCKER_MANIFEST}).raise_for_status()
    print(f"image: ghcr.io/{TARGET}:{tag}@{digest(body)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
