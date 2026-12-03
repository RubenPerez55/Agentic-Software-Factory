from .errors import (
    AuthorizationError,
    CapacityReachedError,
    EventNotFoundError,
    InvalidEventError,
    RegistrationNotFoundError,
)
from .repository import SQLiteCampusFlowRepository


class CampusFlowService:
    def __init__(self, repository: SQLiteCampusFlowRepository) -> None:
        self.repository = repository

    def create_event(self, title: str, capacity: int, owner_id: str):
        if not title.strip():
            raise InvalidEventError("title is required")
        if capacity <= 0:
            raise InvalidEventError("capacity must be greater than zero")
        if not owner_id.strip():
            raise InvalidEventError("owner_id is required")
        return self.repository.create_event(title.strip(), capacity, owner_id.strip())

    def list_events(self):
        return self.repository.list_events()

    def update_event(
        self,
        event_id: int,
        actor_id: str | None,
        actor_role: str | None,
        title: str,
        capacity: int,
    ):
        event = self.repository.get_event(event_id)
        if event is None:
            raise EventNotFoundError(f"event {event_id} not found")

        if not title.strip():
            raise InvalidEventError("title is required")
        if capacity <= 0:
            raise InvalidEventError("capacity must be greater than zero")

        has_valid_actor = actor_id is not None and bool(actor_id.strip())
        is_admin = has_valid_actor and actor_role == "ADMIN"
        is_owner = has_valid_actor and actor_id == event.owner_id

        if not (is_admin or is_owner):
            raise AuthorizationError("not authorized to modify this event")

        return self.repository.update_event(event_id, title.strip(), capacity)

    def register(self, event_id: int, user_id: str):
        event = self.repository.get_event(event_id)
        if event is None:
            raise EventNotFoundError(f"event {event_id} not found")
        if self.repository.count_registrations(event_id) >= event.capacity:
            raise CapacityReachedError(f"event {event_id} is full")
        # Deliberate gap for CR-003: no duplicate check yet.
        return self.repository.add_registration(event_id, user_id)

    def cancel(self, event_id: int, user_id: str) -> None:
        if self.repository.get_event(event_id) is None:
            raise EventNotFoundError(f"event {event_id} not found")
        if not self.repository.remove_registration(event_id, user_id):
            raise RegistrationNotFoundError(
                f"user {user_id!r} is not registered for event {event_id}"
            )
