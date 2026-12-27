#!/usr/bin/env bash
# Run in the signed main checkout. Default offers release tags only on a terminal.
set -euo pipefail
unset GH_DEBUG GIT_TRACE GIT_TRACE_CURL GIT_CURL_VERBOSE
export GH_HOST=github.com GH_PROMPT_DISABLED=1 GIT_TERMINAL_PROMPT=0 PYTHONDONTWRITEBYTECODE=1
cd "$(dirname "$0")/.."
for tool in gh git python3 uv; do
  command -v "$tool" >/dev/null || { echo "Missing $tool" >&2; exit 1; }
done
python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3,11) else "Python 3.11+ required")'
exec python3 -u - "$@" 3<&0 <<'GATE_PY'
"""Single-repo bootstrap. Never change Git identity or force a ref."""

import argparse
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ORG, NAME = "agentpolity", "mcp-upgrade-gate"
REPO = f"{ORG}/{NAME}"
BASE = f"repos/{REPO}"
SITE = "https://agentpolity.github.io/mcp-upgrade-gate/"
REMOTE = f"https://github.com/{REPO}.git"
VERSION = "v0.1.0"
parser = argparse.ArgumentParser(description=__doc__)
options = parser.add_mutually_exclusive_group()
options.add_argument(
    "--check", action="store_true", help="Read-only prerequisite check"
)
options.add_argument(
    "--main-only",
    action="store_true",
    help="Set up the repository and verify main without offering tags",
)
args = parser.parse_args()


def require(ok, message):
    if not ok:
        sys.exit(message)


def api(path, method="GET", body=None, missing=False):
    cmd = ["gh", "api", "--hostname", "github.com", "--method", method, path]
    if body is not None:
        cmd += ["--input", "-"]
    res = subprocess.run(
        cmd,
        text=True,
        input=json.dumps(body) if body is not None else "",
        capture_output=True,
    )
    data = json.loads(res.stdout) if res.stdout.strip().startswith(("{", "[")) else {}
    if res.returncode:
        if (
            missing
            and method == "GET"
            and (str(data.get("status")) == "404" or "HTTP 404" in res.stderr)
        ):
            return None
        sys.exit(
            f"{method} /{path} failed ({data.get('status', 'API error')}). Check organization permissions and retry."
        )
    return data


def git(*cmd):
    # No persistent credential changes, bearer values or credentials in the remote URL.
    result = subprocess.run(
        [
            "git",
            "-c",
            "credential.helper=",
            "-c",
            "credential.https://github.com.helper=!gh auth git-credential",
            *cmd,
        ],
        capture_output=True,
        text=True,
    )
    if result.returncode:
        sys.exit(
            f"Git {cmd[0]} failed. Check authentication, branch rules and history. No force push."
        )
    return result.stdout.strip()


def present(path):
    return api(f"{BASE}/{path}", missing=True)


def wait_run(file, sha):
    query = f"actions/workflows/{file}/runs?head_sha={sha}&per_page=50"
    previous = None
    for _ in range(90):
        runs = (present(query) or {}).get("workflow_runs", [])
        run = next(
            (
                x
                for x in runs
                if x["head_sha"] == sha
                and x["event"]
                in (["push", "workflow_dispatch"] if file == "pages.yml" else ["push"])
            ),
            None,
        )
        if run:
            break
        time.sleep(4)
    else:
        sys.exit(
            f"No {file} run registered for {sha}. Check Actions policies and workflow triggers."
        )
    rid = run["id"]
    print(file, run["html_url"], flush=True)
    while run["status"] != "completed":
        if run["status"] != previous:
            previous = run["status"]
            print(file, previous, flush=True)
        time.sleep(8)
        run = api(f"{BASE}/actions/runs/{rid}")
    jobs = api(f"{BASE}/actions/runs/{rid}/jobs?filter=latest&per_page=100")["jobs"]
    for job in jobs:
        print(job["name"], job["conclusion"], job["html_url"], flush=True)
    require(
        run["conclusion"] == "success"
        and jobs
        and all(j["conclusion"] == "success" for j in jobs),
        f"{file} did not pass. Inspect {run['html_url']} or gh run view {rid} -R {REPO} --log-failed.",
    )
    if file == "ci.yml":
        names = {j["name"] for j in jobs}
        require(
            {"test (3.11)", "test (3.12)", "test (3.13)", "action-smoke"} <= names,
            "Incomplete CI matrix.",
        )


def public_page():
    for _ in range(60):
        try:
            with urllib.request.urlopen(SITE, timeout=10) as res:
                if (
                    res.status == 200
                    and res.read() == Path("docs/index.html").read_bytes()
                ):
                    print("Verified published HTML", SITE, flush=True)
                    return
        except (OSError, urllib.error.URLError):
            pass
        time.sleep(5)
    sys.exit(
        "Pages did not serve the expected HTML. Inspect the Pages deployment before tagging."
    )


def tag(name):
    ref = "refs/tags/" + name
    before = git("tag", "--list", name)
    if before:
        require(
            git("rev-parse", ref + "^{commit}") == head,
            f"Local {name} points elsewhere.",
        )
    remote = git("ls-remote", "--tags", "origin", ref, ref + "^{}")
    if remote:
        require(
            remote.splitlines()[-1].split()[0] == head,
            f"Remote {name} points elsewhere. Refusing to move it.",
        )
        print("Existing matching tag", name)
        return
    if not before:
        git("tag", name, head)
    git("push", "origin", ref + ":" + ref)
    require(
        git("ls-remote", "--tags", "origin", ref, ref + "^{}")
        .splitlines()[-1]
        .split()[0]
        == head,
        "Remote tag mismatch.",
    )
    print("Pushed", name, flush=True)


