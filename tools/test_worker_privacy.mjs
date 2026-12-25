import assert from 'node:assert/strict';
import test from 'node:test';
import { createWorker } from '../billing-server/worker.mjs';

const free = { COST_POLICY: 'free-only', VERIFICATION_ENABLED: 'true' };
function harness(t) {
  let now = 100000;
  t.mock.method(Date, 'now', () => now);
  const receipt = t.mock.fn();
  t.after(() => assert.equal(receipt.mock.callCount(), 0));
  const worker = createWorker({ fetchReceipt: receipt });
  return {
    advance(ms) { now += ms; },
    async send(ip, forwarded = '192.0.2.5', env = free) {
      const headers = { 'content-type': 'application/json', 'x-forwarded-for': forwarded };
      if (ip) headers['cf-connecting-ip'] = ip;
      const response = await worker.fetch(new Request('https://example.invalid/v1/verify', {
        method: 'POST', headers, body: '{"receiptId":"synthetic-private-value"}',
      }), env);
      assert.equal(response.headers.get('cache-control'), 'no-store');
      assert.equal(response.headers.get('x-content-type-options'), 'nosniff');
      assert.doesNotMatch(await response.text(), /synthetic-private-value/);
      return response.status;
    },
  };
}

test('only the configured free policy and edge address allow request validation', async t => {
  const { send } = harness(t);
  assert.equal(await send(null), 503);
  for (const policy of [undefined, 'paid']) {
    assert.equal(await send('192.0.2.1', undefined, { ...free, COST_POLICY: policy }), 503);
  }
  assert.equal(await send('192.0.2.1'), 400);
});

test('forwarded headers cannot reset the per-address window', async t => {
  const { send, advance } = harness(t);
  for (let i = 1; i <= 30; i++) assert.equal(await send('192.0.2.1', '192.0.2.' + i), 400);
  assert.equal(await send('192.0.2.1'), 429);
  advance(59999);
  assert.equal(await send('192.0.2.1'), 429);
  assert.equal(await send('192.0.2.2'), 400);
  advance(1);
  assert.equal(await send('192.0.2.1'), 400);
});

test('the next eligible request releases expired capacity for a new address', async t => {
  const { send, advance } = harness(t);
  for (let i = 0; i < 2048; i++) assert.equal(await send('2001:db8::' + i.toString(16)), 400);
  assert.equal(await send('192.0.2.1'), 429);
  advance(60000);
  assert.equal(await send('192.0.2.1'), 400);
});
