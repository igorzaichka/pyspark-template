"""PySpark Template Application Package."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("pyspark-template")
except PackageNotFoundError:
    # Package not yet installed (e.g. running directly from source).
    __version__ = "unknown"
