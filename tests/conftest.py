import os

import pytest
import requests
from dotenv import load_dotenv

from onc import ONC

load_dotenv(override=True)


def pytest_configure():
    print("========== ONC config ==========")
    print(f"Testing environment: {(os.getenv('ONC_ENV') or 'PROD').upper()}")


@pytest.fixture
def requester(tmp_path) -> ONC:
    return ONC(outPath=tmp_path)


@pytest.fixture
def err_400():
    return f"{requests.codes.bad} Client Error"


@pytest.fixture
def err_404():
    return f"{requests.codes.not_found} Client Error"


@pytest.fixture(scope="session")
def util():
    return Util


class Util:
    @staticmethod
    def get_download_files_num(onc: ONC) -> int:
        return len(list(onc.outPath.iterdir()))

    @staticmethod
    def assert_dict_key_types(data: dict, expected_keys: dict) -> None:
        for key, val_type in expected_keys.items():
            assert key in data
            if val_type is None:
                assert data[key] is None
            else:
                assert isinstance(data[key], val_type)
