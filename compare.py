from concurrent.futures import ThreadPoolExecutor
from urllib.request import urlopen
import time
""" 模拟多个请求访问同步和异步接口，比较耗时。"""
base = "http://127.0.0.1:8000"

def call(path):
    with urlopen(base + path) as response:
        return response.read()

for path in ("/async_wait", "/sync_wait", "/blocking_async"):
    start = time.time()
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(call, [path, path]))
    print(path, round(time.time() - start, 2), "秒")