import pytest

from campusflow.errors import (
    AuthorizationError,
    EventNotFoundError,
    InvalidEventError,
    RegistrationNotFoundError,
)
from campusflow.repository import SQLiteCampusFlowRepository
from campusflow.service import CampusFlowService


@pytest.fixture
def service():
    return CampusFlowService(SQLiteCampusFlowRepository())


def test_create_and_list_event(service):
    event = service.create_event("AI Meetup", 2, "prof-1")
    assert event.id == 1
    assert service.list_events() == [event]


def test_event_capacity_must_be_positive(service):
    with pytest.raises(InvalidEventError):
        service.create_event("Invalid", 0, "prof-1")


def test_update_event_as_owner(service):
    event = service.create_event("AI Meetup", 2, "prof-1")
    updated = service.update_event(event.id, "prof-1", "USER", "Updated Title", 5)
    assert updated.title == "Updated Title"
    assert updated.capacity == 5


def test_update_event_as_admin(service):
    event = service.create_event("AI Meetup", 2, "prof-1")
    updated = service.update_event(event.id, "admin-user", "ADMIN", "Admin Title", 10)
    assert updated.title == "Admin Title"
    assert updated.capacity == 10


def test_update_event_as_admin_with_empty_actor_id_fails(service):
    event = service.create_event("AI Meetup", 2, "prof-1")
    with pytest.raises(AuthorizationError):
        service.update_event(event.id, None, "ADMIN", "Admin Title", 10)
    with pytest.raises(AuthorizationError):
        service.update_event(event.id, "", "ADMIN", "Admin Title", 10)
    with pytest.raises(AuthorizationError):
        service.update_event(event.id, "   ", "ADMIN", "Admin Title", 10)


def test_update_event_as_non_owner_fails(service):
    event = service.create_event("AI Meetup", 2, "prof-1")
    with pytest.raises(AuthorizationError):
        service.update_event(event.id, "student-1", "USER", "Hacker Title", 10)


def test_update_event_as_anonymous_fails(service):
    event = service.create_event("AI Meetup", 2, "prof-1")
    with pytest.raises(AuthorizationError):
        service.update_event(event.id, None, None, "Anon Title", 10)


def test_update_event_invalid_capacity(service):
    event = service.create_event("AI Meetup", 2, "prof-1")
    with pytest.raises(InvalidEventError):
        service.update_event(event.id, "prof-1", "USER", "Title", 0)


def test_register_when_space_is_available(service):
    event = service.create_event("Bachata Tech", 2, "owner-1")
    registration = service.register(event.id, "student-1")
    assert registration.user_id == "student-1"
    assert registration.status == "ACTIVE"


def test_registration_rejects_unknown_event(service):
    with pytest.raises(EventNotFoundError):
        service.register(999, "student-1")


def test_registration_waitlisted_when_event_full(service):
    event = service.create_event("Small Event", 1, "owner-1")
    reg1 = service.register(event.id, "student-1")
    assert reg1.status == "ACTIVE"

    reg2 = service.register(event.id, "student-2")
    assert reg2.status == "WAITLISTED"


def test_waitlist_fifo_order(service):
    event = service.create_event("Limited Event", 1, "owner-1")
    service.register(event.id, "student-1")  # ACTIVE
    service.register(event.id, "student-2")  # WAITLISTED 1
    service.register(event.id, "student-3")  # WAITLISTED 2

    regs = service.repository.list_registrations(event.id)
    assert regs[0].user_id == "student-1"
    assert regs[0].status == "ACTIVE"
    assert regs[1].user_id == "student-2"
    assert regs[1].status == "WAITLISTED"
    assert regs[2].user_id == "student-3"
    assert regs[2].status == "WAITLISTED"


def test_cancellation_promotes_first_waiting_user(service):
    event = service.create_event("Promo Event", 1, "owner-1")
    service.register(event.id, "student-1")  # ACTIVE
    service.register(event.id, "student-2")  # WAITLISTED 1
    service.register(event.id, "student-3")  # WAITLISTED 2

    service.cancel(event.id, "student-1")

    # student-2 should now be ACTIVE
    reg2 = service.repository.get_registration(event.id, "student-2")
    assert reg2.status == "ACTIVE"

    # student-3 should still be WAITLISTED
    reg3 = service.repository.get_registration(event.id, "student-3")
    assert reg3.status == "WAITLISTED"


def test_baseline_behavior_regression(service):
    event = service.create_event("Regression Check", 3, "owner-1")
    service.register(event.id, "s1")
    service.register(event.id, "s2")
    service.register(event.id, "s3")

    regs = service.repository.list_registrations(event.id)
    assert len(regs) == 3
    assert all(r.status == "ACTIVE" for r in regs)


def test_cancel_existing_registration(service):
    event = service.create_event("Workshop", 2, "owner-1")
    service.register(event.id, "student-1")
    service.cancel(event.id, "student-1")
    assert not service.repository.has_registration(event.id, "student-1")


def test_cancel_missing_registration_is_clear(service):
    event = service.create_event("Workshop", 2, "owner-1")
    with pytest.raises(RegistrationNotFoundError):
        service.cancel(event.id, "student-1")
