"""Quick test of chat endpoint."""
import json
from pathlib import Path

# Load golden data
golden_path = Path("tests/fixtures/golden/chat.json")
with open(golden_path) as f:
    golden = json.load(f)

# Test first query
test_case = golden[0]
print(f"Query: {test_case['query']}")
print(f"Expected: {test_case['answer']}")

# Create test client
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

# Make request
response = client.post("/api/v1/chat", json={
    "query": test_case["query"],
    "k": 4
})

print(f"Status: {response.status_code}")
if response.status_code == 200:
    data = response.json()
    print(f"Answer: {data.get('answer')}")
    print(f"Citations: {len(data.get('citations', []))}")
    print(f"Graph nodes: {len(data.get('reasoning_graph', {}).get('nodes', []))}")
else:
    print(f"Error: {response.text}")