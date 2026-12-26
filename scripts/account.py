#!/usr/bin/env python3
"""Stands in for the Copilot runtime where only the account counts, which no test can have a real one of.

It takes a token in the environment as a sign-in, `ghp_no...` as one that Copilot refuses, and a file
`signed-in` in `$COPILOT_HOME` as its own. A sign-in with a code is over as soon as somebody waited for
it, and a file `sign-in` there says how it goes: `plain` asks first whether a plain file may keep it,
`page` has an address and no code, `no` is refused. `scripts/cli.py` and `scripts/wire.py` run both
programs with it. What it was asked goes to `asked` beside that.
"""
import json, os, sys

HOME = os.environ.get("COPILOT_HOME") or os.path.join(os.environ.get("HOME", "/"), ".copilot")
MODELS = [
    {"id": "big-one", "name": "Big One", "capabilities": {"limits": {"max_context_window_tokens": 1000000, "max_prompt_tokens": 900000, "max_output_tokens": 64000}, "supports": {"vision": True, "reasoningEffort": True}}, "supportedReasoningEfforts": ["low", "medium", "high"], "defaultReasoningEffort": "medium", "billing": {"multiplier": 3}, "policy": {"state": "enabled", "terms": ""}},
    {"id": "small-one", "name": "Small One", "capabilities": {"limits": {"max_context_window_tokens": 128000}, "supports": {"vision": False}}, "billing": {"multiplier": 0}},
    {"id": "gone-one", "name": "Gone One", "capabilities": {"limits": {"max_context_window_tokens": 64000}, "supports": {}}, "policy": {"state": "disabled", "terms": "ask"}},
]
QUOTA = {"quotaSnapshots": {
    "premium_interactions": {"isUnlimitedEntitlement": False, "entitlementRequests": 300, "usedRequests": 120, "remainingPercentage": 60.0, "overage": 0, "overageAllowedWithExhaustedQuota": False, "usageAllowedWithExhaustedQuota": False, "resetDate": "2031-02-01T00:00:00Z"},
    "chat": {"isUnlimitedEntitlement": True, "entitlementRequests": 0, "usedRequests": 5, "remainingPercentage": 100.0, "overage": 0, "overageAllowedWithExhaustedQuota": False, "usageAllowedWithExhaustedQuota": False},
}}
steps, events = {}, []


def read(name):
    try:
        with open(os.path.join(HOME, name)) as f:
            return f.read().strip()
    except OSError:
        return None


def write(name, text, how="w"):
    os.makedirs(HOME, exist_ok=True)
    with open(os.path.join(HOME, name), how) as f:
        f.write(text)


def status():
    for name in ["COPILOT_GITHUB_TOKEN", "GH_TOKEN", "GITHUB_TOKEN"]:
        token = os.environ.get(name, "")
        if token:
            if token.startswith("ghp_no"):
                return {"isAuthenticated": False}
            return {"isAuthenticated": True, "authType": "env", "login": "octo", "host": "https://github.com", "statusMessage": "octo (via %s)" % name}
    if read("signed-in") is not None:
        return {"isAuthenticated": True, "authType": "user", "login": "cat", "host": "https://github.com", "statusMessage": "cat"}
    return {"isAuthenticated": False}


def advance(params):
    how, n = read("sign-in") or "", steps.get("n", 0)
    steps["n"] = n + 1
    if how == "no" and n:
        return {"kind": "failed", "message": "you said no on the page"}
    if how == "plain" and n == 1:
        return {"kind": "plaintext-consent-required"}
    if how == "plain" and n == 2 and not params.get("allowPlaintext"):
        return {"kind": "failed", "message": "it may be kept nowhere"}
    if n == 0:
        return {"kind": "open-url", "url": "https://github.example/sign-in"} if how == "page" else {"kind": "device-code", "verificationUri": "https://github.example/device", "userCode": "ABCD-1234"}
    write("signed-in", "")
    return {"kind": "completed", "account": {"login": "cat", "accountId": "1"}}


def answer(method, params):
    if method == "connect":
        return {"ok": True, "protocolVersion": 4, "version": "2.0.16"}
    if method == "auth.getStatus":
        return status()
    if method == "account.getCurrentAuth":
        return {"authInfo": None, "authErrors": [read("why")] if read("why") else []}
    if method == "account.authenticate.begin":
        steps["n"] = 0
        return {"flowId": "f1"}
    if method == "account.authenticate.advance":
        return advance(params)
    if method == "models.list":
        if not status()["isAuthenticated"]:
            raise ValueError("Not authenticated. Please authenticate first.")
        return {"models": MODELS}
    if method == "account.getQuota":
        if not status()["isAuthenticated"]:
            raise ValueError("Not authenticated. Please authenticate first.")
        return QUOTA
    if method == "session.gitHubAuth.applyCurrentState":
        now = status()
        return {"changed": True, "authInfo": {"login": now.get("login", ""), "type": now.get("authType", "")}}
    if method in ("session.create", "session.resume"):
        return {"sessionId": params.get("sessionId", "s"), "workspacePath": None, "capabilities": {}}
    return {"success": True}


def main():
    while True:
        size = 0
        while True:
            line = sys.stdin.buffer.readline()
            if not line:
                return
            line = line.strip()
            if not line:
                break
            if line.lower().startswith(b"content-length:"):
                size = int(line.split(b":")[1])
        ask = json.loads(sys.stdin.buffer.read(size))
        if "method" not in ask:
            continue
        write("asked", json.dumps([ask["method"], ask.get("params")], sort_keys=True) + "\n", "a")
        if "id" not in ask:
            continue
        say = {"jsonrpc": "2.0", "id": ask["id"]}
        try:
            say["result"] = answer(ask["method"], ask.get("params") or {})
        except ValueError as e:
            say["error"] = {"code": -32603, "message": "Request %s failed with message: %s" % (ask["method"], e)}
        body = json.dumps(say).encode()
        sys.stdout.buffer.write(b"Content-Length: %d\r\n\r\n%s" % (len(body), body))
        sys.stdout.buffer.flush()


if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:
        # Whoever asked is gone.
        os._exit(0)
