"""Homework 1: Captain Pip Marlow, 10 images from one Sana Endpoint run.

Creates a preemptible L40S Sana Endpoint with the Nebius CLI, measures startup
(create -> RUNNING) and readiness (RUNNING -> /v1/models answers), generates 10
images, and ALWAYS deletes the Endpoint at the end, even on failure.

Needs only the Python standard library and the `nebius` CLI (logged in).

    python hw1_run.py            # run, write output/ and metrics.json
    python hw1_run.py --cost     # print cost numbers from output/metrics.json
"""
from __future__ import annotations

import base64
import hashlib
import json
import secrets
import statistics
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

OUT = Path(__file__).with_name("output")
IMAGE = "cr.eu-north1.nebius.cloud/e00gw2b7v3pxetvpy7/sana-serve:660347b"
MODEL = "Efficient-Large-Model/Sana_1600M_1024px_diffusers"
PRICE_PER_HOUR = 0.75  # preemptible L40S, eu-north1, as listed by the course on 2026-11-16

CHARACTER = (
    "Captain Pip Marlow, a cheerful 14-year-old sea captain with a freckled face, "
    "messy copper hair, a patched red bandana, and an oversized navy captain's coat "
    "with brass buttons and rolled-up sleeves, accompanied by a small orange tabby cat "
    "in a tiny sailor scarf, vibrant anime illustration style, clean line art, soft cel shading"
)
SCENES = [
    "standing proudly at the bow of a tiny wooden sailboat, pointing at the horizon at sunrise",
    "steering the ship's wheel through a wild storm, waves crashing, rain and lightning",
    "studying a large treasure map by lantern light in a cozy cabin, the cat sleeping on the map",
    "shouting 'Land ho!' from the crow's nest, seagulls circling, bright blue sky",
    "hosting a feast on deck with a giant fish on a grill, laughing with mouth full",
    "wading onto a tropical island beach with turquoise water, palm trees and a half-buried treasure chest",
    "sword-fighting a giant friendly crab with a wooden practice sword, comedic action pose",
    "sitting on the railing at night under a starry sky and full moon, the cat curled in their lap",
    "bargaining at a colorful harbor market, stalls of fruit and lanterns, busy crowd",
    "raising a homemade flag showing a cat paw over crossed oars, the sail full of wind",
]
SEEDS = list(range(101, 111))
# The settings the recorded run used (the course's Sana defaults).
GEN_PARAMS = {"size": "512x512", "num_inference_steps": 20, "guidance_scale": 4.5,
              "negative_prompt": ""}


def cli(*args: str) -> str:
    res = subprocess.run(["nebius", *args], capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"nebius {' '.join(args[:3])} failed: {res.stderr.strip()[:500]}")
    return res.stdout


def find_url(obj) -> str | None:
    if isinstance(obj, str):
        return obj if obj.startswith("https://") else None
    if isinstance(obj, dict):
        obj = list(obj.values())
    if isinstance(obj, list):
        for v in obj:
            if (u := find_url(v)):
                return u
    return None


