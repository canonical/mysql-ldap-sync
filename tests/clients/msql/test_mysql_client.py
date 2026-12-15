# Copyright 2026 Canonical Ltd.
# See LICENSE file for licensing details.

import os

import pytest

from mysql_ldap_sync.clients import DefaultMySQLClient
from mysql_ldap_sync.models import GroupMembers


@pytest.mark.integration
class TestDefaultMySQLClient:
    """Class to group all the default MySQLClient tests."""

    @pytest.fixture(scope="class")
    def client(self):
        """Client object to be used throughout the tests."""
        client = DefaultMySQLClient(
            host="0.0.0.0",
            port="3306",
            database=os.environ["MYSQL_DATABASE"],
            username=os.environ["MYSQL_USERNAME"],
            password=os.environ["MYSQL_PASSWORD"],
            auto_commit=False,
            auth_plugin="authentication_ldap_simple",
        )

        client.create_user("user_1")
        client.create_user("user_2")
        client.create_user("user_3")

        client.create_group("group_1")
        client.create_group("group_2")
        client.create_group("group_3")

        client.grant_group_memberships(["group_1"], ["user_1", "user_2"])
        client.grant_group_memberships(["group_2"], ["user_2", "user_3"])
        client.grant_group_memberships(["group_3"], ["group_1"])

        yield client

        client.close()

    @pytest.fixture(scope="class")
    def client_user(self):
        """Client username to be used throughout the tests."""
        return os.environ["MYSQL_USERNAME"]

    def test_create_user(self, client: DefaultMySQLClient):
        """Test the create_user functionality."""
        client.create_user("john")

        users = client.search_users()
        users = list(users)
        assert "john" in users

    def test_delete_user(self, client: DefaultMySQLClient):
        """Test the delete_user functionality."""
        user_name = "user_deleted_without_ownership"

        client.create_user(user_name)
        client.delete_user(user_name)

        users = client.search_users()
        users = list(users)
        assert user_name not in users

    def test_create_group(self, client: DefaultMySQLClient):
        """Test the create_user functionality."""
        client.create_group("group_rw")

        groups = client.search_groups()
        groups = list(groups)
        assert "group_rw" in groups

    def test_delete_group(self, client: DefaultMySQLClient):
        """Test the delete_group functionality."""
        group_name = "group_deleted_without_ownership"

        client.create_group(group_name)
        client.delete_group(group_name)

        groups = client.search_groups()
        groups = list(groups)
        assert group_name not in groups

    def test_grant_group_memberships(self, client: DefaultMySQLClient):
        """Test the grant_group_membership functionality."""
        user_name = "user_grant"
        group_name = "group_grant"

        client.create_user(user_name)
        client.create_group(group_name)
        client.grant_group_memberships([group_name], [user_name])

        users = client.search_users(from_group=group_name)
        users = list(users)
        assert user_name in users

        client.delete_user(user_name)
        client.delete_group(group_name)

    def test_grant_group_memberships_empty(self, client: DefaultMySQLClient):
        """Test the grant_group_membership functionality with empty lists."""
        client.grant_group_memberships([], [])

    def test_revoke_group_memberships(self, client: DefaultMySQLClient):
        """Test the revoke_group_membership functionality."""
        user_name = "user_revoke"
        group_name = "group_revoke"

        client.create_user(user_name)
        client.create_group(group_name)
        client.grant_group_memberships([group_name], [user_name])
        client.revoke_group_memberships([group_name], [user_name])

        users = client.search_users(from_group=group_name)
        users = list(users)
        assert user_name not in users

        client.delete_user(user_name)
        client.delete_group(group_name)

    def test_revoke_group_memberships_empty(self, client: DefaultMySQLClient):
        """Test the revoke_group_membership functionality with empty lists."""
        client.revoke_group_memberships([], [])

    def test_search_users_scoped(self, client: DefaultMySQLClient):
        """Test the search_users functionality from a group."""
        users = client.search_users(from_group="group_1")
        users = list(users)

        assert "user_1" in users
        assert "user_2" in users
        assert "user_3" not in users
        assert len(users) == len(set(users))

    def test_search_users_unscoped(self, client: DefaultMySQLClient):
        """Test the search_users functionality from any group."""
        users = client.search_users()
        users = list(users)

        assert "user_1" in users
        assert "user_2" in users
        assert "user_3" in users
        assert len(users) == len(set(users))

    def test_search_groups_scoped(self, client: DefaultMySQLClient):
        """Test the search_groups functionality from a user."""
        groups = client.search_groups(from_user="user_2")
        groups = list(groups)

        assert "group_1" in groups
        assert "group_2" in groups
        assert "group_3" not in groups
        assert len(groups) == len(set(groups))

    def test_search_groups_unscoped(self, client: DefaultMySQLClient):
        """Test the search_groups functionality from any user."""
        groups = client.search_groups()
        groups = list(groups)

        assert "group_1" in groups
        assert "group_2" in groups
        assert "group_3" in groups
        assert len(groups) == len(set(groups))

    def test_search_group_memberships(self, client: DefaultMySQLClient):
        """Test the search_group_memberships functionality."""
        memberships = client.search_group_memberships()
        memberships = [GroupMembers(m.group, list(m.users)) for m in memberships]

        assert GroupMembers("group_1", ["user_1", "user_2"]) in memberships
        assert GroupMembers("group_2", ["user_2", "user_3"]) in memberships
        assert GroupMembers("group_3", ["group_1"]) not in memberships
