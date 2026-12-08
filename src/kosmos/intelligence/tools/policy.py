"""Provider-independent, deny-by-default policy contracts for future operations."""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import Enum

from kosmos.intelligence.tools.models import ToolRisk


class Environment(str, Enum):
    """Named execution environments; environment names are never inferred from arguments."""

    DEVELOPMENT = "development"
    TEST = "test"
    PRODUCTION = "production"


class PolicyOutcome(str, Enum):
    """Stable policy outcomes; confirmation is not itself permission to execute."""

    ALLOW = "allow"
    DENY = "deny"
    REQUIRE_CONFIRMATION = "require_confirmation"


@dataclass(frozen=True, slots=True)
class OperationIdentity:
    """Trusted operation identity supplied by application code."""

    capability: str
    operation: str

    def __post_init__(self) -> None:
        if (
            not isinstance(self.capability, str)
            or not isinstance(self.operation, str)
            or not self.capability.strip()
            or not self.operation.strip()
        ):
            raise ValueError("capability and operation must be non-empty")


@dataclass(frozen=True, slots=True)
class ResourceScope:
    """Exact resource allowlist for a request; wildcard scopes are unsupported."""

    resources: frozenset[str]

    def __post_init__(self) -> None:
        if isinstance(self.resources, str):
            raise TypeError("resource scope must be a collection of exact identifiers")
        resources = frozenset(self.resources)
        if not resources or any(
            not isinstance(item, str) or not item.strip() or item == "*" for item in resources
        ):
            raise ValueError("resource scope must contain exact non-empty resource identifiers")
        object.__setattr__(self, "resources", resources)


@dataclass(frozen=True, slots=True)
class Permission:
    """Trusted grant bound to one operation, risk, environment, and resource set."""

    operation: OperationIdentity
    risk: ToolRisk
    environments: frozenset[Environment]
    scope: ResourceScope
    requires_confirmation: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.operation, OperationIdentity) or not isinstance(
            self.scope, ResourceScope
        ):
            raise TypeError("permission requires typed operation and resource scope")
        if not isinstance(self.risk, ToolRisk):
            raise TypeError("permission risk must be a ToolRisk")
        environments = frozenset(self.environments)
        if not environments or not all(isinstance(item, Environment) for item in environments):
            raise ValueError("permission requires supported environments")
        if not isinstance(self.requires_confirmation, bool):
            raise TypeError("requires_confirmation must be a boolean")
        object.__setattr__(self, "environments", environments)


@dataclass(frozen=True, slots=True)
class AuthorizationLease:
    """Immutable, bounded authorization reference; revocation is supplied by trusted state."""

    lease_id: str
    permission: Permission
    expires_at: datetime

    def __post_init__(self) -> None:
        if not isinstance(self.lease_id, str) or not self.lease_id.strip():
            raise ValueError("lease_id must be non-empty")
        if not isinstance(self.expires_at, datetime):
            raise TypeError("lease expiry must be a datetime")
        if self.expires_at.tzinfo is None:
            raise ValueError("lease expiry must be timezone-aware")
        if not isinstance(self.permission, Permission):
            raise TypeError("lease permission must be a Permission")


@dataclass(frozen=True, slots=True)
class PolicyRequest:
    """Deterministic request assembled from application-controlled execution state."""

    operation: OperationIdentity
    resource: str
    environment: Environment
    risk: ToolRisk
    lease: AuthorizationLease | None = None
    confirmation_satisfied: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.operation, OperationIdentity):
            raise TypeError("request operation must be an OperationIdentity")
        if not isinstance(self.resource, str) or not self.resource.strip():
            raise ValueError("request resource must be non-empty")
        if not isinstance(self.environment, Environment) or not isinstance(self.risk, ToolRisk):
            raise TypeError("request environment and risk must use supported enums")
        if self.lease is not None and not isinstance(self.lease, AuthorizationLease):
            raise TypeError("request lease must be an AuthorizationLease or None")
        if not isinstance(self.confirmation_satisfied, bool):
            raise TypeError("confirmation_satisfied must be a boolean")


@dataclass(frozen=True, slots=True)
class PolicyDecision:
    """Immutable decision with a stable, content-free reason code."""

    outcome: PolicyOutcome
    reason: str
    lease_id: str | None = None


class PolicyEngine:
    """Evaluate requests against trusted grants and explicit revocation state."""

    def evaluate(
        self,
        request: PolicyRequest,
        *,
        now: datetime,
        revoked_lease_ids: frozenset[str] = frozenset(),
    ) -> PolicyDecision:
        if not isinstance(request, PolicyRequest) or not isinstance(now, datetime):
            return PolicyDecision(PolicyOutcome.DENY, "invalid_request")
        if now.tzinfo is None:
            return PolicyDecision(PolicyOutcome.DENY, "invalid_request")
        if not isinstance(revoked_lease_ids, frozenset) or not all(
            isinstance(item, str) for item in revoked_lease_ids
        ):
            return PolicyDecision(PolicyOutcome.DENY, "invalid_revocation_state")
        lease = request.lease
        if lease is None:
            return PolicyDecision(PolicyOutcome.DENY, "no_authorization")
        if not isinstance(lease, AuthorizationLease) or lease.lease_id in revoked_lease_ids:
            return PolicyDecision(PolicyOutcome.DENY, "revoked_or_invalid_lease")
        if now >= lease.expires_at:
            return PolicyDecision(PolicyOutcome.DENY, "expired_lease", lease.lease_id)
        grant = lease.permission
        if (
            grant.operation != request.operation
            or request.resource not in grant.scope.resources
            or request.environment not in grant.environments
        ):
            return PolicyDecision(PolicyOutcome.DENY, "scope_mismatch", lease.lease_id)
        if request.risk is not grant.risk or request.risk is not ToolRisk.PURE:
            return PolicyDecision(PolicyOutcome.DENY, "risk_not_permitted", lease.lease_id)
        if grant.requires_confirmation and not request.confirmation_satisfied:
            return PolicyDecision(
                PolicyOutcome.REQUIRE_CONFIRMATION, "confirmation_required", lease.lease_id
            )
        return PolicyDecision(PolicyOutcome.ALLOW, "authorized", lease.lease_id)

    def authorize_pure_tool(self, tool_name: str, allowed_tools: frozenset[str]) -> PolicyDecision:
        """Adapt the existing trusted PURE-tool allowlist without expanding its authority."""

        if not isinstance(tool_name, str) or tool_name not in allowed_tools:
            return PolicyDecision(PolicyOutcome.DENY, "tool_not_allowlisted")
        now = utc_now()
        operation = OperationIdentity("intelligence.tools", tool_name)
        permission = Permission(
            operation=operation,
            risk=ToolRisk.PURE,
            environments=frozenset({Environment.DEVELOPMENT, Environment.TEST}),
            scope=ResourceScope(frozenset({tool_name})),
        )
        lease = AuthorizationLease(
            f"legacy-pure:{tool_name}", permission, now + timedelta(seconds=1)
        )
        return self.evaluate(
            PolicyRequest(operation, tool_name, Environment.DEVELOPMENT, ToolRisk.PURE, lease),
            now=now,
        )


def utc_now() -> datetime:
    """Return current aware UTC time for application composition; tests inject fixed time."""

    return datetime.now(UTC)
