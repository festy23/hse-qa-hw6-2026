import socket
import subprocess  # nosec B404
from ipaddress import ip_address
from shutil import which

import requests

from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationResponse import OperationResponse as R


class ApiClient(IAccountDataSource, IAuthorizationSource):
    def __init__(self, url: str):
        self.connection_uri = url.rstrip("/")

    def _post(self, path: str, **payload: object) -> R:
        try:
            response = requests.post(
                self.connection_uri + path, json=payload, timeout=(3.05, 10)
            )
            response.raise_for_status()
            return R.from_string(response.text)
        except requests.ConnectionError as exc:
            return R(R.CONNECTION_ERROR, str(exc))
        except requests.RequestException as exc:
            return R(R.UNDEFINED_ERROR, str(exc))

    def withdraw(self, login: str, session: int, balance: float) -> R:
        return self._post(
            "/account/withdraw", login=login, session=session, amount=balance
        )

    def deposit(self, login: str, session: int, balance: float) -> R:
        return self._post(
            "/account/deposit", login=login, session=session, amount=balance
        )

    def get_balance(self, login: str, session: int) -> R:
        return self._post("/account/balance", login=login, session=session)

    def register(self, login: str, password: str) -> R:
        return self._post("/register", login=login, password=password)

    def login(self, login: str, password: str) -> R:
        return self._post("/login", login=login, password=password)

    def logout(self, login: str, active_session: int) -> R:
        return self._post("/account/logout", login=login, session=active_session)

    def ping_server(self, host: str) -> subprocess.Popen[bytes]:
        executable = which("ping", path="/usr/bin:/bin:/sbin:/usr/sbin")
        if not executable:
            raise FileNotFoundError("ping")
        address = str(ip_address(socket.gethostbyname(host)))
        # The only variable argument is a canonical IPv4 address.
        return subprocess.Popen([executable, "-c", "1", address])  # nosec B603

    def ping(self, host: str, retry_count: int) -> bool:
        for _ in range(max(0, retry_count) + 1):
            try:
                with self.ping_server(host) as proc:
                    if proc.wait() == 0:
                        return True
            except OSError:
                return False
        return False
