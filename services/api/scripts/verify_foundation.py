"""Post-seed verification smoke tests for ADX OS v0.3 database foundation."""

from __future__ import annotations

import asyncio
import inspect
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import delete, func, select, text
from sqlalchemy.exc import IntegrityError

# Ensure services/api is importable when invoked directly
API_ROOT = Path(__file__).resolve().parents[1]
if str(API_ROOT) not in sys.path:
    sys.path.insert(0, str(API_ROOT))

from app.db.seed.catalog import (  # noqa: E402
    BASELINE_DEPARTMENTS,
    BASELINE_ROLES,
    GLOBAL_PERMISSIONS,
    INITIAL_ORGANISATION,
)
from app.db.seed.foundation import run_foundation_seed, seed_foundation  # noqa: E402
from app.db.session import dispose_engine, get_async_engine, get_session_factory  # noqa: E402
from app.models.audit import AuditLog  # noqa: E402
from app.models.organisation import Department, Organisation  # noqa: E402
from app.models.rbac import Permission, Role, RolePermission, UserRole  # noqa: E402
from app.models.user import OrganisationMembership, User  # noqa: E402
from app.repositories.audit_log import AuditLogRepository  # noqa: E402


async def verify_inventory() -> uuid.UUID:
    """Verify exact seeded counts and zero employee accounts."""
    session_factory = get_session_factory()
    async with session_factory() as session:
        org = (
            await session.execute(
                select(Organisation).where(
                    Organisation.code == INITIAL_ORGANISATION.code
                )
            )
        ).scalar_one()
        assert org.name == INITIAL_ORGANISATION.name

        dept_count = (
            await session.execute(
                select(func.count(Department.id)).where(
                    Department.organisation_id == org.id
                )
            )
        ).scalar_one()
        role_count = (
            await session.execute(
                select(func.count(Role.id)).where(Role.organisation_id == org.id)
            )
        ).scalar_one()
        perm_count = (
            await session.execute(select(func.count(Permission.id)))
        ).scalar_one()

        owner_role = (
            await session.execute(
                select(Role).where(
                    Role.organisation_id == org.id,
                    Role.code == "OWNER_DIRECTOR",
                )
            )
        ).scalar_one()
        owner_perm_count = (
            await session.execute(
                select(func.count(RolePermission.id)).where(
                    RolePermission.organisation_id == org.id,
                    RolePermission.role_id == owner_role.id,
                )
            )
        ).scalar_one()

        user_count = (await session.execute(select(func.count(User.id)))).scalar_one()
        membership_count = (
            await session.execute(select(func.count(OrganisationMembership.id)))
        ).scalar_one()

        audit_logs = await AuditLogRepository.list_by_organisation(
            session,
            organisation_id=org.id,
            limit=10,
        )
        system_seed_logs = [
            log
            for log in audit_logs
            if log.action == "seed.foundation.executed"
            and log.actor_type == "system"
            and log.actor_membership_id is None
        ]

        assert dept_count == len(BASELINE_DEPARTMENTS), f"Expected 8 depts, got {dept_count}"
        assert role_count == len(BASELINE_ROLES), f"Expected 7 roles, got {role_count}"
        assert perm_count == len(GLOBAL_PERMISSIONS), f"Expected 46 perms, got {perm_count}"
        assert owner_perm_count == len(GLOBAL_PERMISSIONS), (
            f"Expected 46 owner perms, got {owner_perm_count}"
        )
        assert user_count == 0, f"Expected 0 users, got {user_count}"
        assert membership_count == 0, f"Expected 0 memberships, got {membership_count}"
        assert len(system_seed_logs) >= 1, "Missing system seed audit log entry"

        print(
            "INVENTORY_PASS:",
            {
                "organisations": 1,
                "departments": dept_count,
                "roles": role_count,
                "permissions": perm_count,
                "owner_director_role_permissions": owner_perm_count,
                "users": user_count,
                "memberships": membership_count,
                "system_audit_logs": len(system_seed_logs),
            },
        )
        return org.id


