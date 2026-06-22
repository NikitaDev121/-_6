import logging
from pathlib import Path
from src.data_generator import generate_users, save_to_json
from src.access_manager import AccessManager

logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("app.log", encoding="utf-8"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def main():
    logger.info("=== Запуск приложения ===")

    data_file = "data/users.json"
    if not Path(data_file).exists():
        logger.info("Генерация тестовых данных...")
        users_data = generate_users(1000, seed=42)
        save_to_json(users_data, data_file)

    manager = AccessManager()
    manager.load_from_file(data_file)
    logger.info(f"Загружено пользователей: {manager.user_count}")

    try:
        manager.add_user("new_admin", "admin", ["server99", "db99", "api99"])
    except ValueError as e:
        logger.warning(e)

    max_res_user = manager.user_with_max_resources()
    logger.info(f"Пользователь с макс. ресурсов: {max_res_user}")

    top5 = manager.top_n_resources(5)
    logger.info(f"Топ-5 ресурсов: {top5}")

    role_dist = manager.role_distribution_percent()
    logger.info(f"Распределение ролей: {role_dist}")

    avg = manager.average_resources_per_user()
    logger.info(f"Среднее ресурсов на пользователя: {avg}")

    no_res = manager.users_without_resources()
    logger.info(f"Пользователей без ресурсов: {len(no_res)}")

    all_resources = list(set(
        r for data in manager.users.values() for r in data["resources"]
    ))
    manager.generate_report("report.json", all_resources)

    manager.save_to_file("data/manager_state.json")

    logger.info("=== Приложение завершено ===")


if __name__ == "__main__":
    main()