import json
import logging
from pathlib import Path
from faker import Faker

logger = logging.getLogger(__name__)

ROLES = ["admin", "user", "viewer", "editor", "auditor"]
RESOURCE_PREFIXES = ["server", "db", "api", "storage", "cache", "queue", "cdn"]


def generate_users(num_records: int = 1000, seed: int = 42) -> dict:
    fake = Faker()
    Faker.seed(seed)
    fake.unique.clear()

    users = {}
    for _ in range(num_records):
        username = fake.unique.user_name()
        role = fake.random_element(elements=ROLES)
        num_resources = fake.random_int(min=0, max=7)
        resources = []
        for _ in range(num_resources):
            prefix = fake.random_element(elements=RESOURCE_PREFIXES)
            resource_id = fake.random_int(min=1, max=50)
            resources.append(f"{prefix}{resource_id}")

        users[username] = {
            "role": role,
            "resources": resources
        }

    logger.info(f"Сгенерировано {len(users)} пользователей")
    return users


def save_to_json(data: dict, filepath: str = "data/users.json") -> None:
    path = Path(filepath)
    path.parent.mkdir(parents=True, exist_ok=True)

    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    logger.info(f"Данные сохранены в {path.resolve()}")


def load_from_json(filepath: str = "data/users.json") -> dict:
    path = Path(filepath)
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    logger.info(f"Загружено {len(data)} пользователей из {path.resolve()}")
    return data


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    users_data = generate_users(1000)
    save_to_json(users_data)