async def verify_idempotency_and_manual_preservation(adg_id: uuid.UUID) -> None:
    """Re-run seed to confirm 0 created records and preservation of manual edits."""
    rerun_report = await run_foundation_seed()
    assert rerun_report.total_created() == 0, (
        f"Expected 0 newly created records on rerun, got {rerun_report.created}"
    )
    assert rerun_report.skipped_existing.organisations == 1
    assert rerun_report.skipped_existing.departments == 8
    assert rerun_report.skipped_existing.roles == 7
    assert rerun_report.skipped_existing.permissions == 46
    assert rerun_report.skipped_existing.role_permissions == 46

    # Verify manual modification is preserved during a simulated rerun (rolled back)
    session_factory = get_session_factory()
    async with session_factory() as session:
        async with session.begin():
            dept = (
                await session.execute(
                    select(Department).where(
                        Department.organisation_id == adg_id,
                        Department.code == "SALES",
                    )
                )
            ).scalar_one()
            dept.name = "Sales (Manual Custom Name)"
            await session.flush()

            await seed_foundation(session)

            refreshed = (
                await session.execute(
                    select(Department).where(Department.id == dept.id)
                )
            ).scalar_one()
            assert refreshed.name == "Sales (Manual Custom Name)"
            await session.rollback()

    print("IDEMPOTENCY_AND_PRESERVATION_PASS")


async def verify_tenant_isolation(adg_id: uuid.UUID) -> None:
    """Confirm PostgreSQL composite FKs reject cross-organisation links."""
    session_factory = get_session_factory()
    async with session_factory() as session:
        async with session.begin():
            adg_dept = (
                await session.execute(
                    select(Department).where(
                        Department.organisation_id == adg_id,
                        Department.code == "SALES",
                    )
                )
            ).scalar_one()
            adg_role = (
                await session.execute(
                    select(Role).where(
                        Role.organisation_id == adg_id,
                        Role.code == "OWNER_DIRECTOR",
                    )
                )
            ).scalar_one()

            other_org = Organisation(
                code="SMK",
                name="Smoke Isolation Org",
                slug="smoke-isolation-org",
            )
            session.add(other_org)
            await session.flush()

            smoke_user = User(
                email="smoke-isolation@example.invalid",
                full_name="Smoke Test User",
            )
            session.add(smoke_user)
            await session.flush()

            now = datetime.now(timezone.utc)
            other_membership = OrganisationMembership(
                organisation_id=other_org.id,
                user_id=smoke_user.id,
                status="active",
                invited_at=now,
                joined_at=now,
            )
            session.add(other_membership)
            await session.flush()

            adg_dept_id = adg_dept.id
            adg_role_id = adg_role.id
            other_org_id = other_org.id
            other_membership_id = other_membership.id

            # 1. Cross-org department assignment must fail
            try:
                async with session.begin_nested():
                    await session.execute(
                        text(
                            "UPDATE organisation_memberships "
                            "SET department_id = :dept_id "
                            "WHERE id = :membership_id"
                        ),
                        {
                            "dept_id": adg_dept_id,
                            "membership_id": other_membership_id,
                        },
                    )
                raise AssertionError("Cross-org department assignment unexpectedly succeeded")
            except IntegrityError:
                pass

            # 2. Cross-org role assignment must fail
            try:
                async with session.begin_nested():
                    session.add(
                        UserRole(
                            organisation_id=other_org_id,
                            membership_id=other_membership_id,
                            role_id=adg_role_id,
                        )
                    )
                    await session.flush()
                raise AssertionError("Cross-org role assignment unexpectedly succeeded")
            except IntegrityError:
                pass

            # 3. Cross-org audit actor attribution must fail
            try:
                async with session.begin_nested():
                    session.add(
                        AuditLog(
                            organisation_id=adg_id,
                            actor_type="user",
                            actor_membership_id=other_membership_id,
                            action="smoke.cross_org_audit",
                            entity_type="organisation",
                        )
                    )
                    await session.flush()
                raise AssertionError("Cross-org audit actor unexpectedly succeeded")
            except IntegrityError:
                pass

            # 4. actor_type='user' without actor_membership_id must fail DB constraint
            try:
                async with session.begin_nested():
                    session.add(
                        AuditLog(
                            organisation_id=adg_id,
                            actor_type="user",
                            actor_membership_id=None,
                            action="smoke.invalid_actor",
                            entity_type="organisation",
                        )
                    )
                    await session.flush()
                raise AssertionError("Null actor_membership_id for user unexpectedly succeeded")
            except IntegrityError:
                pass

            await session.rollback()

    print("TENANT_ISOLATION_PASS")


