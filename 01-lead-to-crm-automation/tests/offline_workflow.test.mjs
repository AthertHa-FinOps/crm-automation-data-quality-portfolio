// Integration-style graph tests against an in-memory CRM; never call HubSpot.
import assert from 'node:assert/strict';
import test from 'node:test';
import { executeOffline, MockCRM } from '../offline_workflow.mjs';

const lead = { first_name: 'Olivia', last_name: 'Tremblay', email: 'olivia@example.com', phone: '416-555-0101' };
const searchURL = request => request.url.endsWith('/search');

test('new lead creates a contact with normalized details; audit omits email', async () => {
  const crm = new MockCRM();
  const result = await executeOffline({
    ...lead, email: ' OLIVIA@EXAMPLE.COM ', phone: ' +1 416 555 0101 ', first_name: ' Olivia  Anne ',
  }, crm);
  assert.deepEqual(result.body, { status: 'CREATED', hubspot_id: '1' });
  assert.equal(result.status, 200);
  assert.equal(crm.contacts.length, 1);
  assert.deepEqual(crm.contacts[0].properties, {
    email: 'olivia@example.com', firstname: 'Olivia Anne', lastname: 'Tremblay',
    phone: '416-555-0101', hs_lead_status: 'NEW',
  });
  assert.equal(result.audits.length, 1);
  assert.equal(result.audits[0].outcome, 'CREATED');
  assert.ok(!JSON.stringify(result.audits).includes('olivia@example.com'));
});

test('same normalized email updates the same ID without another create', async () => {
  const crm = new MockCRM();
  await executeOffline(lead, crm);
  const result = await executeOffline({ ...lead, email: 'OLIVIA@EXAMPLE.COM', phone: '(416) 555-0112' }, crm);
  assert.deepEqual(result.body, { status: 'UPDATED', hubspot_id: '1' });
  assert.equal(crm.contacts.length, 1);
  assert.equal(crm.contacts[0].properties.phone, '416-555-0112');
  assert.equal(crm.requests.filter(r => r.method === 'PATCH').length, 1);
});

test('missing email, malformed email and malformed phone return 422 without any CRM request', async () => {
  for (const [input, flag] of [
    [{ ...lead, email: '' }, 'MISSING_EMAIL'],
    [{ ...lead, email: 'olivia.example.com' }, 'INVALID_EMAIL'],
    [{ ...lead, phone: '12345' }, 'INVALID_PHONE'],
  ]) {
    const crm = new MockCRM();
    const result = await executeOffline(input, crm);
    assert.equal(result.status, 422);
    assert.deepEqual(result.body, { status: 'rejected', errors: [flag] });
    assert.equal(crm.requests.length, 0);
    assert.equal(result.audits[0].outcome, 'REJECTED_NEEDS_REVIEW');
  }
});

test('ambiguous existing email returns 502 and performs no write', async () => {
  const crm = new MockCRM([
    { id: '1', properties: { email: lead.email } },
    { id: '2', properties: { email: lead.email } },
  ]);
  const result = await executeOffline(lead, crm);
  assert.equal(result.status, 502);
  assert.equal(result.body.status, 'crm_error');
  assert.equal(crm.requests.length, 1);
  assert.ok(searchURL(crm.requests[0]));
  assert.equal(crm.contacts.length, 2);
});

test('invalid search response is an error, not a create or update', async () => {
  for (const response of [
    {}, { total: 1, results: [] }, { total: 0, results: [{ id: '1' }] },
    { total: 1, results: [{ id: 1 }] }, { total: 1, results: [{ id: ' ' }] },
    { total: 1, results: [{ id: ' 7 ' }] }, { total: 1, results: [{ id: '../7' }] },
    { total: 1, results: [{ id: '7?next=/contacts' }] }, { total: 1, results: [{ id: '7%2F8' }] },
  ]) {
    const requests = [];
    const result = await executeOffline(lead, {
      request: async r => { requests.push(r); return response; },
    });
    assert.equal(result.status, 502);
    assert.equal(requests.length, 1);
    assert.ok(searchURL(requests[0]));
  }
});

test('persistent search failure follows three modeled attempts and returns 502', async () => {
  const requests = [];
  const result = await executeOffline(lead, {
    request: async r => { requests.push(r); throw new Error('Unavailable'); },
  });
  assert.equal(result.status, 502);
  assert.equal(result.attempts, 3);
  assert.ok(requests.every(searchURL));
  assert.equal(result.audits[0].outcome, 'CRM_ERROR_NEEDS_REVIEW');
});

test('transient search failure can recover on a subsequent modeled attempt', async () => {
  const crm = new MockCRM();
  let failed = false;
  const result = await executeOffline(lead, {
    request: async r => {
      if (!failed && searchURL(r)) { failed = true; throw new Error('Unavailable'); }
      return crm.request(r);
    },
  });
  assert.equal(result.status, 200);
  assert.equal(result.attempts, 3);
  assert.equal(crm.contacts.length, 1);
});

test('failed create or update is never retried automatically', async () => {
  for (const exists of [false, true]) {
    const requests = [];
    const result = await executeOffline(lead, {
      request: async r => {
        requests.push(r);
        if (!searchURL(r)) throw new Error('Write failed');
        return exists ? { total: 1, results: [{ id: '7' }] } : { total: 0, results: [] };
      },
    });
    assert.equal(result.status, 502);
    assert.equal(requests.length, 2);
    assert.equal(requests[1].method, exists ? 'PATCH' : 'POST');
  }
});

test('malformed create and update success responses return 502', async () => {
  for (const exists of [false, true]) {
    for (const response of [{}, { id: 1 }, { id: '' }, { id: ' ' }, { id: ' 7 ' }, { id: '../7' }, { id: '7?next=/contacts' }]) {
      const result = await executeOffline(lead, {
        request: async r => searchURL(r)
          ? (exists ? { total: 1, results: [{ id: '7' }] } : { total: 0, results: [] })
          : response,
      });
      assert.equal(result.status, 502);
    }
  }
});

test('parallel search-then-create can produce duplicates in the mock; no atomicity claim', async () => {
  const crm = new MockCRM();
  // Both searches return empty before either write runs. This deliberately demonstrates
  // the race and does not assert how HubSpot handles concurrent writes.
  const outcomes = await Promise.all([executeOffline(lead, crm), executeOffline(lead, crm)]);
  assert.ok(outcomes.every(r => r.body.status === 'CREATED'));
  assert.equal(crm.contacts.length, 2);
  const next = await executeOffline(lead, crm);
  assert.equal(next.status, 502);
  assert.equal(crm.contacts.length, 2);
});
