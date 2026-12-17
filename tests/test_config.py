from config import config


def test_empty_process_values_fall_back_to_dotenv(monkeypatch):
    monkeypatch.setattr(
        config,
        "dotenv_values",
        lambda _path: {
            "DB_HOST": "file-host",
            "DB_PORT": "3307",
            "DB_USER": "file-user",
            "DB_PASSWORD": "from-file",
            "DB_NAME": "file-db",
        },
    )
    for name in ("DB_HOST", "DB_PORT", "DB_USER", "DB_PASSWORD", "DB_NAME"):
        monkeypatch.setenv(name, "")

    settings = config.get_db_config()

    assert settings == {
        "host": "file-host",
        "port": 3307,
        "user": "file-user",
        "password": "from-file",
        "database": "file-db",
    }


def test_non_empty_process_values_override_dotenv(monkeypatch):
    monkeypatch.setattr(
        config,
        "dotenv_values",
        lambda _path: {"DB_HOST": "file-host", "DB_PASSWORD": "from-file"},
    )
    monkeypatch.setenv("DB_HOST", "process-host")
    monkeypatch.setenv("DB_PASSWORD", "from-process")

    settings = config.get_db_config()

    assert settings["host"] == "process-host"
    assert settings["password"] == "from-process"
