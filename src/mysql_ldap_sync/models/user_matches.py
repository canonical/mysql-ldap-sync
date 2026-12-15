# Copyright 2026 Canonical Ltd.
# See LICENSE file for licensing details.

from dataclasses import dataclass


@dataclass
class UserMatch:
    """Class to store the LDAP - MySQL user match information."""

    name: str
    exists_in_ldap: bool
    exists_in_msql: bool

    @property
    def should_create(self) -> bool:
        """Whether the user must be created in MySQL."""
        return self.exists_in_ldap and not self.exists_in_msql

    @property
    def should_delete(self) -> bool:
        """Whether the user must be deleted from MySQL."""
        return not self.exists_in_ldap and self.exists_in_msql

    @property
    def should_keep(self) -> bool:
        """Whether the user must be preserved in MySQL."""
        return self.exists_in_ldap and self.exists_in_msql
