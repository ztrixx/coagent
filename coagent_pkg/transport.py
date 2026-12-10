"""Small streaming HTTP client. Authorization is never forwarded to redirects."""
import json
from http.client import HTTPException
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener


class NetworkError(OSError):
    pass


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Response:
    def __init__(self, raw):
        self.raw = raw
        self.status_code = raw.code
        self.headers = raw.headers

    @property
    def text(self):
        try:
            with self.raw:
                data = self.raw.read(8 * 1024 * 1024 + 1)
        except (OSError, HTTPException) as exc:
            raise NetworkError(str(exc)) from exc
        if len(data) > 8 * 1024 * 1024:
            raise NetworkError("Ответ превышает 8 MiB")
        return data.decode("utf-8", "replace")

    def json(self):
        return json.loads(self.text)

    def iter_lines(self):
        try:
            while True:
                raw = self.raw.readline(4 * 1024 * 1024 + 1)
                if not raw:
                    return
                if len(raw) > 4 * 1024 * 1024:
                    raise NetworkError("Слишком большое событие SSE")
                yield raw.decode("utf-8").rstrip("\r\n")
        except (OSError, HTTPException, UnicodeError) as exc:
            raise NetworkError(str(exc)) from exc

    def close(self):
        self.raw.close()


def request(url, *, headers, body=None, form=None, timeout=20):
    if not url.startswith(("https://", "http://")):
        raise NetworkError("Требуется адрес HTTP(S)")
    data = json.dumps(body, ensure_ascii=False).encode() if body is not None else None
    if form is not None:
        data = urlencode(form).encode()
        headers = {**headers, "Content-Type": "application/x-www-form-urlencoded"}
    req = Request(url, data=data, headers=headers)
    try:
        raw = build_opener(_NoRedirect()).open(req, timeout=timeout)
    except HTTPError as exc:
        raw = exc
    except (OSError, URLError, HTTPException) as exc:
        raise NetworkError(str(exc)) from exc
    return Response(raw)
