import logging
import sys

from . import config, runner


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stdout)
    try:
        cfg = config.load(argv)
    except config.ConfigError as exc:
        logging.error("configuration error: %s", exc)
        return 2
    return runner.run(cfg)


if __name__ == "__main__":
    sys.exit(main())
