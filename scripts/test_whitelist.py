"""Mock reads side_effect on each call. Pytest runs setup_client before each test."""

from unittest.mock import Mock

from TestServerClientSystem import TestServerClientSystem

Mock.side_effect
TestServerClientSystem.setup_client
