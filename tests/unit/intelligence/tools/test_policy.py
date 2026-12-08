"""Deterministic tests for Stage 03.1 policy decisions."""

from datetime import UTC, datetime, timedelta

import pytest

from kosmos.intelligence.tools import (
    AuthorizationLease,
    Environment,
    OperationIdentity,
    Permission,
    PolicyEngine,
    PolicyOutcome,
    PolicyRequest,
    ResourceScope,
    ToolRisk,
)

NOW = datetime(2026, 12, 8, tzinfo=UTC)


def _request(
    *,
    environment: Environment = Environment.TEST,
    resource: str = "calc",
    risk: ToolRisk = ToolRisk.PURE,
    confirmation: bool = False,
    expiry: datetime | None = None,
    revoked: bool = False,
) -> tuple[PolicyRequest, frozenset[str]]:
    operation = OperationIdentity("tools", "calc")
    permission = Permission(
        operation,
        risk,
        frozenset({Environment.TEST}),
        ResourceScope(frozenset({"calc"})),
        confirmation,
    )
    lease = AuthorizationLease("lease-1", permission, expiry or NOW + timedelta(minutes=1))
    return (
        PolicyRequest(operation, resource, environment, risk, lease),
        frozenset({"lease-1"}) if revoked else frozenset(),
    )


def test_policy_denies_missing_lease_and_allows_exact_live_scope() -> None:
    engine = PolicyEngine()
    operation = OperationIdentity("tools", "calc")
    request = PolicyRequest(operation, "calc", Environment.TEST, ToolRisk.PURE)
    assert engine.evaluate(request, now=NOW).outcome is PolicyOutcome.DENY

    scoped, _ = _request()
    assert engine.evaluate(scoped, now=NOW).outcome is PolicyOutcome.ALLOW


@pytest.mark.parametrize(
    ("kwargs", "reason"),
    [
        ({"resource": "other"}, "scope_mismatch"),
        ({"environment": Environment.PRODUCTION}, "scope_mismatch"),
        ({"expiry": NOW}, "expired_lease"),
        ({"revoked": True}, "revoked_or_invalid_lease"),
        ({"risk": ToolRisk.SIDE_EFFECT}, "risk_not_permitted"),
    ],
)
def test_policy_denies_out_of_scope_expired_revoked_or_risky_requests(
    kwargs: dict[str, object], reason: str
) -> None:
    request, revoked = _request(**kwargs)
    decision = PolicyEngine().evaluate(request, now=NOW, revoked_lease_ids=revoked)
    assert decision.outcome is PolicyOutcome.DENY
    assert decision.reason == reason


def test_confirmation_is_required_until_trusted_confirmation_state_is_satisfied() -> None:
    request, _ = _request(confirmation=True)
    engine = PolicyEngine()
    assert engine.evaluate(request, now=NOW).outcome is PolicyOutcome.REQUIRE_CONFIRMATION
    confirmed = PolicyRequest(
        request.operation,
        request.resource,
        request.environment,
        request.risk,
        request.lease,
        confirmation_satisfied=True,
    )
    assert engine.evaluate(confirmed, now=NOW).outcome is PolicyOutcome.ALLOW


def test_scope_rejects_wildcards_and_empty_values() -> None:
    for values in (frozenset(), frozenset({"*"}), frozenset({""})):
        with pytest.raises(ValueError):
            ResourceScope(values)


def test_legacy_executor_adapter_cannot_expand_beyond_pure_allowlist() -> None:
    engine = PolicyEngine()
    assert engine.authorize_pure_tool("calculate", frozenset()).outcome is PolicyOutcome.DENY
    assert (
        engine.authorize_pure_tool("calculate", frozenset({"calculate"})).outcome
        is PolicyOutcome.ALLOW
    )
