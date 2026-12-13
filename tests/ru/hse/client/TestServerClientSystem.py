import os
import secrets
import socket
import time
from pathlib import Path
from shutil import which
from subprocess import PIPE, Popen, TimeoutExpired

import pytest
import requests

from ru.hse.client.Client import Client


@pytest.fixture(scope="module")
def server_url(tmp_path_factory):
    external = os.getenv("SERVER_URL")
    if external:
        yield external
        return

    java = which("java")
    if java is None:
        pytest.fail("A Java runtime is required for the system tests")
    server = Path(__file__).resolve().parents[4] / "server"
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]

    with Popen(
        [java, "-jar", str(server / "HomeTask04Java.jar"), str(port)],
        cwd=tmp_path_factory.mktemp("hsqldb"),
        stdin=PIPE,
        text=True,
    ) as process:
        try:
            deadline = time.monotonic() + 20
            while time.monotonic() < deadline:
                if process.poll() is not None:
                    pytest.fail(f"Java server exited with {process.returncode}")
                try:
                    ready = requests.get(f"http://127.0.0.1:{port}/", timeout=1)
                except (requests.ConnectionError, requests.Timeout):
                    ready = None
                if ready is not None and ready.ok and "/register" in ready.text:
                    break
                time.sleep(0.1)
            else:
                pytest.fail(f"Server did not start on port {port}")
            yield f"http://127.0.0.1:{port}"
        finally:
            try:
                process.communicate("stop\n", timeout=5)
            except TimeoutExpired:
                process.kill()
                process.wait()


class TestServerClientSystem:
    @pytest.fixture(autouse=True)
    def setup_client(self, server_url):
        self.client = Client(server_url, None)

    def test_client_register_success(self):
        # arrange
        rand_value = secrets.token_hex(6)
        login = f"loginRegisterCorrect_{rand_value}"

        # act
        account = self.client.register(login, "somePassword")

        # assert
        assert account is not None
        assert type(account.active_session) is int
        assert account.active_session >= 0
        assert self.client.logout(account)

    def test_client_login_success(self):
        # arrange
        rand_value = secrets.token_hex(6)
        login = f"loginCorrectForRelogin_{rand_value}"
        account = self.client.register(login, "somePassword")
        assert self.client.logout(account)

        # act
        account = self.client.login(login, "somePassword")

        # assert
        assert account is not None
        assert type(account.active_session) is int
        assert account.active_session >= 0
        assert self.client.logout(account)
