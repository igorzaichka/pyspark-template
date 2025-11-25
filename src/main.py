"""Main entry point for PySpark Template Application."""

import logging

logger = logging.getLogger(__name__)


def main() -> None:
    """Initialize and run the application."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )
    logger.info("Welcome to the PySpark Template App!")


if __name__ == "__main__":
    main()
