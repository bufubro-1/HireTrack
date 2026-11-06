"""Opt-in synthetic browser/API/MongoDB integration on localhost only."""

import os
import secrets
import signal
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit

import bcrypt
import pytest
from pymongo import MongoClient


def _free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _wait_http(url, process):
    for _ in range(100):
        if process.poll() is not None:
            raise RuntimeError(f"Local test service exited with {process.returncode}")
        try:
            with urllib.request.urlopen(url, timeout=1) as response:
                if response.status == 200:
                    return
        except OSError:
            time.sleep(0.1)
    raise RuntimeError("Local test service did not become ready")


def test_browser_creates_and_publishes_synthetic_requisition():
    uri = os.environ.get("HIRETRACK_TEST_MONGO_URI")
    if not uri or os.environ.get("HIRETRACK_RUN_BROWSER_TEST") != "1":
        pytest.skip("Set HIRETRACK_RUN_BROWSER_TEST and a localhost MongoDB URI")
    parsed = urlsplit(uri)
    if parsed.scheme != "mongodb" or parsed.hostname not in {"localhost", "127.0.0.1", "::1"} or parsed.username or parsed.password or parsed.query or parsed.path not in {"", "/"}:
        pytest.fail("Browser test requires an unauthenticated localhost-only MongoDB URI")
    try:
        from playwright import sync_api as playwright
    except ModuleNotFoundError:
        pytest.fail("Install the optional Playwright browser test dependencies")

    root = Path(__file__).resolve().parents[3]
    database_name = "hiretrack_browser_synthetic_" + secrets.token_hex(8)
    password = "synthetic-password-123"
    mongo = MongoClient(uri, serverSelectionTimeoutMS=3000)
    mongo.admin.command("ping")
    mongo[database_name].internal_users.insert_one({"email": "recruiter@example.com", "active": True, "roles": ["recruiter"], "password_hash": bcrypt.hashpw(password.encode(), bcrypt.gensalt(rounds=4)).decode()})
    api_port, web_port = _free_port(), _free_port()
    env = os.environ.copy()
    env.update({"MONGODB_URI": uri, "MONGODB_DATABASE": database_name, "JWT_SECRET": secrets.token_urlsafe(48), "CORS_ORIGINS": f"http://127.0.0.1:{web_port}", "VITE_USE_MOCKS": "false", "VITE_API_BASE_URL": f"http://127.0.0.1:{api_port}/v1"})
    api = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(api_port)], cwd=root / "backend", env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    web = None
    try:
        _wait_http(f"http://127.0.0.1:{api_port}/v1", api)
        web = subprocess.Popen(["pnpm", "exec", "vite", "--host", "127.0.0.1", "--port", str(web_port), "--strictPort"], cwd=root / "frontend", env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        _wait_http(f"http://127.0.0.1:{web_port}/", web)
        with playwright.sync_playwright() as browser_api:
            browser = browser_api.chromium.launch(headless=True)
            page = browser.new_page()
            page.goto(f"http://127.0.0.1:{web_port}/staff/login")
            page.get_by_label("Work email").fill("recruiter@example.com")
            page.get_by_label("Password").fill(password)
            page.get_by_role("button", name="Sign in", exact=True).click()
            page.get_by_role("link", name="Job openings").click()
            page.get_by_role("link", name="Create job", exact=True).click()
            page.get_by_label("Job title").fill("Synthetic browser role")
            page.get_by_label("Job description").fill("A synthetic description for browser testing.")
            page.get_by_label("Location", exact=True).fill("Remote")
            page.get_by_label("Employment type").fill("Full-time")
            page.get_by_label("Required qualifications", exact=True).fill("Python")
            page.get_by_role("button", name="Save draft").click()
            playwright.expect(page.get_by_text("Draft saved.", exact=True)).to_be_visible()
            page.get_by_role("link", name="Job openings").click()
            page.get_by_role("button", name="Publish job: Synthetic browser role", exact=True).click()
            playwright.expect(page.get_by_text("Job published.", exact=True)).to_be_visible()
            playwright.expect(page.get_by_role("heading", name="Synthetic browser role", exact=True)).to_be_visible()
            playwright.expect(page.get_by_text("Published", exact=True)).to_be_visible()
            page.goto(f"http://127.0.0.1:{web_port}/")
            playwright.expect(page.get_by_role("link", name="Synthetic browser role", exact=True)).to_be_visible()
            page.reload()
            playwright.expect(page.get_by_role("link", name="Synthetic browser role", exact=True)).to_be_visible()
            assert page.request.get(f"http://127.0.0.1:{api_port}/v1/requisitions").status == 401
            browser.close()
        stored = mongo[database_name].job_requisitions.find_one({"title": "Synthetic browser role"})
        assert stored and stored["status"] == "published"
        assert [event["action"] for event in stored["_audit"]] == ["requisition.created", "requisition.published"]
    finally:
        if web is not None:
            os.killpg(web.pid, signal.SIGTERM)
            web.wait(timeout=10)
        api.terminate()
        api.wait(timeout=10)
        mongo.close()
