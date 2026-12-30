"""Deploy the tested Git SHA, wait for Render, then verify the environment's health."""
import json
import os
import re
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

API = "https://api.render.com/v1"
FAILED = {"build_failed", "update_failed", "pre_deploy_failed", "canceled", "deactivated"}


def get_required(name):
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(f"Missing {name}; configure the GitHub environment.")
    return value


def api_request(key, path, payload=None):
    req = Request(
        API + path,
        data=json.dumps(payload).encode() if payload is not None else None,
        headers={"Authorization": f"Bearer {key}", "Accept": "application/json", "Content-Type": "application/json"},
    )
    try:
        with urlopen(req, timeout=30) as response:
            return json.load(response)
    except HTTPError as exc:
        # Do not print credentials or sensitive request/response details.
        raise RuntimeError(f"Render API returned HTTP {exc.code}. Check key permissions, service ID, and logs.") from None


def deploy():
    key = get_required("RENDER_API_KEY")
    service_id = get_required("RENDER_SERVICE_ID")
    sha = get_required("GITHUB_SHA")
    url = get_required("RENDER_APP_URL").rstrip("/")
    env = get_required("TARGET_ENV")
    if not re.fullmatch(r"srv-[a-zA-Z0-9_-]+", service_id):
        raise RuntimeError("Invalid Render service ID.")
    if not re.fullmatch(r"[0-9a-f]{40}", sha):
        raise RuntimeError("Expected a full Git commit SHA.")
    if not url.startswith("https://") or env not in {"dev", "stage", "prod"}:
        raise RuntimeError("Expected HTTPS app URL and dev, stage or prod.")
    path = f"/services/{service_id}/deploys"
    started = api_request(key, path, {"commitId": sha})
    deploy_id = started["id"]
    if not re.fullmatch(r"dep-[a-zA-Z0-9_-]+", deploy_id):
        raise RuntimeError("Unexpected deploy ID.")
    print(f"Render deploy {deploy_id} started for {env}: {sha}", flush=True)
    deadline = time.monotonic() + 1200
    while time.monotonic() < deadline:
        current = api_request(key, f"{path}/{deploy_id}")
        status = current["status"]
        print(f"Render status: {status}", flush=True)
        if status == "live":
            if current.get("commit", {}).get("id") != sha:
                raise RuntimeError("Render live deploy does not match the tested commit.")
            break
        if status in FAILED:
            raise RuntimeError(f"Render deployment failed: {status}")
        time.sleep(15)
    else:
        raise RuntimeError("Timed out waiting for Render; inspect its dashboard.")
    for _ in range(15):
        try:
            with urlopen(url + "/health", timeout=30) as response:
                health = json.load(response)
            if health.get("status") == "ok" and health.get("database") == "reachable":
                if health.get("environment") != env:
                    raise RuntimeError("Health endpoint reports the wrong environment. Check URL and APP_ENV.")
                print(f"Deployment verified: {url}/health ({env})")
                return
        except (URLError, ValueError):
            pass
        time.sleep(10)
    raise RuntimeError("Deploy is live but health verification failed.")


if __name__ == "__main__":
    try:
        deploy()
    except (RuntimeError, OSError, KeyError, ValueError) as exc:
        print(f"Deployment failed: {exc}", file=sys.stderr)
        sys.exit(1)
