import test from 'node:test';
import assert from 'node:assert/strict';
import {api, checkedFetch, jwtExpiry} from '../.test-build/api.js';

test('authenticated API 401 notifies only the expired session', async () => {
  globalThis.window = new EventTarget();
  const expired=[];
  window.addEventListener('nexus-session-expired',e=>expired.push(e.detail));
  globalThis.fetch=async()=>new Response(JSON.stringify({detail:'Authentication required'}),{status:401});
  await assert.rejects(api('/documents','old-token'),/session expired/i);
  assert.deepEqual(expired,['old-token']);
  await assert.rejects(api('/auth/login',''),/Authentication required/);
  assert.deepEqual(expired,['old-token']);
  await assert.rejects(checkedFetch('/ask/stream','stream-token'),/session expired/i);
  assert.deepEqual(expired,['old-token','stream-token']);
});
test('JWT expiry is interpreted in milliseconds; invalid JWT does not throw',()=>{
  const payload=Buffer.from(JSON.stringify({exp:123456})).toString('base64url');
  assert.equal(jwtExpiry('header.'+payload+'.signature'),123456000);
  assert.equal(jwtExpiry('broken'),null);
});
test('fetch preserves content type and adds bearer authorization',async()=>{
  globalThis.fetch=async (url,opts)=>{
    assert.equal(url,'/api/v1/ask');
    assert.equal(opts.headers.get('authorization'),'Bearer test');
    assert.equal(opts.headers.get('content-type'),'application/json');
    return new Response('{"ok":true}',{status:200});
  };
  assert.deepEqual(await api('/ask','test',{headers:{'Content-Type':'application/json'}}),{ok:true});
});
