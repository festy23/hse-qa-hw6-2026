from collections import deque
from threading import Lock

from ru.hse.Account import Account
from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationException import OperationException
from ru.hse.OperationResponse import OperationResponse as R


class AccountManager:
    def __init__(
        self, serv: IAuthorizationSource, server_accounts_data: IAccountDataSource
    ):
        self.exceptions_list: deque[OperationException] = deque()
        self.accounts_lock = Lock()
        self.exceptions_lock = Lock()
        self.active_accounts: dict[str, Account] = {}
        self.init(serv, server_accounts_data)

    @staticmethod
    def get_encoded_password(password: str | None = None) -> str | None:
        return f"encoded_{password}" if password else None

    def init(self, auth_source: IAuthorizationSource, data_source: IAccountDataSource):
        if hasattr(self, "server_auth_data"):
            raise OperationException(R(R.ALREADY_INITIATED))
        if auth_source is None or data_source is None:
            raise OperationException(R(R.NULL_ARGUMENT))
        self.server_auth_data = auth_source
        self.server_accounts_data = data_source

    def register(self, login: str, password: str) -> Account | None:
        return self._open_session(login, password, register=True)

    def login(self, login: str, password: str) -> Account | None:
        return self._open_session(login, password, register=False)

    def _open_session(
        self, login: str, password: str, *, register: bool
    ) -> Account | None:
        encoded = self.get_encoded_password(password)
        if not login or encoded is None:
            self.register_exception(OperationException(R(R.NULL_ARGUMENT)))
            return None

        with self.accounts_lock:
            current = self.active_accounts.get(login)
            if current is not None:
                self._record_duplicate(current, register)
                return None
            request = self.call_register if register else self.call_login
            response = request(login, encoded)
            if isinstance(response.body, Account) and response.code == R.SUCCEED:
                self.active_accounts[login] = response.body
                return response.body
            self.register_exception(OperationException(response))
            return None

    def _record_duplicate(self, account: Account, register: bool) -> None:
        error = (
            R(R.ALREADY_INITIATED)
            if register
            else R(R.ALREADY_LOGGED, account.active_session)
        )
        self.register_exception(OperationException(error))

    def _session_result(self, login: str, response: R, *, register: bool) -> R:
        if response.code == R.SUCCEED:
            session = response.body
            if type(session) is not int:
                return R(R.INCORRECT_RESPONSE, response)
            account = Account(login)
            account.active_session = session
            account.init_data_storage(self.server_accounts_data)
            return R(R.SUCCEED, account)
        errors = (
            (R.ALREADY_INITIATED,)
            if register
            else (R.NO_USER_INCORRECT_PASSWORD, R.ALREADY_LOGGED)
        )
        if response.code in (R.CONNECTION_ERROR, R.UNDEFINED_ERROR, *errors):
            return response
        return R(R.INCORRECT_RESPONSE, response)

    def call_register(self, login: str, password: str) -> R:
        result = self.server_auth_data.register(login, password)
        return self._session_result(login, result, register=True)

    def call_login(self, login: str, password: str) -> R:
        result = self.server_auth_data.login(login, password)
        return self._session_result(login, result, register=False)

    def call_logout(self, account: Account) -> R:
        session = account.get_active_session()
        if session is None:
            return R(R.NOT_LOGGED)
        result = self.server_auth_data.logout(account.get_login(), session)
        if result.code in (
            R.SUCCEED,
            R.CONNECTION_ERROR,
            R.UNDEFINED_ERROR,
            R.NOT_LOGGED,
            R.INCORRECT_SESSION,
        ):
            return result
        return R(R.INCORRECT_RESPONSE, result)

    def logout(self, account: Account) -> bool:
        if not account or not account.get_login():
            self.register_exception(OperationException(R(R.NULL_ARGUMENT)))
            return False
        with self.accounts_lock:
            login = account.get_login()
            current = self.active_accounts.get(login)
            if current is None:
                self.register_exception(OperationException(R(R.NOT_LOGGED)))
                return False
            result = self.call_logout(current)
            if result.code == R.SUCCEED:
                del self.active_accounts[login]
                return True
            self.register_exception(OperationException(result))
            return False

    def register_exception(self, exception: OperationException) -> None:
        with self.exceptions_lock:
            self.exceptions_list.append(exception)

    def get_exceptions(self) -> list[OperationException]:
        with self.exceptions_lock:
            return list(self.exceptions_list)
