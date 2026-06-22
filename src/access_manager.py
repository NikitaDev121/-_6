import json
import logging
import re
from pathlib import Path
from collections import Counter, defaultdict
from typing import Dict, List, Tuple, Optional, Generator

logger = logging.getLogger(__name__)


class AccessManager:

    def __init__(self, users: Optional[Dict] = None):
        self._users = users if users is not None else {}
        logger.debug(f"AccessManager инициализирован с {len(self._users)} пользователями")

    @property
    def users(self) -> Dict:
        return self._users.copy()

    @property
    def user_count(self) -> int:
        return len(self._users)

    def load_users_generator(self, filepath: str) -> Generator[Tuple[str, Dict], None, None]:
        path = Path(filepath)
        if not path.exists():
            logger.error(f"Файл не найден: {filepath}")
            raise FileNotFoundError(f"Файл {filepath} не существует")

        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        logger.info(f"Загрузка {len(data)} пользователей через генератор из {filepath}")
        for username, user_data in data.items():
            yield username, user_data

    def load_from_file(self, filepath: str) -> None:
        self._users = {}
        for username, user_data in self.load_users_generator(filepath):
            self._users[username] = user_data
        logger.info(f"Загружено {len(self._users)} пользователей в менеджер")

    def add_user(self, username: str, role: str, resources: List[str]) -> bool:
        if username in self._users:
            logger.error(f"Попытка добавить существующего пользователя: {username}")
            raise ValueError(f"Пользователь '{username}' уже существует")

        self._users[username] = {"role": role, "resources": list(resources)}
        logger.info(f"Добавлен пользователь: {username}, роль: {role}, ресурсы: {resources}")
        return True

    def remove_user(self, username: str) -> bool:
        if username not in self._users:
            logger.error(f"Пользователь не найден для удаления: {username}")
            raise KeyError(f"Пользователь '{username}' не найден")

        del self._users[username]
        logger.info(f"Пользователь удалён: {username}")
        return True

    def add_resource(self, username: str, resource: str) -> bool:
        if username not in self._users:
            raise KeyError(f"Пользователь '{username}' не найден")

        if resource not in self._users[username]["resources"]:
            self._users[username]["resources"].append(resource)
            logger.info(f"Пользователю {username} добавлен ресурс: {resource}")
        return True

    def remove_resource(self, username: str, resource: str) -> bool:
        if username not in self._users:
            raise KeyError(f"Пользователь '{username}' не найден")

        if resource in self._users[username]["resources"]:
            self._users[username]["resources"].remove(resource)
            logger.info(f"У пользователя {username} удалён ресурс: {resource}")
        return True

    def get_users_by_resource(self, resource: str) -> List[str]:
        result = [
            username
            for username, data in self._users.items()
            if resource in data["resources"]
        ]
        logger.debug(f"Пользователи с доступом к {resource}: {len(result)}")
        return result

    def count_users_by_role(self) -> Dict[str, int]:
        counter = Counter(data["role"] for data in self._users.values())
        logger.debug(f"Распределение ролей: {dict(counter)}")
        return dict(counter)

    def role_distribution_percent(self) -> Dict[str, float]:
        total = len(self._users)
        if total == 0:
            return {}
        counts = self.count_users_by_role()
        distribution = {role: round(count / total * 100, 2) for role, count in counts.items()}
        logger.debug(f"Распределение ролей в %: {distribution}")
        return distribution

    def user_with_max_resources(self) -> Optional[Tuple[str, int]]:
        if not self._users:
            return None
        max_user = max(self._users.items(), key=lambda item: len(item[1]["resources"]))
        result = (max_user[0], len(max_user[1]["resources"]))
        logger.debug(f"Пользователь с макс. ресурсов: {result}")
        return result

    def total_assigned_resources(self) -> int:
        total = sum(len(data["resources"]) for data in self._users.values())
        logger.debug(f"Общее количество назначенных ресурсов: {total}")
        return total

    def top_n_resources(self, n: int = 5) -> List[Tuple[str, int]]:
        counter = Counter()
        for data in self._users.values():
            counter.update(data["resources"])
        top = counter.most_common(n)
        logger.debug(f"Топ-{n} ресурсов: {top}")
        return top

    def unused_resources(self, all_resources: List[str]) -> List[str]:
        used = set()
        for data in self._users.values():
            used.update(data["resources"])
        unused = [r for r in all_resources if r not in used]
        logger.debug(f"Неиспользуемых ресурсов: {len(unused)} из {len(all_resources)}")
        return unused

    def average_resources_per_user(self) -> float:
        if not self._users:
            return 0.0
        avg = self.total_assigned_resources() / len(self._users)
        logger.debug(f"Среднее ресурсов на пользователя: {avg:.2f}")
        return round(avg, 2)

    def users_without_resources(self) -> List[str]:
        result = [
            username
            for username, data in self._users.items()
            if len(data["resources"]) == 0
        ]
        logger.debug(f"Пользователей без ресурсов: {len(result)}")
        return result

    def users_with_duplicate_resources(self) -> List[Tuple[str, str]]:
        duplicates = []
        users_list = list(self._users.items())
        for i in range(len(users_list)):
            for j in range(i + 1, len(users_list)):
                if set(users_list[i][1]["resources"]) == set(users_list[j][1]["resources"]):
                    duplicates.append((users_list[i][0], users_list[j][0]))
        logger.debug(f"Найдено дублирующихся пар прав: {len(duplicates)}")
        return duplicates

    def users_per_resource_prefix(self) -> Dict[str, int]:
        prefix_users = defaultdict(set)

        for username, data in self._users.items():
            for resource in data["resources"]:
                match = re.match(r"^([a-zA-Z]+)", resource)
                if match:
                    prefix = match.group(1)
                    prefix_users[prefix].add(username)

        result = {prefix: len(users) for prefix, users in prefix_users.items()}
        logger.debug(f"Пользователей по префиксам ресурсов: {result}")
        return result

    def to_dict(self) -> Dict:
        state = {
            "users": self._users.copy()
        }
        logger.debug("Состояние объекта сериализовано в словарь")
        return state

    @classmethod
    def from_dict(cls, data: Dict) -> "AccessManager":
        users = data.get("users", {})
        logger.debug(f"Создание AccessManager из словаря с {len(users)} пользователями")
        return cls(users)

    def save_to_file(self, filepath: str) -> None:
        path = Path(filepath)
        path.parent.mkdir(parents=True, exist_ok=True)
        state = self.to_dict()
        with open(path, "w", encoding="utf-8") as f:
            json.dump(state, f, indent=2, ensure_ascii=False)
        logger.info(f"Состояние сохранено в {path.resolve()}")

    @classmethod
    def load_from_json_file(cls, filepath: str) -> "AccessManager":
        path = Path(filepath)
        if not path.exists():
            raise FileNotFoundError(f"Файл {filepath} не найден")
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        logger.info(f"Состояние загружено из {path.resolve()}")
        return cls.from_dict(data)

    def generate_report(self, output_filepath: str = "report.json",
                        all_resources: Optional[List[str]] = None) -> Dict:
        if all_resources is None:
            all_resources = list(set(
                res for data in self._users.values() for res in data["resources"]
            ))

        report = {
            "total_users": self.user_count,
            "users_by_role": self.count_users_by_role(),
            "role_distribution_percent": self.role_distribution_percent(),
            "user_with_max_resources": self.user_with_max_resources(),
            "total_assigned_resources": self.total_assigned_resources(),
            "top_5_resources": self.top_n_resources(5),
            "unused_resources": self.unused_resources(all_resources),
            "average_resources_per_user": self.average_resources_per_user(),
            "users_without_resources": self.users_without_resources(),
            "duplicate_rights_count": len(self.users_with_duplicate_resources()),
            "users_per_resource_prefix": self.users_per_resource_prefix()
        }

        path = Path(output_filepath)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, ensure_ascii=False)

        logger.info(f"Отчёт сохранён в {path.resolve()}")
        return report