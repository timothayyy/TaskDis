import pytest

from app.domains.enums import ExecutionStatus
from app.domains.execution_state_machine import (
    can_transition,
    is_terminal,
    validate_transition,
)

VALID_TRANSITIONS: set[tuple[ExecutionStatus, ExecutionStatus]] = {
    (ExecutionStatus.PENDING, ExecutionStatus.QUEUED),
    (ExecutionStatus.PENDING, ExecutionStatus.CANCELLED),
    (ExecutionStatus.QUEUED, ExecutionStatus.RUNNING),
    (ExecutionStatus.QUEUED, ExecutionStatus.CANCELLED),
    (ExecutionStatus.RUNNING, ExecutionStatus.COMPLETED),
    (ExecutionStatus.RUNNING, ExecutionStatus.FAILED),
    (ExecutionStatus.RUNNING, ExecutionStatus.TIMED_OUT),
    (ExecutionStatus.RUNNING, ExecutionStatus.CANCELLED),
}

TERMINAL_STATES: set[ExecutionStatus] = {
    ExecutionStatus.COMPLETED,
    ExecutionStatus.FAILED,
    ExecutionStatus.TIMED_OUT,
    ExecutionStatus.CANCELLED,
}

INVALID_TRANSITIONS: list[tuple[ExecutionStatus, ExecutionStatus]] = [
    (current, target)
    for current in ExecutionStatus
    for target in ExecutionStatus
    if (current, target) not in VALID_TRANSITIONS
]

NON_TERMINAL_STATES: list[ExecutionStatus] = [
    status for status in ExecutionStatus if status not in TERMINAL_STATES
]


@pytest.mark.parametrize(("current", "target"), sorted(VALID_TRANSITIONS))
def test_can_transition_returns_true_for_valid_edges(
    current: ExecutionStatus, target: ExecutionStatus
) -> None:
    assert can_transition(current, target) is True


@pytest.mark.parametrize(("current", "target"), INVALID_TRANSITIONS)
def test_can_transition_returns_false_for_invalid_edges(
    current: ExecutionStatus, target: ExecutionStatus
) -> None:
    assert can_transition(current, target) is False


@pytest.mark.parametrize(("current", "target"), sorted(VALID_TRANSITIONS))
def test_validate_transition_succeeds_for_valid_edges(
    current: ExecutionStatus, target: ExecutionStatus
) -> None:
    validate_transition(current, target)


@pytest.mark.parametrize(("current", "target"), INVALID_TRANSITIONS)
def test_validate_transition_raises_for_invalid_edges(
    current: ExecutionStatus, target: ExecutionStatus
) -> None:
    with pytest.raises(ValueError, match=f"{current} to {target}"):
        validate_transition(current, target)


@pytest.mark.parametrize("status", sorted(TERMINAL_STATES))
def test_is_terminal_true_for_terminal_states(status: ExecutionStatus) -> None:
    assert is_terminal(status) is True


@pytest.mark.parametrize("status", NON_TERMINAL_STATES)
def test_is_terminal_false_for_non_terminal_states(status: ExecutionStatus) -> None:
    assert is_terminal(status) is False


@pytest.mark.parametrize("status", sorted(TERMINAL_STATES))
def test_terminal_states_have_no_outgoing_transitions(status: ExecutionStatus) -> None:
    for target in ExecutionStatus:
        assert can_transition(status, target) is False
