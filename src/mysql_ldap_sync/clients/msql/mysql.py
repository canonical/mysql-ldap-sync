# Copyright 2026 Canonical Ltd.
# See LICENSE file for licensing details.

import itertools
import logging
from typing import Any, Iterator, Sequence

import mysql.connector
from mysql.connector.errors import DatabaseError

from ...models import GroupMembers
from .base import BaseMySQLClient

logger = logging.getLogger()


class DefaultMySQLExecutor:
    """Default MySQL query executor."""

    def __init__(
        self,
        host: str,
        port: str,
        database: str,
        username: str,
        password: str,
        auto_commit: bool = True,
    ):
        """Initialize the mysql-connector internal client."""
        self._connection = mysql.connector.connect(
            host=host,
            port=port,
            user=username,
            password=password,
            database=database,
            autocommit=auto_commit,
        )

    def close(self) -> None:
        """Close the mysql-connector connection."""
        self._connection.close()

    def execute_query(self, query: str, params: Sequence[Any] = ()) -> None:
        """Execute a SQL query."""
        with self._connection.cursor(dictionary=True) as cursor:
            try:
                cursor.execute(query, params)
            except DatabaseError as error:
                logger.error(error)
                self._connection.rollback()
                raise

    def fetch_results(self, query: str, params: Sequence[Any] = ()) -> list[dict]:
        """Execute a SQL query and return the results."""
        with self._connection.cursor(dictionary=True) as cursor:
            try:
                cursor.execute(query, params)
            except DatabaseError as error:
                logger.error(error)
                self._connection.rollback()
                raise
            else:
                return cursor.fetchall()


