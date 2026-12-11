from pathlib import Path

import nbformat
import pytest
from nbclient import NotebookClient

doc_dir = Path(__file__).parent.parent.parent / "doc/source"
notebooks = sorted(doc_dir.glob("*/*.ipynb"))


@pytest.mark.parametrize("notebook", notebooks, ids=lambda nb: nb.name)
def test_notebook(notebook: Path):
    nb = nbformat.read(notebook, as_version=4)

    # The kernel inherits ONC_TOKEN and ONC_ENV from the environment (loaded from .env in conftest.py)
    NotebookClient(nb, resources={"metadata": {"path": notebook.parent}}).execute()
