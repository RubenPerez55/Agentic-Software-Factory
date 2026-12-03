import pytest

from campusflow.repository import SQLiteCampusFlowRepository
from campusflow.service import CampusFlowService


@pytest.fixture
def service():
    return CampusFlowService(SQLiteCampusFlowRepository())


def test_waitlisted_user_cancellation(service):
    # Setup: Event with 1 capacity
    event = service.create_event("Waitlist Cancel Test", 1, "owner-1")
    service.register(event.id, "active-1")
    service.register(event.id, "wait-1")
    service.register(event.id, "wait-2")

    # Cancel a waitlisted user directly
    service.cancel(event.id, "wait-1")

    # Verify wait-1 is gone
    assert service.repository.get_registration(event.id, "wait-1") is None

    # Verify wait-2 is still the first waitlisted
    regs = service.repository.list_registrations(event.id)
    waitlisted = [r for r in regs if r.status == "WAITLISTED"]
    assert len(waitlisted) == 1
    assert waitlisted[0].user_id == "wait-2"


def test_promotion_cascade_after_multiple_cancellations(service):
    # Setup: Event with 1 capacity
    event = service.create_event("Cascade Test", 1, "owner-1")
    service.register(event.id, "active-1")
    service.register(event.id, "wait-1")
    service.register(event.id, "wait-2")
    service.register(event.id, "wait-3")

    # Cancel active
    service.cancel(event.id, "active-1")
    # wait-1 promoted
    assert service.repository.get_registration(event.id, "wait-1").status == "ACTIVE"

    # Cancel newly promoted
    service.cancel(event.id, "wait-1")
    # wait-2 promoted
    assert service.repository.get_registration(event.id, "wait-2").status == "ACTIVE"
    # wait-3 remains waitlisted
    assert service.repository.get_registration(event.id, "wait-3").status == "WAITLISTED"