require(
    subprocess.run(
        ["gh", "auth", "status", "--active", "--hostname", "github.com"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    ).returncode
    == 0,
    "Run gh auth login --hostname github.com first.",
)
org = api(f"orgs/{ORG}", missing=True)
require(
    org and org.get("login", "").lower() == ORG,
    "Organization agentpolity not found. Create it at https://github.com/organizations/plan and rerun.",
)
membership = api(f"user/memberships/orgs/{ORG}", missing=True)
require(
    membership and membership.get("state") == "active",
    "Active agentpolity membership could not be verified. Check read:org and SSO.",
)
require(
    git("rev-parse", "--show-toplevel") == str(Path.cwd().resolve()),
    "Run from the project Git checkout.",
)
require(
    git("branch", "--show-current") == "main" and not git("status", "--porcelain"),
    "Use a clean main checkout.",
)
head = git("rev-parse", "HEAD")
identity = git("config", "user.name") + " <" + git("config", "user.email") + ">"
require(
    identity == git("log", "-1", "--format=%an <%ae>")
    and "Signed-off-by: " + identity in git("log", "-1", "--format=%B").splitlines(),
    "The current commit must carry your configured author identity and DCO sign-off.",
)
origin = "origin" in git("remote").splitlines()
if origin:
    allowed = {
        REMOTE,
        REMOTE[:-4],
        f"git@github.com:{REPO}.git",
        f"git@github.com:{REPO}",
    }
    for option in ([], ["--push"]):
        require(
            git("remote", "get-url", *option, "--all", "origin") in allowed,
            "Unexpected origin. Check the fetch and push URLs.",
        )
for script in ("check_wheel.py", "recheck.py"):
    subprocess.run(
        [
            "uv",
            "run",
            "--no-project",
            "--no-config",
            "--python",
            "3.12",
            "--with",
            "./docs/mcp_upgrade_gate-0.1.0-py3-none-any.whl",
            "python",
            "scripts/" + script,
        ],
        check=True,
    )
repo = api(BASE, missing=True)
if args.check:
    print(
        "Organization, local checkout, DCO and wheel checked.",
        "Repository already exists." if repo else "Repository creation pending.",
    )
    sys.exit(0)
if not repo:
    repo = api(
        f"orgs/{ORG}/repos",
        "POST",
        {
            "name": NAME,
            "private": False,
            "has_issues": True,
            "auto_init": False,
            "homepage": SITE,
            "description": "Offline MCP compatibility and policy checks for consumer repositories.",
        },
    )
    print("Created", repo["html_url"], flush=True)
    repo = api(BASE)
require(
    repo["full_name"].lower() == REPO
    and not repo["private"]
    and not repo["fork"]
    and repo["permissions"]["admin"],
    "Expected the official public repository with admin access.",
)
if not origin:
    git("remote", "add", "origin", REMOTE)
branches = git("ls-remote", "--heads", "origin")
if branches:
    main = git("ls-remote", "--heads", "origin", "refs/heads/main")
    require(main, "Existing repository has no main branch. Inspect it first.")
    git("fetch", "--no-tags", "origin", "refs/heads/main")
    git("merge-base", "--is-ancestor", "FETCH_HEAD", head)
if not repo["has_issues"]:
    api(BASE, "PATCH", {"has_issues": True})
if not present("environments/pypi"):
    api(BASE + "/environments/pypi", "PUT", {})
if not (present("private-vulnerability-reporting") or {}).get("enabled"):
    api(BASE + "/private-vulnerability-reporting", "PUT")
pages = present("pages")
if not pages or pages["build_type"] != "workflow":
    api(BASE + "/pages", "POST" if not pages else "PUT", {"build_type": "workflow"})
require(
    api(BASE)["has_issues"]
    and api(BASE + "/environments/pypi")["name"] == "pypi"
    and api(BASE + "/private-vulnerability-reporting")["enabled"]
    and api(BASE + "/pages")["build_type"] == "workflow",
    "Repository configuration did not persist.",
)
print(
    "Verified Issues, private vulnerability reporting, pypi and Pages (workflow).",
    flush=True,
)
git("push", "--set-upstream", "origin", "refs/heads/main:refs/heads/main")
require(
    api(BASE + "/git/ref/heads/main")["object"]["sha"] == head, "main SHA mismatch."
)
if api(BASE)["default_branch"] != "main":
    api(BASE, "PATCH", {"default_branch": "main"})
print("Verified main", head, flush=True)
wait_run("ci.yml", head)
wait_run("pages.yml", head)
public_page()
if args.main_only:
    sys.exit(0)
print(
    "Configure https://pypi.org/manage/account/publishing/ with project mcp-upgrade-gate, owner agentpolity, repo mcp-upgrade-gate, workflow release.yml, environment pypi."
)
with os.fdopen(3) as terminal:
    if not terminal.isatty():
        print("No interactive confirmation. No tags pushed.")
        sys.exit(0)
    print(
        "Only if the publisher is configured and this commit is approved, type PUBLISH v0.1.0 to tag and publish. Enter skips.",
        flush=True,
    )
    if terminal.readline().strip() != "PUBLISH v0.1.0":
        print("No tags pushed.")
        sys.exit(0)
require(
    git("rev-parse", "HEAD") == head
    and not git("status", "--porcelain")
    and api(BASE + "/git/ref/heads/main")["object"]["sha"] == head,
    "main changed during review.",
)
tag(VERSION)
wait_run("release.yml", head)
subprocess.run(
    [sys.executable, "scripts/switch_to_public_release.py", "--verify-only"], check=True
)
tag("v0")
print(
    "PyPI verified. Run python3 scripts/switch_to_public_release.py and review both quickstarts."
)
GATE_PY
