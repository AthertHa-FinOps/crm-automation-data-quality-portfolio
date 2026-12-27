// Offline execution of this repository's committed workflow against an in-memory CRM.
// Supports only the node types and expressions used by this export; not an n8n runtime.
// Run trusted repository code only. No webhook server or network calls are made.
import fs from 'node:fs';
import vm from 'node:vm';

const workflow = JSON.parse(fs.readFileSync(new URL('./workflow.json', import.meta.url), 'utf8'));
const nodes = new Map(workflow.nodes.map(node => [node.name, node]));
const clone = value => JSON.parse(JSON.stringify(value));
const prefix = 'n8n-nodes-base.';

export class MockCRM {
  constructor(contacts = []) {
    this.contacts = clone(contacts);
    this.requests = [];
    this.nextId = Math.max(0, ...contacts.map(contact => Number(contact.id) || 0)) + 1;
  }

  async request({ method, url, body }) {
    this.requests.push({ method, url, body });
    const base = 'https://api.hubapi.com/crm/v3/objects/contacts';
    if (method === 'POST' && url === base + '/search') {
      const filter = body?.filterGroups?.[0]?.filters?.[0];
      if (filter?.propertyName !== 'email' || filter.operator !== 'EQ') {
        throw new Error('Unsupported mock search');
      }
      const results = this.contacts.filter(c => c.properties.email === filter.value);
      return { total: results.length, results: clone(results.slice(0, body.limit)) };
    }
    if (method === 'POST' && url === base) {
      const contact = { id: String(this.nextId++), properties: clone(body.properties) };
      this.contacts.push(contact);
      return clone(contact);
    }
    if (method === 'PATCH' && url.startsWith(base + '/')) {
      const contact = this.contacts.find(c => c.id === url.slice(base.length + 1));
      if (!contact) throw new Error('Contact missing from mock');
      Object.assign(contact.properties, clone(body.properties));
      return clone(contact);
    }
    throw new Error('Unsupported mock request');
  }
}

// Model the graph, including IF branch ordering and HTTP error outputs.
// Retry timing, n8n item pairing, credential handling and network behavior are not modeled.
export async function executeOffline(body, crm) {
  const results = new Map();
  const visited = [];
  const audits = [];
  const responses = [];
  const queue = [{ name: 'Lead Webhook', json: { body } }];
  let attempts = 0;

  function scope(json) {
    return {
      $json: json,
      $input: { first: () => ({ json }) },
      $: name => ({ first: () => ({ json: results.get(name) }) }),
    };
  }

  function evaluate(value, json) {
    if (typeof value !== 'string' || !value.startsWith('={{ ')) return value;
    if (!value.endsWith(' }}')) throw new Error('Unexpected expression syntax');
    return vm.runInNewContext(value.slice(4, -3), scope(json), { timeout: 500 });
  }

  while (queue.length) {
    if (visited.length > 100) throw new Error('Unexpected graph loop');
    const { name, json } = queue.shift();
    const node = nodes.get(name);
    if (!node) throw new Error('Missing node: ' + name);
    visited.push(name);
    const p = node.parameters;
    let output = json;
    let branch = 0;

    switch (node.type) {
      case prefix + 'webhook':
      case prefix + 'noOp':
        break;
      case prefix + 'code': {
        const items = vm.runInNewContext(
          '(function () {\n' + p.jsCode + '\n})()', scope(json), { timeout: 500 }
        );
        if (items.length !== 1) throw new Error('Expected one code-node item');
        output = clone(items[0].json);
        if (name.startsWith('Audit Log')) audits.push(output);
        break;
      }
      case prefix + 'if': {
        const entries = Object.values(p.conditions).flat();
        if (entries.length !== 1) throw new Error('Unsupported IF condition');
        const condition = entries[0];
        if (condition.operation && !['equal', 'equals'].includes(condition.operation)) {
          throw new Error('Unsupported IF operation');
        }
        branch = evaluate(condition.value1, json) === evaluate(condition.value2, json) ? 0 : 1;
        break;
      }
      case prefix + 'set':
        output = Object.fromEntries(p.assignments.assignments.map(
          a => [a.name, evaluate(a.value, json)]
        ));
        break;
      case prefix + 'httpRequest': {
        const request = {
          method: p.method,
          url: evaluate(p.url, json),
          body: JSON.parse(evaluate(p.jsonBody, json)),
        };
        const max = node.retryOnFail ? node.maxTries : 1;
        for (let attempt = 0; attempt < max; attempt++) {
          attempts++;
          try {
            output = await crm.request(request);
            break;
          } catch (error) {
            if (attempt + 1 !== max) continue;
            if (node.onError !== 'continueErrorOutput') throw error;
            output = { error: 'Mock request failed' };
            branch = 1;
          }
        }
        break;
      }
      case prefix + 'respondToWebhook':
        responses.push({
          status: p.options.responseCode,
          body: JSON.parse(evaluate(p.responseBody, json)),
        });
        break;
      default:
        throw new Error('Unsupported node: ' + node.type);
    }
    results.set(name, output);
    for (const edge of workflow.connections[name]?.main?.[branch] ?? []) {
      queue.push({ name: edge.node, json: output });
    }
  }

  if (responses.length !== 1) throw new Error('Expected exactly one response');
  return { ...responses[0], visited, audits, attempts };
}
