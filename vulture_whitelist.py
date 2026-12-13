"""Public client entry points called by external consumers and the tests."""
from ru.hse.client.ApiClient import ApiClient
from ru.hse.client.Client import Client

Client.get_account_manager
ApiClient.ping
