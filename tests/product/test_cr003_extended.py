import pytest

from campusflow.repository import SQLiteCampusFlowRepository
from campusflow.service import CampusFlowService


@pytest.fixture
def service():
    return CampusFlowService(SQLiteCampusFlowRepository())


def test_different_users_can_register_for_same_event(service):
    # AC-CR003.3: different users can still register.
    event = service.create_event("Public Event", 5, "owner-1")
    service.register(event.id, "user-1")
    service.register(event.id, "user-2")
    registrations = service.repository.list_registrations(event.id)
    assert len(registrations) == 2
    assert any(r.user_id == "user-1" for r in registrations)
    assert any(r.user_id == "user-2" for r in registrations)


def test_duplicate_registration_different_events(service):
    # Ensure uniqueness constraint is event_id + user_id, not just user_id.
    event1 = service.create_event("Event 1", 5, "owner-1")
    event2 = service.create_event("Event 2", 5, "owner-1")
    service.register(event1.id, "user-1")
    # Should succeed for a different event
    service.register(event2.id, "user-1")
    assert service.repository.has_registration(event1.id, "user-1")
    assert service.repository.has_registration(event2.id, "user-1")


def test_duplicate_registration_after_cancellation_and_re_registration(service):
    # Edge case: Register -> Cancel -> Re-register
    event = service.create_event("Workshop", 5, "owner-1")
    service.register(event.id, "user-1")
    service.cancel(event.id, "user-1")
    # Re-registration should work
    service.register(event.id, "user-1")
    assert service.repository.has_registration(event.id, "user-1")
    assert len(service.repository.list_registrations(event.id)) == 1
