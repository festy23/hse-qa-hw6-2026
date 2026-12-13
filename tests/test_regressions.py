from unittest.mock import Mock, patch

import pytest
import requests

from ru.hse.Account import Account
from ru.hse.OperationException import OperationException
from ru.hse.OperationResponse import OperationResponse as R
from ru.hse.client.AccountManager import AccountManager
from ru.hse.client.ApiClient import ApiClient
from ru.hse.client.Client import Client


def test_zero_is_a_valid_session():
    auth = Mock()
    auth.register.return_value = R(R.SUCCEED, 0)
    auth.logout.return_value = R(R.SUCCEED)
    client = Client(auth, Mock())
    account = client.register("first", "demo")
    assert account.active_session == 0
    assert client.logout(account)
    auth.logout.assert_called_once_with("first", 0)
    assert not client.get_account_manager().active_accounts


@pytest.mark.parametrize("session", [False, "1", None, 2.5])
def test_bad_session_not_cached(session):
    auth = Mock()
    auth.login.return_value = R(R.SUCCEED, session)
    manager = AccountManager(auth, Mock())
    assert manager.login("demo", "demo") is None
    assert manager.get_exceptions()[0].response.code == R.INCORRECT_RESPONSE
    assert not manager.active_accounts


def test_unknown_logout_preserves_context():
    auth = Mock()
    auth.login.return_value = R(R.SUCCEED, 42)
    auth.logout.return_value = R(999)
    manager = AccountManager(auth, Mock())
    account = manager.login("demo", "demo")
    assert not manager.logout(account)
    error = manager.get_exceptions()[0]
    assert error.response.code == R.INCORRECT_RESPONSE
    assert error.response.body is auth.logout.return_value
    assert manager.active_accounts["demo"] is account


def test_duplicate_registration():
    auth = Mock()
    auth.register.return_value = R(R.SUCCEED, 1)
    manager = AccountManager(auth, Mock())
    assert manager.register("demo", "demo") is not None
    assert manager.register("demo", "demo") is None
    assert manager.get_exceptions()[0].response.code == R.ALREADY_INITIATED
    auth.register.assert_called_once_with("demo", "encoded_demo")


def test_account_rejects_nonnumeric_balance():
    account = Account("demo")
    data = Mock()
    account.init_data_storage(data)
    account.active_session = 0
    data.get_balance.return_value = R(R.SUCCEED, "10.0")
    assert account.get_balance().code == R.INCORRECT_RESPONSE


@pytest.mark.parametrize("text", ["0", "0|1|left|right", "4|3|5|1|nested"])
def test_response_round_trip(text):
    assert R.from_string(text).to_result_string() == text


@pytest.mark.parametrize("text", ["-1", "invalid", "0|2|a", "0|7|test", "0|1"])
def test_response_malformed(text):
    result = R.from_string(text)
    assert result.code == R.UNDEFINED_ERROR
    assert result.body == text


def test_response_text_for_exception():
    error = OperationException(R(R.CONNECTION_ERROR, "offline"))
    assert str(error) == "No connection to server[offline]"
    assert error.to_result_string() == "11|1|offline"


@pytest.mark.parametrize("method", ["deposit", "withdraw"])
def test_http_balance_requests(method):
    api = ApiClient("https://example.invalid/")
    with patch("requests.post") as post:
        post.return_value.text = "0"
        assert getattr(api, method)("demo", 0, 3.5).code == R.SUCCEED
        post.assert_called_once_with(
            f"https://example.invalid/account/{method}",
            json={"login": "demo", "session": 0, "amount": 3.5},
            timeout=(3.05, 10),
        )
        post.return_value.raise_for_status.assert_called_once()


@pytest.mark.parametrize(
    ("error", "code"),
    [
        (requests.ConnectionError, R.CONNECTION_ERROR),
        (requests.Timeout, R.UNDEFINED_ERROR),
    ],
)
def test_network_failure(error, code):
    with patch("requests.post", side_effect=error):
        assert (
            ApiClient("https://example.invalid").withdraw("demo", 2, 1.0).code == code
        )


def test_ping_retries_with_fixed_arguments():
    module = "ru.hse.client.ApiClient"
    with (
        patch(module + ".which", return_value="/usr/bin/ping"),
        patch(module + ".socket.gethostbyname", return_value="127.0.0.1"),
        patch(module + ".subprocess.Popen") as popen,
    ):
        popen.return_value.__enter__.return_value.wait.side_effect = [1, 0]
        assert ApiClient("https://example.invalid").ping("localhost", 1)
        assert popen.call_count == 2
        popen.assert_called_with(["/usr/bin/ping", "-c", "1", "127.0.0.1"])
