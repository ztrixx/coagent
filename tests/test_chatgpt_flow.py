"""Exercise OpenAI's documented OAuth protocol with a local signed fixture."""
import base64
import json
import threading
import time
from copy import deepcopy
from hashlib import sha256
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import urlopen

import pytest

from coagent_pkg import app, chatgpt, transport


def test_chatgpt_signin_models_and_stream(tmp_path, monkeypatch):
    jwt = pytest.importorskip("jwt")
    from cryptography.hazmat.primitives.asymmetric import rsa

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    jwk = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key()))
    jwk.update(kid="fixture", alg="RS256", use="sig")
    pending = {}
    posts = []
    authorize_requests = []
    revoked = []
    callback_threads = []
    callback_errors = []

    class MockOpenAI(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def send(self, data, code=200):
            self.send_response(code)
            self.end_headers()
            self.wfile.write(data if isinstance(data, bytes) else json.dumps(data).encode())

        def do_GET(self):
            if self.path == "/.well-known/jwks.json":
                self.send({"keys": [jwk]})
            elif self.path == "/.well-known/openid-configuration":
                self.send({"revocation_endpoint": chatgpt.ISSUER + "/revoke"})
            elif self.path == "/v1/models" and self.headers.get("Authorization") == "Bearer access":
                self.send({"models": [{"slug": "fixture", "visibility": "list"},
                                      {"slug": "hidden", "visibility": "hidden"}]})
            else:
                self.send({}, 401)

        def do_POST(self):
            raw = self.rfile.read(int(self.headers["Content-Length"]))
            if self.path.endswith("/oauth/token"):
                body = {k: v[0] for k, v in parse_qs(raw.decode()).items()}
                verifier = body["code_verifier"]
                challenge = base64.urlsafe_b64encode(sha256(verifier.encode()).digest()).rstrip(b"=").decode()
                if (challenge != pending.get("code_challenge") or body.get("client_id") != "oaiapp_fixture"
                        or body.get("redirect_uri") != pending.get("redirect_uri") or body.get("code") != "code"):
                    self.send({}, 400)
                    return
                token = jwt.encode({"exp": int(time.time()) + 100, "sub": "user-test", "iss": chatgpt.ISSUER,
                                    "aud": body["client_id"], "nonce": pending["nonce"]}, key,
                                   algorithm="RS256", headers={"kid": "fixture"})
                self.send({"id_token": token, "access_token": "access", "refresh_token": "refresh",
                           "scope": "openid " + chatgpt.SCOPE, "expires_in": 3600})
            elif self.path == "/v1/responses" and self.headers.get("Authorization") == "Bearer access":
                posts.append(json.loads(raw))
                self.send(b'data: {"type":"response.output_text.delta","delta":"fixture reply"}\n\n'
                          b'data: {"type":"response.completed","response":{}}\n\n')
            elif self.path == "/revoke":
                revoked.append(parse_qs(raw.decode()))
                self.send(b"")
            else:
                self.send({}, 401)

    server = ThreadingHTTPServer(("127.0.0.1", 0), MockOpenAI)
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()
    issuer = f"http://127.0.0.1:{server.server_port}"
    monkeypatch.setattr(chatgpt, "ISSUER", issuer)
    monkeypatch.setattr(chatgpt, "RESOURCE", issuer + "/v1")
    monkeypatch.setattr(app, "CFG_DIR", tmp_path)
    monkeypatch.setattr(app, "CFG_FILE", tmp_path / "arena.json")
    monkeypatch.setattr(app, "MODELS", {})
    monkeypatch.setattr(chatgpt.shutil, "which", lambda name: None)

    def browser(url):
        pending.update({k: v[0] for k, v in parse_qs(urlsplit(url).query).items()})
        authorize_requests.append(dict(pending))

        def reply():
            try:
                callback = pending["redirect_uri"]
                try:
                    urlopen(callback + "?code=wrong&state=wrong", timeout=4)
                except HTTPError as exc:
                    assert exc.code == 404
                    exc.close()
                else:
                    raise AssertionError("invalid callback accepted")
                query = urlencode({"client_id": "oaiapp_fixture", "code": "code", "state": pending["state"]})
                with urlopen(callback + "?" + query, timeout=4) as response:
                    assert response.status == 200
            except Exception as exc:  # fail in the main pytest thread
                callback_errors.append(exc)

        thread = threading.Thread(target=reply, daemon=True)
        thread.start()
        callback_threads.append(thread)

    monkeypatch.setattr(chatgpt.webbrowser, "open", browser)
    # Production revocation checks the HTTPS origin. Route that verified URL to the fixture.
    request = transport.request
    revoke_url = "https://auth.openai.com/api/accounts/oauth/revoke"

    def fixture_request(url, **kwargs):
        if url == issuer + "/.well-known/openid-configuration":
            class Discovery:
                status_code = 200

                def json(self):
                    return {"revocation_endpoint": revoke_url}

            return Discovery()
        return request(issuer + "/revoke" if url == revoke_url else url, **kwargs)

    monkeypatch.setattr(transport, "request", fixture_request)
    try:
        cfg = deepcopy(app.DEFAULTS)
        app.cmd_provider(cfg, "chatgpt new")
        assert cfg["model"] == "fixture"
        account = cfg["chatgpt_account"]
        assert authorize_requests[0]["client_id"] == "dynamic_agent_client"
        message = [{"role": "system", "content": "description"}, {"role": "user", "content": "ping"}]
        assert app.stream_once(cfg, message, app.active_schemas())[0] == "fixture reply"
        assert posts[0]["store"] is False
        assert "max_output_tokens" not in posts[0]
        assert posts[0]["tools"][0]["type"] == "namespace"
        app.cmd_provider(cfg, f"chatgpt reauth {account}")
        assert authorize_requests[1]["client_id"] == "oaiapp_fixture"
        assert cfg["chatgpt_account"] == account
        app.cmd_provider(cfg, "chatgpt signout")
        assert revoked[0]["token"] == ["refresh"]
        assert chatgpt.accounts(tmp_path) == {}
        assert cfg["chatgpt_account"] == ""
    finally:
        for thread in callback_threads:
            thread.join(timeout=5)
        server.shutdown()
        server.server_close()
        server_thread.join(timeout=5)
    assert not callback_errors
