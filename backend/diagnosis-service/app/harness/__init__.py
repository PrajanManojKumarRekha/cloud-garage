"""The benchmark harness: runs inside each variant's sandbox next to the service and load-tests it with k6.

Standard library only, so the harness image is k6 plus Python and nothing else (harness/Dockerfile). It waits
for the service to be healthy, warms it up once, runs k6 once per seed, turns each k6 summary into a
BenchmarkResult (source "sandbox") and posts all runs back to the diagnosis service in one request.
"""