class DefaultMySQLClient(BaseMySQLClient):
    """Class to interact with an underlying MySQL instance."""

    _SYSTEM_ROLES = {
        "mysql.infoschema",
        "mysql.session",
        "mysql.sys",
    }

    def __init__(
        self,
        host: str,
        port: str,
        database: str,
        username: str,
        password: str,
        auto_commit: bool = True,
        auth_plugin: str = "authentication_ldap_simple",
    ):
        """Initialize the mysql-connector internal client."""
        self._host = host
        self._port = port
        self._database = database
        self._username = username
        self._password = password
        self._auto_commit = auto_commit
        self._auth_plugin = auth_plugin

        self._executor = DefaultMySQLExecutor(
            host=host,
            port=port,
            database=database,
            username=username,
            password=password,
            auto_commit=auto_commit,
        )

    def _create_role(self, role: str) -> None:
        """Create a role in MySQL."""
        query = "CREATE ROLE %s"

        try:
            self._executor.execute_query(query, [role])
        except DatabaseError:
            logger.error(f"Could not create role {role}")

    def _create_user(self, user: str) -> None:
        """Create a user in MySQL."""
        query = "CREATE USER %s IDENTIFIED WITH %s"

        try:
            self._executor.execute_query(query, [user, self._auth_plugin])
        except DatabaseError:
            logger.error(f"Could not create user {user}")

    def _delete_role(self, role: str) -> None:
        """Delete a role in MySQL."""
        query = "DROP ROLE %s"

        try:
            self._executor.execute_query(query, [role])
        except DatabaseError:
            logger.error(f"Could not delete role {role}")

    def _delete_user(self, user: str) -> None:
        """Delete a user in MySQL."""
        query = "DROP USER %s"

        try:
            self._executor.execute_query(query, [user])
        except DatabaseError:
            logger.error(f"Could not delete user {user}")

    def _grant_role_memberships(self, groups: list[str], users: list[str]) -> None:
        """Grant role membership to a list of users."""
        quoted_groups = ",".join(["%s"] * len(groups))
        quoted_users = ",".join(["%s"] * len(users))

        query = "GRANT {groups} TO {users}"
        query = query.format(
            groups=quoted_groups,
            users=quoted_users,
        )

        try:
            self._executor.execute_query(query, [*groups, *users])
        except DatabaseError:
            logger.error(f"Could not grant memberships to groups {groups}")

    def _revoke_role_memberships(self, groups: list[str], users: list[str]) -> None:
        """Revoke role membership from a list of users."""
        quoted_groups = ",".join(["%s"] * len(groups))
        quoted_users = ",".join(["%s"] * len(users))

        query = "REVOKE {groups} FROM {users}"
        query = query.format(
            groups=quoted_groups,
            users=quoted_users,
        )

        try:
            self._executor.execute_query(query, [*groups, *users])
        except DatabaseError:
            logger.error(f"Could not revoke memberships from groups {groups}")

    def close(self) -> None:
        """Close the mysql-connector cursor and connection."""
        self._executor.close()

    def create_user(self, user: str) -> None:
        """Create a user in MySQL."""
        self._create_user(user)

    def delete_user(self, user: str) -> None:
        """Delete a user in MySQL."""
        self._delete_user(user)

    def create_group(self, group: str) -> None:
        """Create a group in MySQL."""
        self._create_role(group)

    def delete_group(self, group: str) -> None:
        """Delete a group in MySQL."""
        self._delete_role(group)

    def grant_group_memberships(self, groups: list[str], users: list[str]) -> None:
        """Grant groups membership to a list of users."""
        if not groups or not users:
            return

        self._grant_role_memberships(groups, users)

    def revoke_group_memberships(self, groups: list[str], users: list[str]) -> None:
        """Revoke groups membership from a list of users."""
        if not groups or not users:
            return

        self._revoke_role_memberships(groups, users)

    def search_users(self, from_group: str | None = None) -> Iterator[str]:
        """Search for MySQL users."""
        if from_group:
            group_filter = "m.from_user LIKE %s"
            group_params = [from_group]
        else:
            group_filter = "m.from_user LIKE %s OR m.from_user IS NULL"
            group_params = ["%"]

        query = (
            "SELECT DISTINCT u.user AS user_name "
            "FROM mysql.user AS u "
            "LEFT JOIN mysql.role_edges AS m ON (m.to_user = u.user AND m.to_host = u.host) "
            "WHERE u.account_locked = 'N' AND ({group_filter}) AND u.plugin = %s"
        )

        query = query.format(group_filter=group_filter)
        rows = self._executor.fetch_results(query, [*group_params, self._auth_plugin])

        for row in rows:
            yield row["user_name"]

    def search_groups(self, from_user: str | None = None) -> Iterator[str]:
        """Search for MySQL groups."""
        if from_user:
            user_filter = "m.to_user LIKE %s"
            user_params = [from_user]
        else:
            user_filter = "m.to_user LIKE %s OR m.to_user IS NULL"
            user_params = ["%"]

        query = (
            "SELECT DISTINCT u.user AS group_name "
            "FROM mysql.user AS u "
            "LEFT JOIN mysql.role_edges AS m ON (m.from_user = u.user AND m.from_host = u.host) "
            "WHERE u.account_locked = 'Y' AND ({user_filter})"
        )

        query = query.format(user_filter=user_filter)
        rows = self._executor.fetch_results(query, user_params)

        for row in rows:
            group = row["group_name"]
            if group not in self._SYSTEM_ROLES:
                yield group

    def search_group_memberships(self) -> Iterator[GroupMembers]:
        """Search for MySQL group memberships."""
        query = (
            "SELECT g.user AS group_name, u.user AS user_name "
            "FROM mysql.role_edges AS m "
            "INNER JOIN mysql.user AS g ON (m.from_user = g.user AND m.from_host = g.host) "
            "INNER JOIN mysql.user AS u ON (m.to_user = u.user AND m.to_host = u.host) "
            "WHERE g.account_locked = 'Y' AND u.account_locked = 'N' "
            "ORDER BY 1, 2"
        )

        rows = self._executor.fetch_results(query)
        group_func = lambda row: row["group_name"]
        user_func = lambda row: row["user_name"]

        for group, grouped_rows in itertools.groupby(rows, group_func):
            if group not in self._SYSTEM_ROLES:
                yield GroupMembers(group=group, users=map(user_func, grouped_rows))
