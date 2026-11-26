import test from 'node:test';
import assert from 'node:assert/strict';
import {requestWithTimeout} from '../src/request.ts';

test('question request returns the server response without requiring a local PDF',async()=>{
  const original=globalThis.fetch;
  try{const response={ok:true};globalThis.fetch=async(_url,options)=>{assert.ok(options.signal);assert.equal(options.method,'POST');return response;};assert.equal(await requestWithTimeout('http://test/ask',{method:'POST'},100),response);}
  finally{globalThis.fetch=original;}
});
test('unreachable server times out with useful guidance',async()=>{
  const original=globalThis.fetch;
  try{globalThis.fetch=async(_url,options)=>new Promise((_,reject)=>options.signal.addEventListener('abort',()=>reject(new Error('aborted'))));await assert.rejects(requestWithTimeout('http://test/ask',{},2),/server did not respond/);}
  finally{globalThis.fetch=original;}
});
