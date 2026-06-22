import pytest
import json
from pathlib import Path
from src.access_manager import AccessManager


@pytest.fixture
def sample_manager():
    users = {
        "alice": {"role": "admin", "resources": ["server1", "db1", "api1"]},
        "bob": {"role": "user", "resources": ["server1"]},
        "charlie": {"role": "viewer", "resources": []},
        "diana": {"role": "user", "resources": ["server1"]},
        "eve": {"role": "admin", "resources": ["server2", "db2", "api2", "cache1", "queue1"]},
    }
    return AccessManager(users)


def test_add_user_success(sample_manager):
    assert sample_manager.add_user("frank", "editor", ["cdn1"])
    assert "frank" in sample_manager.users
    assert sample_manager.users["frank"]["role"] == "editor"


def test_add_user_duplicate(sample_manager):
    with pytest.raises(ValueError, match="уже существует"):
        sample_manager.add_user("alice", "admin", [])


def test_remove_user_success(sample_manager):
    assert sample_manager.remove_user("bob")
    assert "bob" not in sample_manager.users


def test_remove_user_not_found(sample_manager):
    with pytest.raises(KeyError, match="не найден"):
        sample_manager.remove_user("nonexistent")


def test_add_resource(sample_manager):
    sample_manager.add_resource("charlie", "server1")
    assert "server1" in sample_manager.users["charlie"]["resources"]


def test_add_resource_user_not_found(sample_manager):
    with pytest.raises(KeyError):
        sample_manager.add_resource("unknown", "server1")


def test_remove_resource(sample_manager):
    sample_manager.remove_resource("alice", "db1")
    assert "db1" not in sample_manager.users["alice"]["resources"]


def test_get_users_by_resource(sample_manager):
    users = sample_manager.get_users_by_resource("server1")
    assert "alice" in users
    assert "bob" in users
    assert "diana" in users
    assert len(users) == 3


def test_get_users_by_resource_none(sample_manager):
    users = sample_manager.get_users_by_resource("nonexistent")
    assert users == []


def test_count_users_by_role(sample_manager):
    counts = sample_manager.count_users_by_role()
    assert counts["admin"] == 2
    assert counts["user"] == 2
    assert counts["viewer"] == 1


def test_role_distribution_percent(sample_manager):
    dist = sample_manager.role_distribution_percent()
    assert dist["admin"] == 40.0
    assert dist["viewer"] == 20.0


def test_user_with_max_resources(sample_manager):
    user, count = sample_manager.user_with_max_resources()
    assert user == "eve"
    assert count == 5


def test_total_assigned_resources(sample_manager):
    total = sample_manager.total_assigned_resources()
    assert total == 10


def test_top_n_resources(sample_manager):
    top = sample_manager.top_n_resources(2)
    assert top[0][0] == "server1"
    assert top[0][1] == 3


def test_unused_resources(sample_manager):
    all_res = ["server1", "server99", "db1", "unknown"]
    unused = sample_manager.unused_resources(all_res)
    assert "server99" in unused
    assert "unknown" in unused
    assert "server1" not in unused


def test_average_resources_per_user(sample_manager):
    avg = sample_manager.average_resources_per_user()
    assert avg == 2.0


def test_users_without_resources(sample_manager):
    no_res = sample_manager.users_without_resources()
    assert "charlie" in no_res
    assert len(no_res) == 1


def test_users_with_duplicate_resources(sample_manager):
    dups = sample_manager.users_with_duplicate_resources()
    assert ("bob", "diana") in dups or ("diana", "bob") in dups


def test_users_per_resource_prefix(sample_manager):
    prefixes = sample_manager.users_per_resource_prefix()
    assert "server" in prefixes
    assert "db" in prefixes
    assert "api" in prefixes


def test_to_dict_and_from_dict(sample_manager):
    state = sample_manager.to_dict()
    new_manager = AccessManager.from_dict(state)
    assert new_manager.users == sample_manager.users


def test_save_and_load_file(sample_manager, tmp_path):
    filepath = tmp_path / "test_state.json"
    sample_manager.save_to_file(str(filepath))
    loaded = AccessManager.load_from_json_file(str(filepath))
    assert loaded.users == sample_manager.users


def test_load_nonexistent_file():
    with pytest.raises(FileNotFoundError):
        AccessManager.load_from_json_file("nonexistent.json")


def test_generate_report(sample_manager, tmp_path):
    report_path = tmp_path / "report.json"
    all_res = ["server1", "server2", "db1", "db2", "api1", "api2", "cache1", "queue1"]
    report = sample_manager.generate_report(str(report_path), all_res)
    assert report["total_users"] == 5
    assert "users_by_role" in report
    assert Path(report_path).exists()


def test_empty_manager():
    empty = AccessManager()
    assert empty.user_count == 0
    assert empty.average_resources_per_user() == 0.0
    assert empty.user_with_max_resources() is None
    assert empty.role_distribution_percent() == {}
    assert empty.users_without_resources() == []


def test_load_users_generator(sample_manager, tmp_path):
    filepath = tmp_path / "test_users.json"
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(sample_manager.users, f, indent=2, ensure_ascii=False)

    new_manager = AccessManager()
    users_list = list(new_manager.load_users_generator(str(filepath)))
    assert len(users_list) == 5
