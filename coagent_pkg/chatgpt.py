"""OpenAI's documented public-client flow for ChatGPT plan usage."""
import base64
import hmac
import json
import secrets
import shutil
import subprocess
import time
import uuid
import webbrowser
from hashlib import sha256
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit

from . import transport
from .store import atomic_text, file_lock, read_object

RESOURCE = "https://api.openai.com/v1"
ISSUER = "https://auth.openai.com"
SCOPE = "chatgpt.tokens.use.direct"
CALLBACK = "/auth/callback"


def accounts(directory: Path) -> dict:
    return read_object(directory / "chatgpt.json").get("accounts", {})


def save(path: Path, data: dict) -> None:
    atomic_text(path, json.dumps(data, ensure_ascii=False))


def exchange(fields: dict) -> dict:
    response = transport.request(ISSUER + "/api/accounts/oauth/token",
                                 headers={"Accept": "application/json"}, form={**fields, "resource": RESOURCE})
    if response.status_code != 200:
        code = response.status_code
        response.close()
        raise ValueError(f"OpenAI отклонил авторизацию (HTTP {code}). Повторите /connect chatgpt.")
    return response.json()


def verify_identity(token: str, client: str, nonce: str) -> dict:
    import jwt

    try:
        keys = jwt.PyJWKClient(ISSUER + "/.well-known/jwks.json", timeout=5)
        key = keys.get_signing_key_from_jwt(token).key
        identity = jwt.decode(token, key, algorithms=["RS256"], audience=client, issuer=ISSUER,
                              options={"require": ["exp", "sub", "nonce"]})
    except jwt.PyJWTError as exc:
        raise ValueError("Не удалось проверить подпись аккаунта ChatGPT.") from exc
    check = identity["nonce"]
    if not isinstance(check, str) or not hmac.compare_digest(check.encode(), nonce.encode()):
        raise ValueError("Ответ ChatGPT относится к другой попытке входа.")
    return identity


