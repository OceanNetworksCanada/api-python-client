# Contributing

All contributions are welcome and appreciated! Credits will be given in the changelog file.

## Types of Contributions

### Report Bugs

Bugs can come from Oceans 3.0 API (backend) or the onc library.
When reporting an issue, please include some descriptions
(code snippet, expected behavior, actual behavior, etc.) to help us reproduce the bug.

Bugs from the backend can also be reported at [Oceans 3.0 Data Portal](https://data.oceannetworks.ca/DataPreview)
from the request support form located in the top-right corner.

### Fix Bugs / Implement Features

These are issues labeled with "bug" / "enhancement".
Any issue that has no assignee is open to whoever wants to implement it.

### Write Documentation

Documentation is important for users to understand the library.
You are welcome to raise an issue if you find something that is outdated or can be improved.

For docstring, the [numpy style](https://numpydoc.readthedocs.io/en/latest/format.html) is used.

### Commit

We use [conventional commits](https://www.conventionalcommits.org/) for commit messages.
Most of the time it is as simple as adding a type before the message.

The general format is as follows:

```text
<type>[optional scope]: short description

[optional body: long description]

[optional footer]
```

Types can be _fix, feat (short for feature), refactor, style, docs, test, etc_. Some examples are:

```text
feat: allow users to cancel a running data product

test: add tests for cancelling a running data product

docs: add docstrings for discovery methods
```

Check [py-pkgs open source book](https://py-pkgs.org/07-releasing-versioning#automatic-version-bumping) for an introduction.

---

## Set up a development environment

Here is a setup for the local development.

### Creating a virtual environment

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and use a Python version
that meets the minimum requirement in `pyproject.toml`. uv creates `.venv` and installs the
library in editable mode along with the development dependencies:

```shell
$ uv sync
```

The `dev` dependency group is installed by default. Use `uv run` to run development
commands without activating the environment. To select a Python version, add
`--python 3.10` (or another tested version) to `uv sync` and `uv run`. uv can install
an unavailable Python version if needed. IDEs can use the interpreter in `.venv`.
The `dev` and `doc` dependencies are local groups, not published package extras.

The committed `uv.lock` records dependencies for reproducible development and CI.
`uv sync` and `uv run` update the lockfile when needed; commit any lockfile changes.
After changing dependencies in `pyproject.toml`, you can also run `uv lock` explicitly.
Use `uv lock --upgrade` when intentionally updating locked dependencies.
CI uses `UV_LOCKED=1` to reject a stale lockfile.

### About the tests

Tests are organized based on the structure of the [OpenAPI](https://data.oceannetworks.ca/OpenAPI) page.
Test files are named based on the API end point.
For example, `/location/tree` is tested in the test_location_tree.py file under discover_locations directory.

Before running the tests, create a UTF-8 `.env` file in the repository root with
`ONC_TOKEN=<your token>`, or set `ONC_TOKEN` in your environment. Do not commit the token.

The default testing environment is PROD. If you are an internal developer,
add the following line to `.env` so that the tests are running against QA environment.

Add `ONC_ENV=QA` to the `.env` file.

If testing in PROD is desired, change ONC_ENV value from QA to PROD, or simply removing the line.

To run all tests, run

```shell
$ uv run pytest
```

Add `-m "not slow"` to deselect tests marked as slow.

To run specific tests, refer to [how to invoke pytest](https://docs.pytest.org/en/stable/how-to/usage.html#specifying-which-tests-to-run).
You can also use the built-in testing support of IDEs like [VS Code](https://code.visualstudio.com/docs/python/testing#_run-tests)
or [PyCharm](https://www.jetbrains.com/help/pycharm/pytest.html#run-pytest-test).

### Formatter and import sorting

Ruff handles code formatting and import sorting. Import sorting is enabled in the Ruff
lint configuration. The project configuration discovers the relevant files, so folder
arguments are optional; add paths when you want to limit a command to specific folders.

```shell
$ uv run ruff format
```

To check formatting without changing files, run:

```shell
$ uv run ruff format --check --diff
```

### Linter

[Ruff](https://docs.astral.sh/ruff/) is used for linting.

```shell
$ uv run ruff check
```

Sometimes ruff can fix the error.

```shell
$ uv run ruff check --fix
```

## Set up a development environment for documentation

[Sphinx](https://www.sphinx-doc.org) is used for documentation, with several extensions.

- [MyST](https://myst-parser.readthedocs.io): Parse markdown files.
- [MyST_NB](https://myst-nb.readthedocs.io): Compile jupyter notebooks.
- [AutoAPI](https://sphinx-autoapi.readthedocs.io/): Auto generate API documentation.
- [napoleon](https://www.sphinx-doc.org/en/master/usage/extensions/napoleon.html): Support NumPy style docstrings.
- [viewcode](https://www.sphinx-doc.org/en/master/usage/extensions/viewcode.html): Add links to source code.
- [copybutton](https://sphinx-copybutton.readthedocs.io/): Add a copy button for code blocks.

### Creating a virtual environment for documentation

Install the documentation dependencies in the uv-managed environment:

```shell
$ uv sync --group doc
```

The default `dev` group is also installed. Include `--group doc` when running
documentation commands so uv keeps those dependencies in the environment.

### Building doc

```shell
$ uv run --group doc sphinx-build -W doc/source doc/build/html
```

`-W` makes the build stop at the first warning.
Another useful flag is `-E`, which forces rebuilding the structure caching all references completely.

There is a Sphinx extension called [sphinx-autobuild](https://github.com/executablebooks/sphinx-autobuild)
to watch a Sphinx directory and rebuild the documentation when a change is detected.
It also includes a live-reload web server.

```shell
$ uv run --group doc sphinx-autobuild -W doc/source doc/build/html --watch README.md --watch CONTRIBUTING.md --watch CHANGELOG.md --watch src --ignore doc/source/autoapi --re-ignore '/doc/source$|/__pycache__(/|$)'
```

AutoAPI creates and removes generated files in `doc/source/autoapi` during each
build. Ignore those files, events on their parent directory, and Python's
generated bytecode to prevent them from triggering another build. Changes to
documentation files and `src` are still watched.

### Jupyter notebooks

Jupyter notebooks are formatted using Ruff.

```shell
$ uv run ruff format doc
```

[MyST_NB](https://myst-nb.readthedocs.io) supports executing jupyter notebooks when building the documentation.
This is turned off in `conf.py` for faster local development and enabled in GitHub Actions.
Currently, only `onc_Library_Tutorial.ipynb` will be run during the build.

For a better git diff, all the outputs are cleared in the jupyter notebooks.

## Make a pull request

The GitHub Actions services will automatically run formatter, linter,
and test suite (_ci.yml_) after you make a pull request.

Our tests use an Actions secret called `ONC_TOKEN`. For security reasons,
GitHub will not pass Actions secrets to workflows that are triggered by a pull request from a fork.
If you are an outside contributor working on a fork,
this means all your checks will fail on the upstream.
It would be helpful if you could add an Action secret called `ONC_TOKEN` on your fork,
and manually trigger the "Formatting, Linting and Testing" workflow for your feature branch,
so we can check the test results on your fork instead of the upstream.

The CI workflow runs the test suite on Ubuntu with the minimum supported and
latest Python versions. It also checks formatting and lint on the minimum
supported version.

### Before making a pull request

It is recommended to

1. Incorporate other people's changes from _main_.

```shell
# Sync the main first if you are on a fork.
$ git fetch
$ git rebase origin/main
```

2. Run the tests and checks:

```shell
$ uv sync
$ uv run pytest
$ uv run ruff format --check --diff
$ uv run ruff check
```

3. If you are working on a fork, add an Actions secret called `ONC_TOKEN`,
   and manually trigger the "Formatting, Linting and Testing" workflow for your feature branch
   after pushing your commits.

4. If you make changes to any jupyter notebooks, make sure to clear all the outputs and run `uv run ruff format doc`.

### After making the pull request

If you find that some GitHub checks failed, you can check the log in the Actions tab to see what went wrong.

Since a successful test run relies on both the backend and the client library,
if your local checks passed but GitHub Action checks failed,
it's probably because some temporary issues have happened to our backend server
(especially with a 500 server error).
You can have confidence in your commit and rerun the failed jobs.
