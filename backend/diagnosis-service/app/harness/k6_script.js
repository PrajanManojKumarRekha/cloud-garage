// One benchmark run. The request order comes from the schedule file the harness wrote for this run's seed, so
// the traffic is the same for every variant. One check per response: did it have the status its request expects.
import http from 'k6/http';
import { check } from 'k6';

const schedule = JSON.parse(open(__ENV.SCHEDULE_FILE));
const requests = JSON.parse(open(__ENV.REQUESTS_FILE));
const base = __ENV.TARGET_URL;

// A response counts as failed (http_req_failed, our errorRate) unless it is 2xx/3xx or a status a request expects.
const expected = [...new Set(requests.map((request) => request.expectStatus))];
http.setResponseCallback(http.expectedStatuses({ min: 200, max: 399 }, ...expected));

export const options = { discardResponseBodies: true };

export default function () {
  const request = requests[schedule[(__VU * 7919 + __ITER) % schedule.length]];
  const headers = Object.assign({}, request.headers || {});
  let body = null;
  if (request.body !== undefined && request.body !== null) {
    body = JSON.stringify(request.body);
    if (!Object.keys(headers).some((name) => name.toLowerCase() === 'content-type')) {
      headers['Content-Type'] = 'application/json';
    }
  }
  // The name tag groups requests by template, so query strings do not create a metric per URL.
  const response = http.request(request.method, base + request.path, body,
    { headers, tags: { name: `${request.method} ${request.path.split('?')[0]}` } });
  check(response, { 'expected status': (r) => r.status === request.expectStatus });
}
