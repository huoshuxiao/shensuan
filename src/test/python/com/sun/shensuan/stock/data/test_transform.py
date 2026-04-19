import pytest

from com.sun.shensuan.stock.data.transform import base as t_base


@pytest.mark.asyncio
async def test_base_001():
    await t_base.run()