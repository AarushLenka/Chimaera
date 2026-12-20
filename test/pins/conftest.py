import os
from pathlib import Path

import pytest

from link import Link


@pytest.fixture
def chip(request):
    work = Path(os.environ["CHIMAERA_WORK"]) / request.node.name
    work.mkdir()
    return Link(work)
