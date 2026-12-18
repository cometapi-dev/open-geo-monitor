  const storeKey='geo-monitor.projects.v2';
  let projects=[], presetActive=false, activeId=null, draftSource='', timeline=[];
  const textOf = q => q.text.endsWith(suffix(plan.language)) ? q.text.slice(0,-suffix(plan.language).length) : q.text;
  const same = (a,b) => encoded(a)===encoded(b);
  const uid = () => crypto.randomUUID();
  const setupSignature=()=>JSON.stringify(['brand','rivals','aliases','industry','task','market','size'].map(id=>$(id).value));
  const option = (key,name,selected) => `<option value="${escape(key)}" ${selected?'selected':''}>${escape(name)}</option>`;
  const dateText = iso => new Date(iso).toLocaleString($('ui').value,{timeZone:'UTC',hour12:false})+' UTC';
  function validate(spec, snapshot=false) {
    const {target,brands,language,prompts,runs}=spec;
    if (!cleanText(target,100) || !Object.hasOwn(brands,target) || !tags.includes(language) ||
        !Array.isArray(prompts) || !prompts.length || prompts.length>90 || !Number.isInteger(runs) || runs<1 || runs>5) fail('invalid');
    const entries=Object.entries(brands);
    if(entries.length<2 || entries.length>30) fail('invalid');
    const seen=new Set(), ids=new Set(), texts=new Set();
    for(const [name,aliases] of entries) {
      if(!Array.isArray(aliases) || aliases[0]!==name || aliases.length>40) fail('invalid');
      for(const alias of aliases) {
        if(!cleanText(alias,180) || !normalize(alias)) fail('invalid');
        if(seen.has(normalize(alias))) fail('duplicate');
        seen.add(normalize(alias));
      }
    }
    for(const q of prompts) {
      if(!cleanText(q.text,1500) || !/^[A-Za-z0-9_-]{1,40}$/.test(q.id) || typeof q.id!=='string' ||
          ids.has(q.id) || texts.has(normalize(q.text.trim())) || !kinds.includes(q.kind) ||
          (!snapshot && (!intentKeys.includes(spec.topics[q.id]) || q.text.trim()===suffix(language).trim()))) fail('invalid');
      ids.add(q.id); texts.add(normalize(q.text.trim()));
      const named=entries.filter(([,names])=>pattern(names.map(normalize)).test(normalize(q.text))).map(([n])=>n);
      if(q.kind==='unbranded' && named.length) fail('leak');
      if(q.kind==='branded' && !(named.includes(target) && named.length>=2)) fail('invalid');
    }
    if(!snapshot && (!cleanText(spec.name,100) || !cleanText(spec.field,150) || !cleanText(spec.task,350) || ![1,2,3,5].includes(runs))) fail('invalid');
    if(redact(JSON.stringify(spec))!==JSON.stringify(spec)) fail('badKey');
  }

  function wrongLanguage(text, lang) {
    const words=text.toLowerCase().match(/\p{L}+/gu)||[];
    const han=(text.match(/\p{Script=Han}/gu)||[]).length;
    const cyr=(text.match(/\p{Script=Cyrillic}/gu)||[]).length;
    if(lang==='zh-Hant') return cyr>=12 || (han===0 && words.length>=6);
    if(lang==='ru') return han>=5 || (cyr===0 && words.length>=6);
    if(han>=5 || cyr>=12) return true;
    const score = lex => new Set(words.filter(w=>lex.includes(w))).size;
    const en=score(['the','and','with','for','to','of','is','are','your','this','use','it','on','you','can','recommend']);
    const es=score(['el','la','las','una','y','con','para','de','es','que','los','se','en','puedes','recomiendo']);
    return lang==='es' ? en>=3 && es===0 : es>=3 && en===0;
  }

  function updateCost() {
    const n=count(plan), limit=Number($('limit').value);
    $('estimate').textContent=`${n} ${tr('requests')}`;
    $('breakdown').textContent=`${plan.prompts.length} × 2 × ${plan.runs} · ${data.models.join(' / ')}`;
    const over=!Number.isInteger(limit) || limit<1 || limit>180 || n>limit;
    $('keyError').textContent=over?tr('over'):'';
    return !over;
  }
  function questions() {
    $('prompts').innerHTML=plan.prompts.map((q,i)=>`<div class="question prompt" data-index="${i}">
      <div class="tools"><b>${escape(q.id)}</b><select aria-label="${tr('type')}">${kinds.map(k=>option(k,tr(k),k===q.kind)).join('')}</select>
      <select aria-label="${tr('intent')}">${intentKeys.map(k=>option(k,tr(k),k===plan.topics[q.id])).join('')}</select>
      <button class="text" aria-label="${tr('remove')} ${escape(q.id)}">${tr('remove')}</button></div>
      <textarea maxlength="1200" aria-label="${escape(q.id)}">${escape(textOf(q))}</textarea>
      <small class="signal">${escape(suffix(plan.language))}</small><small class="warn"></small></div>`).join('');
    for(const row of $('prompts').children) {
      const i=Number(row.dataset.index), q=plan.prompts[i], input=row.querySelector('textarea');
      const [kind,intent]=row.querySelectorAll('select');
      const note=()=>{
        const leak=q.kind==='unbranded' && pattern(Object.values(plan.brands).flat().map(normalize)).test(normalize(q.text));
        row.querySelector('.warn').textContent=leak?tr('leak'):wrongLanguage(input.value,plan.language)?tr('languageFlag'):'';
      };
      input.oninput=()=>{q.text=input.value.trim()+suffix(plan.language);note();};
      kind.onchange=()=>{q.kind=kind.value;note();};
      intent.onchange=()=>{plan.topics[q.id]=intent.value;};
      row.querySelector('button').onclick=()=>{plan.prompts.splice(i,1);delete plan.topics[q.id];questions();};
      note();
    }
    updateCost();
  }
  function append(lines) {
    if(plan.prompts.length+lines.length>90) { $('keyError').textContent=tr('over');return; }
    for(const text of lines) {
      let n=1;while(plan.prompts.some(q=>q.id==='Q'+n)) n++;
      const id='Q'+n;
      plan.prompts.push({id,kind:'unbranded',text:text.trim()+suffix(plan.language)});plan.topics[id]='other';
    }
    questions(); $('bulk').value='';$('prompts').lastElementChild?.querySelector('textarea').focus();
  }
  function readDraft() {
    plan.name=$('projectName').value.trim();
    validate(plan); return structuredClone(plan);
  }
  function reviewPlan(spec,id=null) {
    activeId=id;plan=structuredClone(spec);draftSource=setupSignature(); $('projectName').value=spec.name;
    $('runs').value=String(plan.runs);$('toLang').value=tags.find(k=>k!==plan.language);
    $('keep').checked=!!id; $('bulk').value='';$('limit').value='30';
    show('review');questions();
  }
  function setFields(spec) {
    $('market').value=spec.language;placeholders();$('brand').value=spec.target;
    $('aliases').value=spec.brands[spec.target].slice(1).join(', ');
    $('rivals').value=Object.entries(spec.brands).filter(([n])=>n!==spec.target).map(([,a])=>a.join(' | ')).join(', ');
    $('industry').value=spec.field;$('task').value=spec.task;
    presetActive=!!spec.preset;
  }
  function loadPreset() {
    if(!allowReplace()) return;
    const language=$('market').value, {field,task}=data.preset[language];
    setFields({target:'CometAPI',brands:{CometAPI:['CometAPI','Comet API'],OpenRouter:['OpenRouter','Open Router'],APIMart:['APIMart','API Mart'],'Kie AI':['Kie AI','Kie.ai']},field,task,language,preset:true});
    draftSource='';$('setupError').textContent='';
  }
  function allowReplace(){return !['brand','rivals','industry','task','aliases'].some(id=>$(id).value.trim()) || confirm(tr('replace'));}
  function project(spec,id=uid(),history=[]) {return {format:'geo-project-v2',id,spec,history};}
  let previousStorage=null;
  function commit(list) {
    const payload=JSON.stringify(list);
    if(redact(payload)!==payload) fail('badKey');
    try {
      if(window.localStorage.getItem(storeKey)!==previousStorage) fail('storage');
      window.localStorage.setItem(storeKey,payload);
      previousStorage=payload;
    } catch {fail('storage');}
    projects=list;$('storeNotice').textContent=tr('saved');
  }
  function saveProject(spec,snapshot=null) {
    const existing=projects.find(p=>p.id===activeId);
    const history=existing?[...existing.history]:[];
    if(snapshot && !history.some(s=>same(s,snapshot))) history.push(structuredClone(snapshot));
    const entry=project(structuredClone(spec),existing?.id,history);
    commit([entry,...projects.filter(p=>p.id!==entry.id)]);
    activeId=entry.id;$('keep').checked=true;
  }
  function specOf(s) {
    return {name:s.name || s.target+' · '+(s.language||'en'),field:s.field||'—',task:s.task||'—',target:s.target,preset:!!s.preset,
      brands:s.brands,language:s.language||'en',runs:s.runs,prompts:s.prompts,topics:s.topics||Object.fromEntries(s.prompts.map(q=>[q.id,'other']))};
  }
  async function checkSnapshot(s) {
    const spec=specOf(s);validate(spec,true);
    if(!cleanText(s.created_utc,60)||!Number.isFinite(Date.parse(s.created_utc))||typeof s.demo!=='boolean'||!cleanText(s.classifier_version,45)||
       !Number.isInteger(s.max_tokens)||!Array.isArray(s.models)||!s.models.length||s.models.length>30||new Set(s.models).size!==s.models.length||!s.models.every(m=>cleanText(m,100))||
       !Array.isArray(s.records)||s.records.length>180||await digest(s.prompts)!==s.prompt_set_hash ||
       redact(JSON.stringify(s))!==JSON.stringify(s)) fail('invalid');
    const slots=new Map();
    for(const q of s.prompts) for(const model of s.models) for(let run=1;run<=s.runs;run++) slots.set(idOf({prompt_id:q.id,model,run}),q.kind);
    for(const r of s.records) {
      if(!slots.has(idOf(r))||slots.get(idOf(r))!==r.kind||!states.includes(r.status)||typeof r.answer!=='string'||
        (r.actual_model!=null && !cleanText(r.actual_model,160))||!r.assessments||typeof r.assessments!=='object') fail('invalid');
      slots.delete(idOf(r));
      if(r.status==='valid' && (!r.answer.trim()||!same(Object.keys(r.assessments).sort(),Object.keys(s.brands).sort()))) fail('invalid');
      if(r.status!=='valid' && Object.keys(r.assessments).length) fail('invalid');
      for(const a of Object.values(r.assessments)) {
        if(a.original_label!==undefined&&!data.labels.includes(a.original_label)) fail('invalid');
        if(!data.labels.includes(a.label)||!Array.isArray(a.evidence)||!a.evidence.every(e=>typeof e==='string'&&r.answer.includes(e))) fail('invalid');
      }
    }
    if(slots.size) fail('invalid');
  }
  async function checkedProject(p) {
    if(p?.format!=='geo-project-v2'||!cleanText(p.id,60)||!Array.isArray(p.history)) fail('invalid');
    validate(p.spec);
    for(const snapshot of p.history) await checkSnapshot(snapshot);
    return p;
  }
  function exportProject(entry){download(JSON.stringify(entry,null,2),'application/json',fileName(entry.spec,'project.json'));}
  function fileName(s,ext){return [s.target,s.language||'en',(s.created_utc||new Date().toISOString()).slice(0,19).replace(/:/g,'-'),ext].join('-').replace(/[<>:"/\\|?*\x00-\x1f]/g,'_');}

  function library() {
    const box=$('workspace');box.replaceChildren();$('libraryError').textContent='';$('compareError').textContent='';timeline=[];
    if(!projects.length) box.textContent=tr('emptyLibrary');
    for(const p of projects) {
      const card=document.createElement('article');box.append(card);
      const {spec}=p;
      card.innerHTML=`<h3>${escape(spec.name)}</h3><p>${escape(data.languages[spec.language])} · ${count(spec)} ${tr('requests')} · ${tr('history')}: ${p.history.length}</p>
        <div class="tools"><button class="new">${tr('repeat')}</button><button>${tr('backup')}</button><button class="text">${tr('remove')}</button></div>`;
      const [again,backup,remove]=card.querySelectorAll('button');
      again.onclick=()=>{setFields(spec);draftSource='';reviewPlan(spec,p.id);};
      backup.onclick=()=>exportProject(p);
      remove.onclick=()=>{if(confirm(tr('delete'))) try{commit(projects.filter(e=>e.id!==p.id));library();}catch(e){$('libraryError').textContent=message(e);}};
      for(const s of [...p.history].reverse()) {
        timeline.push(s);
        const row=document.createElement('div');row.className='row insight';
        row.innerHTML=`<span>${escape(dateText(s.created_utc))} · ${escape(s.language||'en')} · ${s.records.filter(r=>r.status==='valid').length}/${s.records.length}</span><button class="text">${tr('open')}</button>`;
        row.querySelector('button').onclick=()=>{activeId=p.id;showResults(s);$('saveResult').hidden=true;};card.append(row);
      }
      if(p.history.length>=2) card.insertAdjacentHTML('beforeend',historyChart(p.history));
    }
    timeline.sort((a,b)=>Date.parse(a.created_utc)-Date.parse(b.created_utc));
    $('compareBox').hidden=timeline.length<2;
    for(const id of ['before','after']) $(id).innerHTML=timeline.map((s,i)=>option(i,`${s.name||s.target} · ${s.language||'en'} · ${dateText(s.created_utc)}`,i===timeline.length-(id==='before'?2:1))).join('');
    const rows=[];
    for(const s of timeline) for(const m of s.models) {
      const group=s.records.filter(r=>r.kind==='unbranded'&&r.model===m&&r.status==='valid');
      rows.push([s.demo?tr('synthetic'):s.target,data.languages[s.language||'en'],dateText(s.created_utc),m,rate(group.filter(r=>has(r,s.target)).length,group.length)]);
    }
    if(rows.length) box.insertAdjacentHTML('beforeend',`<h2>${tr('history')}</h2><p>${tr('languagesNote')}</p>`+table(['name','market','history','model','rate'],rows));
  }

  $('files').onchange=async()=>{
    try {
      const list=[];
      for(const file of $('files').files) {
        if(file.size>5000000) fail('invalid');
        const obj=JSON.parse(await file.text(),(k,v)=>{
          if(/^(?:api[_-]?key|cometapi[_-](?:api[_-])?key|authorization|password|access_token|secret)$/i.test(k)) fail('badKey');
          return v;
        });
        if(obj.format==='geo-project-v2') {await checkedProject(obj);list.push({...obj,id:uid()});}
        else {await checkSnapshot(obj);const spec=specOf(obj);validate(spec);list.push(project(spec,uid(),[obj]));}
      }
      if(list.length) {commit([...list,...projects]);library();}
    }catch(e){$('libraryError').textContent=message(e);}
    finally{$('files').value='';}
  };
  $('projects').onclick=()=>{if(!busy){show('library');library();}};
  $('import').onclick=()=>$('files').click();
  $('savePlan').onclick=()=>{try{saveProject(readDraft());$('keyError').textContent='';}catch(e){$('keyError').textContent=message(e);}};
  $('backup').onclick=()=>{try{exportProject(project(readDraft(),activeId||uid(),projects.find(p=>p.id===activeId)?.history||[]));}catch(e){$('keyError').textContent=message(e);}};
  $('saveResult').onclick=()=>{try{saveProject(specOf(result.snapshot),result.snapshot);$('saveResult').hidden=true;}catch(e){$('storeNotice').textContent=message(e);}};
  $('compare').onclick=()=>{
    try{showResults(timeline[Number($('after').value)],false,timeline[Number($('before').value)]);}
    catch(e){result=null;$('compareError').textContent=message(e);}
  };
  $('demoPair').onclick=()=>showResults(data.pair[1],false,data.pair[0]);
  $('runs').onchange=()=>{plan.runs=Number($('runs').value);updateCost();};
  $('limit').oninput=updateCost;
  $('add').onclick=()=>append(['']);
  $('append').onclick=()=>append($('bulk').value.split(/\r?\n/).filter(x=>x.trim()));
  $('preset').onclick=loadPreset;
  $('stop').onclick=()=>{stopped=true;$('stop').disabled=true;};
  $('next').onclick=()=>$('preview').click();
  $('briefBtn').onclick=()=>{$('briefBox').hidden=!$('briefBox').hidden;};
  $('home').onclick=()=>{if(!busy && allowReplace()){reset();show('setup');}};
  function reset(){
    for(const id of ['brand','rivals','aliases','industry','task','description']) $(id).value='';
    $('briefBox').hidden=true; $('setupError').textContent='';plan=null;draftSource='';presetActive=false;activeId=null;
  }
  for(const id of ['industry','task']) $(id).oninput=()=>{presetActive=false;};
  for(const [tag,label] of Object.entries(data.languages)) $('toLang').add(new Option(label,tag));
  async function restore() {
    try {
      const raw=window.localStorage.getItem(storeKey);
      const saved=JSON.parse(raw||'[]');
      const entries=await Promise.all(saved.map(checkedProject));
      if(!projects.length) {projects=entries;previousStorage=raw;}
      if(!$('library').hidden) library();
    } catch {$('storeNotice').textContent=tr('storage');}
  }
