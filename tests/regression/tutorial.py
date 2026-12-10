from pathlib import Path

import nbformat
from nbclient import NotebookClient


def test_onc_library_tutorial():
    notebook = (
        Path(__file__).parent.parent.parent
        / "doc/source/Tutorial/onc_Library_Tutorial.ipynb"
    )
    nb = nbformat.read(notebook, as_version=4)

    # The kernel inherits ONC_TOKEN and ONC_ENV from the environment (loaded from .env in conftest.py)
    NotebookClient(nb, resources={"metadata": {"path": notebook.parent}}).execute()
