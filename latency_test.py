import time
import statistics
import requests

BASE_URL = "http://136.115.8.232:5000"
NUM_REQUESTS = 50

def test_endpoint(endpoint: str, make: str):
    latencies = []

    for i in range(NUM_REQUESTS):
        payload = {
            "VIN (1-10)": f"TEST{i:03d}_{make}",
            "County": "TestCounty",
            "City": "TestCity",
            "State": "WA",
            "Postal Code": 98000,
            "Model Year": 2024,
            "Make": make,
            "Model": f"TestModel{i}"
        }

        start = time.perf_counter()
        response = requests.post(f"{BASE_URL}{endpoint}", json=payload, timeout=20)
        end = time.perf_counter()

        if response.status_code != 200:
            print(f"Request {i + 1} failed for {endpoint}: {response.status_code}, {response.text}")
            continue

        latency_ms = (end - start) * 1000
        latencies.append(latency_ms)
        print(f"{endpoint} - Request {i + 1}: {latency_ms:.2f} ms")

    if not latencies:
        print(f"No successful requests for {endpoint}")
        return None

    avg_latency = statistics.mean(latencies)
    min_latency = min(latencies)
    max_latency = max(latencies)

    print("\n" + "=" * 50)
    print(f"Endpoint: {endpoint}")
    print(f"Successful requests: {len(latencies)}/{NUM_REQUESTS}")
    print(f"Average latency: {avg_latency:.2f} ms")
    print(f"Min latency: {min_latency:.2f} ms")
    print(f"Max latency: {max_latency:.2f} ms")
    print("=" * 50 + "\n")

    return {
        "endpoint": endpoint,
        "average_ms": avg_latency,
        "min_ms": min_latency,
        "max_ms": max_latency,
        "count": len(latencies),
    }

def main():
    print("Testing /insert-fast ...")
    fast_result = test_endpoint("/insert-fast", "TESLA")

    print("Testing /insert-safe ...")
    safe_result = test_endpoint("/insert-safe", "BMW")

    print("\nFinal Summary")
    print("-" * 50)
    print(f"Fast result: {fast_result}")
    print(f"Safe result: {safe_result}")

if __name__ == "__main__":
    main()