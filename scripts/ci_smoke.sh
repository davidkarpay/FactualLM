#!/bin/bash
# CI smoke test script - checks if services are healthy
# Returns 0 on success, non-zero on failure

set -e

BACKEND_URL="${BACKEND_URL:-http://localhost:8000}"
FRONTEND_URL="${FRONTEND_URL:-http://localhost:5173}"
MAX_RETRIES=30
RETRY_DELAY=2

echo "FactualLM CI Smoke Test"
echo "======================="
echo "Backend URL: $BACKEND_URL"
echo "Frontend URL: $FRONTEND_URL"
echo ""

# Function to check endpoint
check_endpoint() {
    local url=$1
    local name=$2
    local retries=0
    
    echo -n "Checking $name..."
    
    while [ $retries -lt $MAX_RETRIES ]; do
        if curl -f -s -o /dev/null -w "%{http_code}" "$url" | grep -q "200\|301\|302"; then
            echo " ✓ OK"
            return 0
        fi
        
        retries=$((retries + 1))
        if [ $retries -lt $MAX_RETRIES ]; then
            echo -n "."
            sleep $RETRY_DELAY
        fi
    done
    
    echo " ✗ FAILED"
    return 1
}

# Check backend health
if ! check_endpoint "$BACKEND_URL/health" "Backend health"; then
    echo "ERROR: Backend is not healthy"
    exit 1
fi

# Check backend API root
if ! check_endpoint "$BACKEND_URL/" "Backend API root"; then
    echo "ERROR: Backend API root not accessible"
    exit 1
fi

# Check timeline endpoint
if ! check_endpoint "$BACKEND_URL/api/v1/timeline?page=1&limit=1" "Timeline API"; then
    echo "ERROR: Timeline API not accessible"
    exit 1
fi

# Check frontend (may return HTML, just check it's up)
if ! check_endpoint "$FRONTEND_URL" "Frontend"; then
    echo "ERROR: Frontend is not accessible"
    exit 1
fi

echo ""
echo "✓ All smoke tests passed!"
echo ""

# Optional: Run a quick API test
if command -v python3 &> /dev/null; then
    echo "Running API validation..."
    python3 -c "
import json
import urllib.request

# Test timeline endpoint
try:
    with urllib.request.urlopen('$BACKEND_URL/api/v1/timeline?page=1&limit=1') as response:
        data = json.loads(response.read())
        assert 'items' in data, 'Missing items field'
        assert 'total' in data, 'Missing total field'
        assert 'page' in data, 'Missing page field'
        assert 'limit' in data, 'Missing limit field'
        print('✓ Timeline API format validated')
except Exception as e:
    print(f'✗ Timeline API validation failed: {e}')
    exit(1)

# Test health endpoint
try:
    with urllib.request.urlopen('$BACKEND_URL/health') as response:
        data = json.loads(response.read())
        assert data.get('status') == 'healthy', 'Health status not healthy'
        print('✓ Health endpoint validated')
except Exception as e:
    print(f'✗ Health endpoint validation failed: {e}')
    exit(1)
"
fi

echo ""
echo "CI smoke tests completed successfully!"
exit 0