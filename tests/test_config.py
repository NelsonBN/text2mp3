import pytest

from text2mp3 import config


def test_defaults():
    cfg = config.load([], {})
    assert cfg.extension == ".md" and cfg.recursive is False and cfg.language == "pt-PT"
    assert cfg.voice_for("pt-PT") == "pt_PT-tugão-medium"


def test_env_and_flag_override():
    cfg = config.load(["--speed", "1.5"], {"INPUT_EXTENSION": "TXT", "SPEED": "1.0", "RECURSIVE": "true"})
    assert cfg.extension == ".txt" and cfg.speed == 1.5 and cfg.recursive is True


@pytest.mark.parametrize("env", [{"LANGUAGE": "fr"}, {"RECURSIVE": "maybe"}, {"SPEED": "x"}, {"TABLE_MODE": "x"}])
def test_invalid_values(env):
    with pytest.raises(config.ConfigError):
        config.load([], env)
