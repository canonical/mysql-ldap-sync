# Copyright 2026 Canonical Ltd.
# See LICENSE file for licensing details.

from dataclasses import dataclass


@dataclass
class GroupMatch:
    """Class to store the LDAP - MySQL group match information."""

    name: str
    exists_in_ldap: bool
    exists_in_msql: bool

    @property
    def should_create(self) -> bool:
        """Whether the group must be created in MySQL."""
        return self.exists_in_ldap and not self.exists_in_msql

    @property
    def should_delete(self) -> bool:
        """Whether the group must be deleted from MySQL."""
        return not self.exists_in_ldap and self.exists_in_msql

    @property
    def should_keep(self) -> bool:
        """Whether the group must be preserved in MySQL."""
        return self.exists_in_ldap and self.exists_in_msql


@dataclass
class GroupMembershipMatch:
    """Class to store the LDAP - MySQL group membership match information."""

    user_name: str
    group_name: str
    exists_in_ldap: bool
    exists_in_msql: bool

    @property
    def should_grant(self) -> bool:
        """Whether the group membership must be granted in MySQL."""
        return self.exists_in_ldap and not self.exists_in_msql

    @property
    def should_revoke(self) -> bool:
        """Whether the group membership must be revoked from MySQL."""
        return not self.exists_in_ldap and self.exists_in_msql

    @property
    def should_keep(self) -> bool:
        """Whether the group membership must be preserved in MySQL."""
        return self.exists_in_ldap and self.exists_in_msql
