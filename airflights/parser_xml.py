"""Load XML search responses with a path-aware cache."""

from functools import lru_cache
from pathlib import Path
from typing import Union

from lxml import etree


PathLike = Union[str, Path]
FILE_PATH = Path(__file__).resolve().parent / "data" / "RS_Via-3.xml"


@lru_cache(maxsize=4)
def _parse_xml_file(
    file_path: str,
    modified_ns: int,
    file_size: int,
) -> etree._ElementTree:
    """Parse a file once per path/version.

    The stat values are part of the cache key, so replacing a source file
    invalidates the cached tree without hashing the entire XML on each request.
    """
    parser = etree.XMLParser(resolve_entities=False, no_network=True)
    return etree.parse(file_path, parser)


def get_xml_tree(file_path: PathLike = FILE_PATH) -> etree._ElementTree:
    """Return a cached XML tree for the requested file."""
    path = Path(file_path).expanduser().resolve()
    stat = path.stat()
    return _parse_xml_file(str(path), stat.st_mtime_ns, stat.st_size)
