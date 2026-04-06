from db import init_db
from models import create_client, create_project


def seed() -> None:
    init_db()
    client_id = create_client("Sample Client", "client@example.com")
    create_project(client_id, "Sample Project", "New York", "active")


if __name__ == "__main__":
    seed()
