"""本地快速自测: ip-api 熔断 (mock 超时) 与正常路径。运行: cd scripts && python test_ip_api_breaker.py"""
import time
import requests
import main_v2 as m

m.IP_API_BATCH_RPS_INTERVAL = 0
ips = [f"1.2.{i // 250}.{i % 250}" for i in range(2600)]


def _fail(self, *a, **k):
    raise requests.exceptions.ReadTimeout()


class _Ok:
    status_code = 200
    def __init__(self, p): self.p = p
    def json(self): return [{"query": x["query"], "status": "success", "countryCode": "US"} for x in self.p]


orig = requests.Session.post
try:
    requests.Session.post = _fail
    t = time.time()
    assert m.ip_api_batch_lookup(ips) == {}
    assert m._IP_API_STATE["dead"] and time.time() - t < 30, "熔断应在 30s 内触发"
    m._IP_API_STATE.update(dead=False, reason="", spent=0.0, cache={})
    requests.Session.post = lambda self, url, json=None, **k: _Ok(json)
    assert len(m.ip_api_batch_lookup(ips)) == 2600 and not m._IP_API_STATE["dead"]
    print("OK")
finally:
    requests.Session.post = orig