async def verify_updated_at_triggers(adg_id: uuid.UUID) -> None:
    """Verify BEFORE UPDATE set_updated_at triggers on all 5 mutable tables."""
    engine = get_async_engine()

    # Wait briefly so transaction now() advances past seed commit timestamp
    await asyncio.sleep(0.03)

    # 1-3: Test existing seeded rows (organisations, departments, roles) inside rolled-back tx
    async with engine.connect() as conn:
        org_res = (
            await conn.execute(
                text(
                    "UPDATE organisations SET name = name "
                    "WHERE id = :org_id "
                    "RETURNING created_at, updated_at"
                ),
                {"org_id": adg_id},
            )
        ).one()
        assert org_res.updated_at > org_res.created_at, "organisations trigger failed"

        dept_res = (
            await conn.execute(
                text(
                    "UPDATE departments SET name = name "
                    "WHERE organisation_id = :org_id AND code = 'SALES' "
                    "RETURNING created_at, updated_at"
                ),
                {"org_id": adg_id},
            )
        ).one()
        assert dept_res.updated_at > dept_res.created_at, "departments trigger failed"

        role_res = (
            await conn.execute(
                text(
                    "UPDATE roles SET name = name "
                    "WHERE organisation_id = :org_id AND code = 'OWNER_DIRECTOR' "
                    "RETURNING created_at, updated_at"
                ),
                {"org_id": adg_id},
            )
        ).one()
        assert role_res.updated_at > role_res.created_at, "roles trigger failed"

        await conn.rollback()

    # 4-5: Test users and organisation_memberships across two committed transactions, then clean up
    session_factory = get_session_factory()
    smoke_user_id: uuid.UUID | None = None
    smoke_membership_id: uuid.UUID | None = None
    try:
        async with session_factory() as session:
            async with session.begin():
                user = User(
                    email="smoke-trigger@example.invalid",
                    full_name="Smoke Trigger Check",
                )
                session.add(user)
                await session.flush()

                now = datetime.now(timezone.utc)
                membership = OrganisationMembership(
                    organisation_id=adg_id,
                    user_id=user.id,
                    status="invited",
                    invited_at=now,
                )
                session.add(membership)
                await session.flush()
                smoke_user_id = user.id
                smoke_membership_id = membership.id
                user_created_at = user.created_at
                memb_created_at = membership.created_at

        await asyncio.sleep(0.03)

        async with session_factory() as session:
            async with session.begin():
                user_res = (
                    await session.execute(
                        text(
                            "UPDATE users SET full_name = 'Smoke Trigger Updated' "
                            "WHERE id = :user_id "
                            "RETURNING created_at, updated_at"
                        ),
                        {"user_id": smoke_user_id},
                    )
                ).one()
                assert user_res.updated_at > user_created_at, "users trigger failed"

                memb_res = (
                    await session.execute(
                        text(
                            "UPDATE organisation_memberships "
                            "SET status = 'active', joined_at = now() "
                            "WHERE id = :membership_id "
                            "RETURNING created_at, updated_at"
                        ),
                        {"membership_id": smoke_membership_id},
                    )
                ).one()
                assert memb_res.updated_at > memb_created_at, (
                    "organisation_memberships trigger failed"
                )
    finally:
        if smoke_membership_id is not None or smoke_user_id is not None:
            async with session_factory() as session:
                async with session.begin():
                    if smoke_membership_id is not None:
                        await session.execute(
                            delete(OrganisationMembership).where(
                                OrganisationMembership.id == smoke_membership_id
                            )
                        )
                    if smoke_user_id is not None:
                        await session.execute(
                            delete(User).where(User.id == smoke_user_id)
                        )

    print("TRIGGERS_PASS: all 5 updated_at triggers verified")


def verify_audit_repository_guardrails() -> None:
    """Confirm AuditLogRepository is append-only and requires organisation_id."""
    forbidden = ("update", "patch", "delete", "remove", "bulk_update")
    members = [name for name in dir(AuditLogRepository) if not name.startswith("_")]
    for bad in forbidden:
        assert all(bad not in name.lower() for name in members), (
            f"Forbidden mutation method found on AuditLogRepository: {members}"
        )

    for reader in ("get_by_id", "list_by_organisation", "list_by_entity"):
        sig = inspect.signature(getattr(AuditLogRepository, reader))
        assert "organisation_id" in sig.parameters, (
            f"{reader} must require organisation_id"
        )

    print("AUDIT_REPOSITORY_GUARDRAILS_PASS:", members)


async def main() -> None:
    try:
        verify_audit_repository_guardrails()
        adg_id = await verify_inventory()
        await verify_idempotency_and_manual_preservation(adg_id)
        await verify_tenant_isolation(adg_id)
        await verify_updated_at_triggers(adg_id)
        # Final inventory check ensures no temporary rows were left behind
        await verify_inventory()
        print("ALL_FOUNDATION_SMOKE_TESTS_PASSED")
    finally:
        await dispose_engine()


if __name__ == "__main__":
    asyncio.run(main())
