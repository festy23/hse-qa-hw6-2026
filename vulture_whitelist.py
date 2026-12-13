"""Tests call these methods outside the directory Vulture scans."""

from ru.hse.client.ApiClient import ApiClient
from ru.hse.client.Client import Client

Client.get_account_manager
ApiClient.ping
