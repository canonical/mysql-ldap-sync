# Copyright 2026 Canonical Ltd.
# See LICENSE file for licensing details.

from typing import (
    Iterable,
    Iterator,
)

from .models.group_matches import GroupMatch, GroupMembershipMatch
from .models.group_members import GroupMembers
from .models.user_matches import UserMatch


class DefaultMatcher:
    """Class to match LDAP and MySQL entities."""

    @staticmethod
    def match_users(
        ldap_users: Iterable[str],
        msql_users: Iterable[str],
    ) -> Iterator[UserMatch]:
        """Generate match objects for the users."""
        ldap_users = set(ldap_users)
        msql_users = set(msql_users)

        for user in ldap_users | msql_users:
            yield UserMatch(
                name=user,
                exists_in_ldap=(user in ldap_users),
                exists_in_msql=(user in msql_users),
            )

    @staticmethod
    def match_groups(
        ldap_groups: Iterable[str],
        msql_groups: Iterable[str],
    ) -> Iterator[GroupMatch]:
        """Generate match objects for the groups."""
        ldap_groups = set(ldap_groups)
        msql_groups = set(msql_groups)

        for group in ldap_groups | msql_groups:
            yield GroupMatch(
                name=group,
                exists_in_ldap=(group in ldap_groups),
                exists_in_msql=(group in msql_groups),
            )

    @staticmethod
    def match_group_memberships(
        ldap_memberships: Iterable[GroupMembers],
        msql_memberships: Iterable[GroupMembers],
    ) -> Iterator[GroupMembershipMatch]:
        """Generate match objects for the group memberships."""
        ldap_memberships = {m.group: set(m.users) for m in ldap_memberships}
        msql_memberships = {m.group: set(m.users) for m in msql_memberships}

        groups = ldap_memberships.keys() | msql_memberships.keys()

        for group in groups:
            ldap_users = ldap_memberships.get(group, set())
            msql_users = msql_memberships.get(group, set())

            for user in ldap_users | msql_users:
                yield GroupMembershipMatch(
                    user_name=user,
                    group_name=group,
                    exists_in_ldap=(user in ldap_users),
                    exists_in_msql=(user in msql_users),
                )