def authorize(parameters: dict, show) -> tuple[dict, str]:
    returned = {}

    class Callback(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def setup(self):
            self.request.settimeout(3)
            super().setup()

        def do_GET(self):
            parsed = urlsplit(self.path)
            query = parse_qs(parsed.query)
            state = query.get("state", [""])[0]
            valid = parsed.path == CALLBACK and hmac.compare_digest(state.encode(), parameters["state"].encode())
            if valid:
                returned.update({key: values[0] for key, values in query.items()})
            self.send_response(200 if valid else 404)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            self.end_headers()
            self.wfile.write("Вернитесь в терминал coagent.".encode() if valid else b"Invalid callback")

    with HTTPServer(("127.0.0.1", 0), Callback) as listener:
        uri = f"http://127.0.0.1:{listener.server_port}{CALLBACK}"
        url = ISSUER + "/api/accounts/authorize?" + urlencode({**parameters, "redirect_uri": uri})
        show(url)
        termux = shutil.which("termux-open-url")
        try:
            if termux:
                subprocess.run([termux, url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                               timeout=5, check=False)
            else:
                webbrowser.open(url)
        except (OSError, subprocess.TimeoutExpired, webbrowser.Error):
            pass  # The displayed URL can still be opened manually.
        listener.timeout = 0.5
        deadline = time.monotonic() + 180
        while not returned and time.monotonic() < deadline:
            listener.handle_request()
    if not returned.get("code") or returned.get("error"):
        raise ValueError("Пользователь отменил вход или истекло время ожидания ChatGPT.")
    return returned, uri


def validate_grant(data: dict, previous: dict | None = None) -> dict:
    scope = str(data.get("scope", (previous or {}).get("scope", "")))
    if SCOPE not in scope.split():
        raise ValueError("Аккаунт не предоставил доступ к плану ChatGPT.")
    access = data.get("access_token")
    refresh = data.get("refresh_token") or (previous or {}).get("refresh_token")
    if not isinstance(access, str) or not access or not isinstance(refresh, str) or not refresh:
        raise ValueError("OpenAI не вернул полный набор токенов.")
    expiry = time.time() + int(data.get("expires_in", 0))
    if expiry <= time.time():
        raise ValueError("OpenAI вернул истёкший токен.")
    return {"access_token": access, "refresh_token": refresh, "expires_at": expiry, "scope": scope}


def connect(directory: Path, selection: str, show) -> str:
    try:
        import jwt  # noqa: F401
    except ImportError as exc:
        raise ValueError("Для входа с ChatGPT установите дополнительный пакет coagent-cli[chatgpt].") from exc

    path = directory / "chatgpt.json"
    lock = path.with_suffix(".lock")
    with file_lock(lock):
        data = read_object(path)
        if "host" not in data:
            data["host"] = uuid.uuid4().urn
            save(path, data)
        prior = data.get("accounts", {}).get(selection)
        if selection and selection != "new" and prior is None:
            raise ValueError("Аккаунт ChatGPT не найден.")
    nonce, state, verifier = (secrets.token_urlsafe(48) for _ in range(3))
    client = prior["client_id"] if prior else "dynamic_agent_client"
    challenge = base64.urlsafe_b64encode(sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    parameters = {"client_id": client, "ext_agent_host_id": data["host"], "response_type": "code",
                  "scope": f"openid profile email offline_access resource.invoke {SCOPE}", "resource": RESOURCE,
                  "state": state, "nonce": nonce, "code_challenge_method": "S256", "code_challenge": challenge}
    if not prior:
        parameters["agent_name_hint"] = "coagent"
    callback, redirect = authorize(parameters, show)
    issued = callback.get("client_id", client)
    if not issued.startswith("oaiapp_") or (prior and issued != client):
        raise ValueError("ChatGPT вернул неожиданный client ID.")
    result = exchange({"grant_type": "authorization_code", "client_id": issued, "code": callback["code"],
                       "code_verifier": verifier, "redirect_uri": redirect})
    id_token = result.get("id_token", "")
    identity = verify_identity(id_token, issued, nonce)
    subject = identity["sub"]
    if prior and prior["subject"] != subject:
        raise ValueError("Выбран другой аккаунт ChatGPT.")
    record = {**validate_grant(result), "subject": subject, "email": identity.get("email", ""),
              "client_id": issued, "id_token": id_token}
    account = sha256(f"{issued}/{subject}".encode()).hexdigest()[:16]
    with file_lock(lock):
        data = read_object(path)
        data.setdefault("accounts", {})[account] = record
        save(path, data)
    return account


def access_token(directory: Path, account: str) -> str:
    path = directory / "chatgpt.json"
    with file_lock(path.with_suffix(".lock")):
        data = read_object(path)
        selected = data.get("accounts", {}).get(account)
        if not selected:
            raise ValueError("Войдите через /connect chatgpt new.")
        if selected["expires_at"] <= time.time() + 90:
            result = exchange({"grant_type": "refresh_token", "client_id": selected["client_id"],
                               "refresh_token": selected["refresh_token"]})
            selected.update(validate_grant(result, selected))
            save(path, data)
        return selected["access_token"]



def signout(directory: Path, account: str) -> None:
    path = directory / "chatgpt.json"
    with file_lock(path.with_suffix(".lock")):
        data = read_object(path)
        selected = data.get("accounts", {}).get(account)
        if not selected:
            raise ValueError("Аккаунт ChatGPT не найден.")
        response = transport.request(ISSUER + "/.well-known/openid-configuration",
                                     headers={"Accept": "application/json"})
        if response.status_code != 200:
            response.close()
            raise ValueError("Не удалось найти официальный адрес выхода из ChatGPT.")
        endpoint = response.json().get("revocation_endpoint", "")
        parsed = urlsplit(endpoint)
        if (parsed.scheme, parsed.netloc) != ("https", "auth.openai.com"):
            raise ValueError("OpenAI вернул неожиданный адрес отзыва.")
        response = transport.request(endpoint, headers={"Accept": "application/json"},
                                     form={"token": selected["refresh_token"], "token_type_hint": "refresh_token",
                                           "client_id": selected["client_id"]})
        response.close()
        if response.status_code != 200:
            raise ValueError(f"ChatGPT не подтвердил выход (HTTP {response.status_code}).")
        del data["accounts"][account]
        save(path, data)
