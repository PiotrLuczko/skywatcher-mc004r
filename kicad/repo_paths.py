"""KiCad writes absolute file paths into the files it generates; the repository keeps them relative to its root."""
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parent.parent


def make_paths_relative(path):
    """Rewrites absolute paths inside the repository, in a generated file, as paths relative to the repository root."""
    path = Path(path)
    path.write_text(path.read_text().replace(f'{REPOSITORY}/', ''))
