"""Fill an empty test queue, take names concurrently, and check the result."""

import argparse
import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from urllib.error import HTTPError
from urllib.request import Request, urlopen


def post(base, route, name=None):
    data = b"" if name is None else json.dumps({"name": name}).encode("utf-8")
    request = Request(
        base + route, data=data, method="POST",
        headers={"Content-Type": "application/json"},
    )
    try:
        with urlopen(request, timeout=60) as response:
            return response.status, response.read().decode("utf-8")
    except HTTPError as error:
        return error.code, error.read().decode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--count", type=int, default=200)
    args = parser.parse_args()
    base = args.url.rstrip("/")
    if args.count < 1:
        parser.error("count must be positive")
    names = [f"next-test-{i:03d}" for i in range(args.count)]
    for number, name in enumerate(names, 1):
        if post(base, "/join", name) != (200, str(number)):
            raise SystemExit("Expected an initially empty test queue")

    with ThreadPoolExecutor(max_workers=min(200, args.count)) as pool:
        taken = list(pool.map(lambda _: post(base, "/next"), names))
    actual = Counter(body for status, body in taken if status == 200)
    expected = Counter(names)
    final = post(base, "/next")
    passed = actual == expected and final == (404, "empty")
    print(json.dumps({
        "sent": len(names),
        "successful": sum(actual.values()),
        "missing_names": list((expected - actual).elements()),
        "extra_names": list((actual - expected).elements()),
        "final_next": final,
        "passed": passed,
    }, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
