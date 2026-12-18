(() => {
  'use strict';
  const data = __DATA__;
  const $ = id => document.getElementById(id);
  const tags = Object.keys(data.languages);
  const tr = (id, lang = $('ui').value) => data.copy[id][tags.indexOf(lang)];
  const normalize = s => s.normalize('NFKC').toLowerCase().replace(/\p{Cf}/gu, '');
  const splitNames = s => s.split(/[,，、;；]/).map(x => x.trim()).filter(Boolean);
  const escape = value => String(value).replace(/[&<>"']/g, c => ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'}[c]));
  const rules = Object.fromEntries(Object.entries(data.rules).map(([k,v]) => [k,new RegExp(v,'iu')]));
  const [positive, mention, negative, review, absent] = data.labels;
  const kinds = ['unbranded','branded'];
  const states = ['valid','refused','empty','truncated','failed'];
  const redact = (s, key = '') => (key ? s.split(key).join('[REDACTED]') : s)
    .replace(/\b(?:sk-[\w-]{10,}|(?:gh[pousr]_|github_pat_)[\w-]{12,}|AIza[\w-]{30,})/gi, '[REDACTED]')
    .replace(/\bbearer\s+[^\s"'<>]+/gi, 'Bearer [REDACTED]');
  let plan, result, busy = false, stopped = false;
  const intentKeys=['discover','price','setupIntent','risk','migration','choice','other'];
  const cleanText = (s,max=900) => typeof s==='string' && s.trim() && s.length<=max && redact(s)===s;
  const ambiguous = /^(kit|apple|notion|linear|cursor|bolt|monday|box|square|stripe|buffer|slack|teams|zoom)$/i;
  const idOf = (r) => JSON.stringify([r.prompt_id,r.model,r.run]);
  const count = s => s.prompts.length * data.models.length * s.runs;
  const suffix = lang => ' '+data.templates[lang].answer+' '+data.templates[lang].style;
  const fail = message => {throw Error(message);};
  const message = e => tr(Object.hasOwn(data.copy,e.message) ? e.message : 'invalid');
  const encoded = obj => JSON.stringify(obj,(_,v)=>v && typeof v==='object' && !Array.isArray(v) ?
    Object.fromEntries(Object.keys(v).sort().map(k=>[k,v[k]])) : v);
  async function digest(prompts) {
    const bytes=new TextEncoder().encode(encoded(prompts));
    return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)), b=>b.toString(16).padStart(2,'0')).join('');
  }

  function pattern(names) {
    const terms = [...names].sort((a,b) => b.length - a.length).map(s =>
      s.replace(/[.*+?^${}()|[\]\\]/g,'\\$&').replace(/ /g,'\\s+'));
    const word = '(?!\\p{Script=Han})[\\p{L}\\p{N}_]';
    return new RegExp(`(?<!${word})(?:${terms.join('|')})(?!${word})`, 'giu');
  }

  function build() {
    const target = $('brand').value.trim(), rivals = splitNames($('rivals').value).map(s=>s.split('|').map(x=>x.trim()).filter(Boolean));
    const field = $('industry').value.trim(), task = $('task').value.trim();
    const market = $('market').value, templates = data.templates[market];
    if (!target || !rivals.length || !task || !field) throw Error('required');
    const entries = [[target,[target,...splitNames($('aliases').value)]], ...rivals.map(n => [n[0],n])];
    if(entries.some(([name])=>!name)) fail('required');
    const all = entries.flatMap(([,names]) => names.map(normalize));
    if (all.includes('') || new Set(all).size !== all.length) throw Error('duplicate');
    const brands = Object.fromEntries(entries);
    const vars = {field, task, comparison: entries.map(e=>e[0]).join(' vs ')};
    const prompts = kinds.flatMap((kind, i) => {
      const rows = presetActive ? data.preset[market][kind] : [...templates[kind]];
      if(!presetActive && kind==='unbranded') {
        rows[3]=tr('scalePrompt',market);
        rows[6]=tr('adoptPrompt',market);
      }
      return rows.slice(0, $('size').value === 'full' ? rows.length : [4,2][i]).map((row,j) => ({
        id: kind[0].toUpperCase() + (j+1), kind,
        text: row.replace(/\{(field|task|comparison)\}/g, (_,k) => vars[k]) + suffix(market)
      }));
    });
    if (prompts.length * data.models.length > 30) throw Error('error');
    if (prompts.some(q => q.kind === 'unbranded' && pattern(all).test(normalize(q.text)))) throw Error('leak');
    const topics=Object.fromEntries(prompts.map(q=>[q.id,q.kind==='branded'?'choice':(['discover','price','setupIntent','risk','migration','other','setupIntent'][Number(q.id.slice(1))-1])]));
    const spec = {target, brands, prompts, language:market, topics,field,task,runs:1};
    if (redact(JSON.stringify(spec)) !== JSON.stringify(spec)) throw Error('badKey');
    return spec;
  }

  function direction(s, hit) {
    const left = s.slice(0,hit.index).split(/[;；]/).at(-1).replace(/[*`]/g,'').trimStart();
    const right = s.slice(hit.index + hit[0].length).split(/[;；]/)[0].replace(/[*`]/g,'');
    if (rules.UNCERTAIN.test(left+' '+right) || /(?:no evita|не избегайте|不要避免使用|\b(?:not|never|don['’]t)\s+(?:avoid|skip))\s*$/i.test(left)) return review;
    if (rules.NEG_BEFORE.test(left) || rules.NEG_AFTER.test(right)) return negative;
    if (/^\s+(?:is (?:a )?(?:terrible|awful|unreliable|unsafe)|es (?:pésimo|terrible)|ужасен)/i.test(right) || /^很糟糕/.test(right)) return negative;
    if (/\b(?:not|never|neither|nor|isn['’]t|wouldn['’]t|don['’]t|can['’]t)\b/i.test(left) || /^\s+(?:is not|isn['’]t|might|may|could)\b/i.test(right)) return review;
    if (rules.POS_BEFORE.test(left) || rules.POS_AFTER.test(right) || /^\s+is the clear winner\b/i.test(right)) {
      if (/\b(?:and|or|than|over|avoid|skip)\s*$/i.test(left) || /^\s+(?:and|or|alternatives?|competitors?|replacements?)\b|^['’]s\b/i.test(right)) return review;
      return positive;
    }
    return /\b(?:recommend|prefer|choose|avoid|pick)\s+$/i.test(left) ? review : mention;
  }

  function classify(text, names) {
    const labels = new Set(), evidence = [], regex = pattern(names);
    for (const s of text.split(/(?<=[.!?])\s+|(?<=[。！？])\s*|[\r\n]+/u)) {
      const hits = [...s.matchAll(regex)].filter(h=>!(h[0].toLowerCase()==='kit' && /\b(?:starter|tool|press|media|development|welcome)\s+$/i.test(s.slice(0,h.index))));
      if (hits.length) evidence.push(s);
      hits.forEach(hit => labels.add(direction(s,hit)));
    }
    const label = labels.has(review) || (labels.has(positive) && labels.has(negative)) ? review :
      [negative,positive,mention].find(k => labels.has(k)) || absent;
    const uncertain = evidence.length>0 && names.some(n=>ambiguous.test(n));
    return {label:uncertain?review:label,evidence,ambiguous:uncertain,manual_check:evidence.some(s => rules.CLAIM.test(s))};
  }

  async function request(q, model, key, brands, lang, run=1) {
    const start = performance.now(), controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 45000);
    const r = {prompt_id:q.id,kind:q.kind,model,actual_model:null,utc:new Date().toISOString(),run,
      finish_reason:null,usage:null,answer:'',assessments:{},error:null,status:'failed'};
    try {
      const response = await fetch(data.endpoint, {method:'POST',redirect:'error',credentials:'omit',
        cache:'no-store',referrerPolicy:'no-referrer',signal:controller.signal,
        headers:{'Content-Type':'application/json',Authorization:'Bearer '+key},
        body:JSON.stringify({model,messages:[{role:'user',content:q.text}],max_tokens:data.maxTokens})});
      if (response.status !== 200) { r.error = 'HTTP '+response.status; return r; }
      const obj = await response.json(), choice = obj.choices[0], msg = choice.message;
      if (typeof obj.model === 'string') r.actual_model = redact(obj.model,key);
      const usage = Object.fromEntries(['prompt_tokens','completion_tokens','total_tokens']
        .filter(k=>Number.isSafeInteger(obj.usage?.[k])).map(k=>[k,obj.usage[k]]));
      if (Object.keys(usage).length) r.usage=usage;
      const text = msg.content || msg.refusal || '';
      if (typeof text !== 'string' || typeof choice.finish_reason !== 'string') throw Error();
      r.answer = redact(text,key);
      r.finish_reason = redact(choice.finish_reason,key);
      if (['length','max_tokens'].includes(r.finish_reason)) r.status='truncated';
      else if (r.finish_reason === 'content_filter' || msg.refusal || rules.REFUSAL.test(text.trim())) r.status='refused';
      else if (r.finish_reason !== 'stop') r.error='Unexpected finish reason';
      else if (!text.trim()) r.status='empty';
      else if (lang && wrongLanguage(text,lang)) { r.status='failed'; r.error='language'; }
      else {
        r.assessments = Object.fromEntries(Object.entries(brands).map(([name,aliases]) => [name,classify(r.answer,aliases)]));
        r.status='valid';
      }
    } catch (err) { r.error = err.name === 'AbortError' ? 'Timeout' : 'Request failed'; }
    finally { clearTimeout(timeout); r.elapsed_ms=Math.round(performance.now()-start); }
    return r;
  }

  async function scan(spec, key) {
    const hash = await digest(spec.prompts);
    const jobs = spec.prompts.flatMap(q=>data.models.flatMap(m=>Array.from({length:spec.runs},(_,i)=>[q,m,i+1])));
    const records = [];
    let next = 0, done = 0;
    const progress = () => {
      $('meter').max=jobs.length; $('meter').value=done;
      $('status').textContent=`${tr('busy')} ${done}/${jobs.length}`;
    };
    progress();
    async function worker() {
      while (!stopped && next < jobs.length) {
        const i=next++, [q,m,run]=jobs[i];
        records[i]=await request(q,m,key,spec.brands,spec.language,run);
        if (/^HTTP (401|402|403)$/.test(records[i].error)) stopped=true;
        done++; progress();
        if (i===0) return;
      }
    }
    // Authenticate with the first real question. No additional probe or retry.
    await worker();
    await Promise.all(Array.from({length:4},worker));
    for (const [q,model,run] of jobs.slice(next)) records.push({model,run,kind:q.kind,prompt_id:q.id,
      status:'failed',error:'stopped',actual_model:null,finish_reason:null,utc:null,usage:null,elapsed_ms:0,answer:'',assessments:{}});
    return {...spec,records,prompt_set_hash:hash,max_tokens:data.maxTokens,created_utc:new Date().toISOString(),
      endpoint:data.endpoint,models:data.models,timeout:45,concurrency:4,classifier_version:data.version,demo:false};
  }

  function table(headers, rows) {
    const cols = headers.map(k=>`<th>${escape(tr(k))}</th>`).join('');
    return `<div class="sheet responsive"><table><thead><tr>${cols}</tr></thead><tbody>`+
      rows.map(row=>'<tr>'+row.map((v,i)=>`<td data-label="${escape(tr(headers[i]))}">${escape(v)}</td>`).join('')+'</tr>').join('')+'</tbody></table></div>';
  }

  function render({snapshot:s,sample,previous,ideas},interactive=true) {
    if (previous) return comparison(previous,s);
    const names=Object.keys(s.brands), valid=s.records.filter(r=>r.status==='valid').length;
    let html=`<h1>${names.map(escape).join(' vs ')}</h1><p>${escape(s.created_utc)} · ${escape(data.languages[s.language || 'en'])} · ${tr('valid')}: ${valid}/${s.records.length}</p>`;
    if (sample) html+=`<p class="notice">${tr('sample')}</p>`;
    html+=qualityNotes(s);
    if(hasReviews(s)) html+=`<p class="flag">${tr('manualNote')}</p>`;
    if (s.demo) html+=`<p class="demo">${tr('synthetic')}</p>`;
    html+=brief(s);
    if (ideas) html+=`<article><h3>${tr('hypothesis')}</h3><p class="recommendation">${escape(ideas)}</p></article>`;
    html+=`<p>${tr('caution')}</p><p class="muted">${tr('method')}</p>`;
    const quality=[];
    html+=`<h2>${tr('unbranded')} · ${tr('rate')}</h2><div class="grid">`;
    for (const model of s.models) {
      const group=s.records.filter(r=>r.model===model && r.kind==='unbranded' && r.status==='valid');
      html+=`<article><h3>${escape(model)}</h3>`;
      for (const name of names) {
        const n=group.length, hits=group.filter(r=>r.assessments[name].label!==absent).length;
        html+=`<div class="metric ${name===s.target?'target':'rival'}"><div class="row"><b>${escape(name)}</b><strong>${rate(hits,n)}</strong></div>`;
        html+=(n>=5 ? `<progress max="${n}" value="${hits}"></progress>` : '')+'</div>';
      }
      html+='</article>';
    }
    html+='</div>';
    for (const kind of kinds) {
      const rows=[];
      html+=`<h2>${tr(kind)}</h2>`;
      for (const model of s.models) {
        const records=s.records.filter(r=>r.kind===kind && r.model===model);
        const good=records.filter(r=>r.status==='valid');
        quality.push([model,tr(kind),...states.map(state=>records.filter(r=>r.status===state).length)]);
        for (const name of names) {
          const labels=good.map(r=>r.assessments[name].label), n=labels.length;
          const hits=labels.filter(l=>l!==absent).length;
          rows.push([model,name,rate(hits,n),
            ...data.labels.map(k=>labels.filter(label=>label===k).length)]);
        }
      }
      html+=table(['model','name','rate',...data.labels],rows);
    }
    html+=`<h2>${tr('quality')}</h2>`+table(['model','type',...states],quality)+`<h2>${tr('answers')}</h2>`;
    for (const q of s.prompts) {
      html+=`<details id="ref-${escape(q.id)}"><summary><small>${escape(q.id)} · ${tr(q.kind)}</small>${escape(q.text)}</summary><div class="grid">`;
      for (const r of s.records.filter(r=>r.prompt_id===q.id)) {
        const reason=['stopped','language'].includes(r.error)?tr(r.error==='language'?'languageFlag':'stopped'):r.error||r.finish_reason||'N/A';
        html+=`<article><h3>${escape(r.model)} · #${r.run} · ${tr(r.status)}</h3><p class="muted">${escape(r.actual_model || 'N/A')} · ${escape(r.utc||'—')} · ${escape(r.elapsed_ms)} ms · ${escape(r.usage?.total_tokens ?? 'N/A')} tokens · ${escape(reason)}</p>`;
        for (const [name,a] of Object.entries(r.assessments)) {
          html+=`<div><b>${escape(name)}</b> <span class="tag c${data.labels.indexOf(a.label)}">${tr(a.label)}</span> ${a.manual_check?'<span class="tag c3">'+tr('check')+'</span>':''} ${a.ambiguous?'<span class="tag c3">'+tr('ambiguity')+'</span>':''}</div>`;
          html+=a.evidence.map(e=>`<blockquote>${escape(e)}</blockquote>`).join('');
          if(a.original_label) html+=`<small>${tr('originalLabel')}: ${tr(a.original_label)}</small>`;
          if(interactive&&!sample&&!s.demo&&a.evidence.length) html+=`<label class="reviewer">${tr('manual')} · ${escape(name)}<select data-row="${s.records.indexOf(r)}" data-brand="${escape(name)}">${data.labels.map(label=>option(label,tr(label),a.label===label)).join('')}</select></label>`;
        }
        html+=`<small>${tr('original')}</small><pre>${escape(r.answer)}</pre></article>`;
      }
      html+='</div></details>';
    }
    return html+`<small>SHA-256: ${escape(s.prompt_set_hash)} · ${escape(s.classifier_version)}</small>`;
  }

  function download(text,type,file) {
    const url=URL.createObjectURL(new Blob([text],{type}));
    const link=document.createElement('a'); link.href=url; link.download=file; link.click();
    setTimeout(()=>URL.revokeObjectURL(url),30000);
  }
  function show(id) {
    for (const section of ['setup','review','results','library']) $(section).hidden=section!==id;
    $('storeNotice').textContent='';
    $('key').value=''; $('keyError').textContent=''; $('setupError').textContent='';
    window.scrollTo(0,0);
  }
  function showResults(snapshot,sample=false,previous=null) {
    result={snapshot:structuredClone(snapshot),sample,previous}; $('report').innerHTML=render(result); show('results');
    $('saveResult').hidden=!!(previous||sample||snapshot.demo);
    $('snapshot').hidden=!!previous;
    $('advice').hidden=!!previous||snapshot.demo||!snapshot.records.some(r=>r.status==='valid');
  }
  function estimate() {
    const quick=$('size').value==='quick';
    $('nU').textContent=quick?4:7; $('nB').textContent=quick?2:3;
    $('total').textContent=`${quick?12:20} ${tr('requests')}`;
    if(plan) updateCost();
  }
  /* workspace */
  /* insights */
  function placeholders() {
    for (const [id,k] of [['industry','sampleField'],['task','sampleTask']]) {
      const input=$(id);
      if (input.value && input.value===input.placeholder) input.value=tr(k,$('market').value);
      input.placeholder=tr(k,$('market').value);
    }
  }
  function translate() {
    document.documentElement.lang=$('ui').value;
    document.querySelectorAll('[data-t]').forEach(el=>el.textContent=tr(el.dataset.t));
    $('description').placeholder=tr('aidetail');
    $('aliases').placeholder=tr('comma'); $('rivals').title=tr('comma');
    $('setupError').textContent=''; $('keyError').textContent=''; estimate();
    if (plan) questions();
    if (!$('library').hidden) library();
    if (result) {
      const expanded=[...$('report').querySelectorAll('details')].map(el=>el.open);
      $('report').innerHTML=render(result);
      $('report').querySelectorAll('details').forEach((el,i)=>el.open=!!expanded[i]);
    }
  }
  for (const id of ['ui','market']) {
    for (const [tag,name] of Object.entries(data.languages)) $(id).add(new Option(name,tag));
    const preferred=(location.hash.slice(1)||navigator.language).toLowerCase().split('-')[0];
    $(id).value=tags.find(tag=>tag.split('-')[0]===preferred)||'en';
  }
  $('ui').onchange=translate; $('market').onchange=()=>{
    placeholders();
    if (presetActive) {
      const {field,task}=data.preset[$('market').value];$('industry').value=field;$('task').value=task;
    }
  }; $('size').onchange=estimate;
  $('example').onclick=()=>{
    if(!allowReplace()) return;
    reset();
    $('brand').value='Mailchimp'; $('rivals').value='Brevo, Kit'; $('aliases').value='';
    for (const id of ['industry','task']) $(id).value=$(id).placeholder;
    $('setupError').textContent='';
  };
  $('clear').onclick=()=>{if(allowReplace()) reset();};
  $('mobileDemo').onclick=$('demo').onclick=()=>showResults(data.example,true);
  $('back').onclick=$('edit').onclick=()=>{if(!busy) show('setup');};
  $('preview').onclick=()=>{
    try {
      const source=setupSignature();
      if(plan && source===draftSource) {show('review');questions();return;}
      if(plan && draftSource && !confirm(tr('inputsChanged'))) return;
      const spec=build();spec.preset=presetActive;spec.name=`${spec.target} · ${data.languages[spec.language]}`;
      validate(spec);draftSource=source;reviewPlan(spec);
    }catch(err) {$('setupError').textContent=message(err);$('setupError').scrollIntoView({block:'center'});}
  };
  $('run').onclick=async()=>{
    if (busy) return;
    let key=$('key').value.trim(); $('key').value='';
    try {
      const spec=readDraft();
      if (!updateCost()) return;
      if (spec.prompts.some(q=>wrongLanguage(textOf(q),spec.language))) fail('blockedLanguage');
      if (!/^[!-~]+$/.test(key) || JSON.stringify(spec).includes(key)) fail('badKey');
      busy=true;stopped=false; $('keyError').textContent=''; $('progress').hidden=false;
      $('progress').scrollIntoView({block:'nearest'});
      for (const el of document.querySelectorAll('header button,#ui,#review :is(button,input,textarea,select)')) el.disabled=el.id!=='stop';
      const snapshot=await scan(spec,key);
      showResults(snapshot,false);
      if($('keep').checked && snapshot.records.some(r=>r.status==='valid')) $('saveResult').click();
    } catch(e) { $('keyError').textContent=message(e); }
    finally {
      key=''; busy=false; $('progress').hidden=true;
      for (const el of document.querySelectorAll('header button,#ui,#review :is(button,input,textarea,select)')) el.disabled=false;
    }
  };
  $('save').onclick=()=>{
    const html=`<!doctype html><html lang="${$('ui').value}"><head><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Open GEO Monitor</title><style>${data.styles}</style></head><body><main><header><b>OPEN GEO MONITOR</b></header>${render(result,false)}</main><footer><a href="https://www.cometapi.com/quickstart/?utm_source=github&amp;utm_medium=oss_owned&amp;utm_campaign=geo-spy&amp;utm_content=report_footer">${tr('get')} ↗</a></footer></body></html>`;
    download(html,'text/html;charset=utf-8',fileName(result.snapshot,result.previous?'comparison.html':'report.html'));
  };
  $('snapshot').onclick=()=>download(JSON.stringify(result.snapshot,null,2),'application/json',fileName(result.snapshot,'snapshot.json'));
  $('csv').onclick=exportCsv;
  $('print').onclick=()=>window.print();
  $('report').onchange=e=>{
    const el=e.target.closest('select[data-brand]');if(!el)return;
    const a=result.snapshot.records[Number(el.dataset.row)].assessments[el.dataset.brand];
    const original=a.original_label||a.label;
    a.label=el.value;
    if(a.label===original)delete a.original_label;else a.original_label=original;
    delete result.ideas;
    const id=el.closest('details').id;
    $('report').innerHTML=render(result);$(id).open=true;$(id).scrollIntoView();
    $('saveResult').hidden=true;
  };
  $('report').onclick=e=>{
    const link=e.target.closest('a[href^="#ref-"]');
    if(link){e.preventDefault();const detail=$(link.hash.slice(1));if(detail){detail.open=true;detail.scrollIntoView();}}
  };
  window.addEventListener('pagehide',()=>{$('key').value='';$('aiKey').value='';});
  placeholders(); translate();restore();
})();
