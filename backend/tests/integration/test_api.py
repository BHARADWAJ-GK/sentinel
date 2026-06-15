import pytest
pytestmark = pytest.mark.asyncio

class TestHealth:
    async def test_health(self, client):
        r = await client.get("/health")
        assert r.status_code == 200
        assert r.json()["status"] == "healthy"

    async def test_root(self, client):
        r = await client.get("/")
        assert r.status_code == 200

class TestAuth:
    async def test_seed(self, client):
        r = await client.post("/v1/auth/seed-admin")
        assert r.status_code == 200

    async def test_seed_twice_fails(self, client):
        await client.post("/v1/auth/seed-admin")
        r = await client.post("/v1/auth/seed-admin")
        assert r.status_code == 400

    async def test_login(self, client):
        await client.post("/v1/auth/seed-admin")
        r = await client.post("/v1/auth/login", data={"username":"admin@sentinel.ai","password":"sentinel123"})
        assert r.status_code == 200
        assert "access_token" in r.json()

    async def test_wrong_password(self, client):
        await client.post("/v1/auth/seed-admin")
        r = await client.post("/v1/auth/login", data={"username":"admin@sentinel.ai","password":"wrong"})
        assert r.status_code == 401

class TestGovernance:
    async def test_violations_needs_auth(self, client):
        r = await client.get("/v1/governance/violations")
        assert r.status_code == 401

    async def test_violations_list(self, client, auth_headers):
        r = await client.get("/v1/governance/violations", headers=auth_headers)
        assert r.status_code == 200
        assert "violations" in r.json()

    async def test_compliance_report(self, client, auth_headers):
        r = await client.get("/v1/governance/compliance/report?framework=EU_AI_ACT", headers=auth_headers)
        assert r.status_code == 200
        assert "compliance_score" in r.json()

class TestObservability:
    async def test_overview(self, client, auth_headers):
        r = await client.get("/v1/observability/metrics/overview", headers=auth_headers)
        assert r.status_code == 200
        assert "total_llm_calls" in r.json()

    async def test_metrics_exposed(self, client):
        r = await client.get("/metrics")
        assert r.status_code == 200