def http(base: str, token: str, route: str, body: dict | None = None, timeout: float = 30):
    headers = {"Authorization": f"Bearer {token}"}
    if body is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(
        base.rstrip("/") + route, headers=headers,
        data=None if body is None else json.dumps(body).encode(),
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.load(resp)


def wait_ready(base: str, token: str, deadline_s: float = 1800) -> None:
    """RUNNING only means the container is up; poll /v1/models until the model answers."""
    deadline = time.monotonic() + deadline_s
    while time.monotonic() < deadline:
        try:
            data = http(base, token, "/v1/models")
            if isinstance(data, dict) and data.get("data"):
                return
        except urllib.error.HTTPError as exc:
            if exc.code not in (429, 502, 503, 504):
                raise
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
            pass
        time.sleep(2)
    raise TimeoutError("Model never became ready")


def generate(base: str, token: str, prompt: str, seed: int, out: Path) -> float:
    body = {"model": MODEL, "prompt": prompt, "n": 1, "response_format": "b64_json",
            "seed": seed, **GEN_PARAMS}
    start = time.perf_counter()
    payload = http(base, token, "/v1/images/generations", body, timeout=300)
    elapsed = time.perf_counter() - start
    png = base64.b64decode(payload["data"][0]["b64_json"], validate=True)
    if not png.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("Expected a PNG response")
    out.write_bytes(png)
    print(f"Generated {out.name} in {elapsed:.1f} s", flush=True)
    return elapsed


def cost(m: dict, price_per_hour: float = PRICE_PER_HOUR, counts=(1, 10, 100, 1000)) -> dict:
    """Fixed cost F (startup + load) and variable cost c (median generation), per lesson 05."""
    rate = price_per_hour / 3600
    c = rate * statistics.median(m["latency_s"])
    f = rate * (m["startup_s"] + m["ready_wait_s"])
    return {"fixed_run_usd": f, "marginal_usd": c,
            "per_asset_usd": {n: f / n + c for n in counts}}


def print_cost(m: dict) -> None:
    r = cost(m)
    print(f"Median generation: {statistics.median(m['latency_s']):.2f} s over {len(m['latency_s'])} images")
    print(f"At ${PRICE_PER_HOUR}/h: fixed per run F = ${r['fixed_run_usd']:.4f}, "
          f"per image c = ${r['marginal_usd']:.5f}")
    for n, v in r["per_asset_usd"].items():
        print(f"  N = {n:>4}: ${v:.5f} per image")


def run() -> int:
    OUT.mkdir(exist_ok=True)
    token = secrets.token_urlsafe(32)  # endpoint bearer token, never written to disk
    name = f"hw1-captain-pip-{int(time.time())}"
    m = {"model": MODEL, "gpu": "L40S", "preset": "1gpu-8vcpu-32gb", "preemptible": True,
         "image": IMAGE, "character": CHARACTER, "params": GEN_PARAMS,
         "started_at": datetime.now(timezone.utc).isoformat(),
         "startup_s": None, "ready_wait_s": None, "latency_s": [], "assets": [],
         "billable_s": None, "status": "running"}
    endpoint_id = None
    t_create = time.monotonic()
    try:
        op = json.loads(cli(
            "ai", "endpoint", "create", "--name", name, "--image", IMAGE,
            "--public", "--auth", "token", "--token", token,
            "--platform", "gpu-l40s-a", "--preset", "1gpu-8vcpu-32gb",
            "--preemptible", "--follows-spot-price",
            "--container-port", "8000", "--shm-size", "16Gi", "--disk-size", "500Gi",
            "--async", "--format", "json",
        ))
        endpoint_id = op.get("resource_id") or op.get("resourceId")
        print(f"Created endpoint {endpoint_id}", flush=True)

        last_state, base = None, None
        while True:
            if time.monotonic() - t_create > 1800:
                raise TimeoutError("Endpoint not RUNNING after 30 min")
            status = json.loads(cli("ai", "endpoint", "get", endpoint_id, "--format", "json")).get("status", {})
            state = status.get("state")
            if state != last_state:
                print(f"  {time.monotonic() - t_create:6.1f}s  {state}", flush=True)
                last_state = state
            if state in ("ERROR", "FAILED"):
                raise RuntimeError(f"Endpoint state {state}")
            base = find_url(status.get("public_endpoints") or status.get("publicEndpoints"))
            if state == "RUNNING" and base:
                break
            time.sleep(5)
        t_running = time.monotonic()
        m["startup_s"] = t_running - t_create
        print(f"RUNNING after {m['startup_s']:.1f}s", flush=True)

        wait_ready(base, token)
        m["ready_wait_s"] = time.monotonic() - t_running
        print(f"Model ready after {m['ready_wait_s']:.1f}s more", flush=True)

        for i, (scene, seed) in enumerate(zip(SCENES, SEEDS), 1):
            path = OUT / f"pip-{i:02d}.png"
            m["latency_s"].append(generate(base, token, f"{CHARACTER}, {scene}", seed, path))
            data = path.read_bytes()
            m["assets"].append({"file": path.name, "bytes": len(data),
                                "sha256": hashlib.sha256(data).hexdigest(),
                                "seed": seed, "scene": scene})
        m["status"] = "ok"
    except Exception as exc:
        m["status"] = f"failed: {exc}"
        print(f"FAILED: {exc}", file=sys.stderr, flush=True)
    finally:
        if endpoint_id:
            t_del = time.monotonic()
            try:
                cli("ai", "endpoint", "delete", endpoint_id)
                print(f"Deleted endpoint {endpoint_id}", flush=True)
            except Exception as exc:
                print(f"!!! DELETE FAILED for {endpoint_id}: {exc}", file=sys.stderr, flush=True)
            m["billable_s"] = t_del - t_create
        m["finished_at"] = datetime.now(timezone.utc).isoformat()
        (OUT / "metrics.json").write_text(json.dumps(m, indent=2) + "\n")

    if m["latency_s"]:
        print_cost(m)
    return 0 if m["status"] == "ok" else 1


if __name__ == "__main__":
    if "--cost" in sys.argv:
        print_cost(json.loads((OUT / "metrics.json").read_text()))
        sys.exit(0)
    sys.exit(run())
