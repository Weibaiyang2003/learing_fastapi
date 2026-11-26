r"""
第十五章 pytest 配套配置：在当前 Windows + Psycopg 环境中选择兼容的事件循环。

pytest 自动发现本文件，不需要在 15.py 中导入，也不需要手动调用下面的 hook。
pytest_asyncio_loop_factories 是当前 pytest-asyncio 1.4.1.post1 提供的扩展接口；
返回的是循环工厂，插件负责创建/运行/关闭循环，不在这里直接启动循环或连接数据库。
异步 fixture/测试循环范围由 pytest.ini 指定；这是测试配置，不修改 Uvicorn 的启动配置。
"""

import asyncio
from collections.abc import Callable

import pytest


def pytest_asyncio_loop_factories(
    config: pytest.Config,
    item: pytest.Item,
) -> dict[str, Callable[[], asyncio.AbstractEventLoop]]:
    """为异步测试提供兼容 Psycopg 的事件循环。"""
    return {
        "selector": asyncio.SelectorEventLoop,
    }
