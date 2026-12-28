const types={early:'Vooraf',prep:'Snijden & klaarzetten',cook:'Bereiden',wait:'Wachten',finish:'Afmaken'}
const mins=(r,k)=>(k==='wait'?(r.riceCooker?.headStart||0):0)+r.phases.filter(p=>p.kind===k).reduce((a,p)=>a+p.minutes,0)
const duration=m=>m>=60?Math.floor(m/60)+' u'+(m%60?' '+m%60+' min':''):m+' min'
const active=r=>r.minutes-mins(r,'wait')
const lead=r=>mins(r,'early')>0||mins(r,'wait')>=60
const aiTitle=()=>db.local?'Lokale AI':db.provider
let limits={cook:'',work:'',wait:'',advance:false}
const filtered=()=>Object.values(limits).some(Boolean)
function matches(r){
 return (!limits.cook||mins(r,'cook')<=+limits.cook)&&(!limits.work||active(r)<=+limits.work)&&(!limits.wait||mins(r,'wait')>=+limits.wait)&&(!limits.advance||lead(r))
}
function timeFilters(){
 const field=(k,title)=>`<label>${title}<input type="number" name="${k}" min="0" placeholder="Geen grens" value="${limits[k]}"></label>`
 modal('Filter op tijd',`<form id="limits" class="stack">
 <p>Vul minuten in. Een leeg veld laat alle tijden toe.</p>
 ${field('cook','Maximaal bereiden (koken of bakken)')}${field('work','Maximaal actief, inclusief snijwerk en afmaken')}${field('wait','Minimaal wachten, bijvoorbeeld 240 voor 4 uur')}
 <label class="tick"><input name="advance" type="checkbox" ${limits.advance?'checked':''}>Vooraf beginnen of minstens een uur wachten</label>
 <div class="row spread">${btn('resetTimes','Wis filters')}<button class="primary">Toon recepten</button></div></form>`)
}
// The cooker runs alongside the main method. Offsets are measured from recipe start.
function timeline(r){
 const cooker=r.riceCooker,items=[]
 let offset=cooker?.headStart||0
 if(offset)items.push({kind:'wait',offset:0,minutes:offset,steps:[`Laat de rijstkoker eerst ${duration(offset)} draaien. Begin daarna met de rest van het gerecht.`]})
 for(const phase of r.phases){
  const event={...phase,offset}
  if(cooker&&offset<cooker.start&&cooker.start<offset+phase.minutes){
   event.riceAfter=cooker.start-offset
  }
  items.push(event)
  offset+=phase.minutes
 }
 if(cooker){
  const overlap=items.find(p=>p.riceAfter)
  const when=overlap?`Na ${duration(overlap.riceAfter)} van de vorige fase, met nog ${duration(overlap.minutes-overlap.riceAfter)} te gaan: `:''
  items.unshift({kind:'rice',offset:cooker.start,minutes:cooker.minutes,steps:[when+cooker.step]})
 }
 return items.sort((a,b)=>a.offset-b.offset)
}
function riceSummary(r){
 const c=r.riceCooker
 if(!c)return ''
 const when=c.start?`Start ${duration(r.minutes-c.start)} voor het eten`:'Start eerst de rijstkoker'
 return `<div class="riceInfo"><strong>Rijstkoker · 45–50 min</strong><p>${when}. ${c.headStart?'Begin '+duration(c.headStart)+' later aan de rest.':'De rijst gaart tegelijk met het gerecht.'}</p></div>`
}
const phaseName=p=>p.kind==='rice'?'Rijstkoker':types[p.kind]
const riceCue=p=>p.riceAfter?`<p class="riceCue">Start de rijstkoker na ${duration(p.riceAfter)} van deze fase.</p>`:''
function timing(r){
 return `<div class="schedule"><div class="row spread wraprow"><div><strong>${duration(r.minutes)} totaal</strong> · ${duration(active(r))} actief${r.estimated?' <small>· geschat</small>':''}</div>${btn('plan','Plan kookmoment','clock')}</div>
 <div class="breakdown">${[...new Set(timeline(r).filter(p=>p.kind!=='rice').map(p=>p.kind))].map(k=>[k,types[k]]).filter(([k])=>mins(r,k)).map(([k,v])=>`<div><small>${v}</small><strong>${duration(mins(r,k))}</strong></div>`).join('')}</div>
 ${riceSummary(r)}
 ${r.unplanned?'<small>Alleen de totale tijd is bekend. Verdeel de stappen via Bewerken.</small>':''}
 ${lead(r)?`<p>Begin minstens ${duration(r.minutes)} voor het eten. ${esc(timeline(r).find(p=>p.kind=='early'||p.kind=='wait'||p.kind=='rice')?.steps[0])}</p>`:''}</div>`
}
function method(r){
 const quantities=quantityContext(r)
 let j=0
 return timeline(r).map(p=>`<section class="phase ${p.kind}"><div class="row spread"><h3>${phaseName(p)}</h3><span>${p.kind==='rice'?'45–50 min · parallel':duration(p.minutes)}</span></div>${riceCue(p)}<ol start="${j+1}">${p.steps.map(s=>{
 let key=`${r.id}-${r.version}-${j++}`
 return `<li><label class="tick"><input type="checkbox" data-step="${key}" ${sessionStorage.getItem(profileKey('step')+key)?'checked':''}><span>${measuredStep(s,r,portion,true,quantities)}</span></label></li>`
 }).join('')}</ol></section>`).join('')
}
function phaseBox(p){
 return `<div class="phaseEdit stack"><div class="row"><select aria-label="Fase">${Object.entries(types).map(([k,v])=>`<option value="${k}" ${p.kind==k?'selected':''}>${v}</option>`).join('')}</select><input aria-label="Minuten" type="number" value="${p.minutes}" required min="0" max="43200"><small>min</small></div>
 <div class="stepFields">${methodEditor(p)}</div>${btn('addStep','Stap toevoegen','plus')}
 <div class="row spread">${btn('up','Omhoog','','bare')}${btn('down','Omlaag','','bare')}${btn('dropPhase','Verwijder','','bare danger')}</div></div>`
}
function phaseForm(r){
 return `<div class="stack"><strong>Bereiding in fasen</strong><small>Maak voor elke wachttijd een eigen fase. Tel gelijktijdige taken maar één keer mee.</small>
 <div id="phases" class="stack">${(r.phases||[{kind:'prep',minutes:10,steps:[]},{kind:'cook',minutes:20,steps:[]}]).map(phaseBox).join('')}</div>${btn('phase','Fase toevoegen','plus')}</div>`
}
const readPhases=()=>[...document.querySelectorAll('.phaseEdit')].map(e=>({kind:e.querySelector('select').value,minutes:+e.querySelector('input').value,steps:[...e.querySelectorAll('.stepField textarea')].map(t=>t.value.trim())}))
function plan(){
 const scheduled=mealFromPath();
 let start=new Date(Date.now()+86400000)
 start.setHours(18,30,0,0)
 const localDate=d=>new Date(+d-d.getTimezoneOffset()*60000).toISOString().slice(0,16)
 modal('Plan kookmoment',`<div class="stack"><h3>${esc(current.title)}</h3><label>Wanneer wil je eten?<input type="datetime-local" id="serve" value="${scheduled?.serve||localDate(start)}"></label><div class="row spread wraprow">${btn('savePlan',scheduled?'Weekmenu bijwerken':'In weekmenu','calendar','primary')}<small>${portion} pers.</small></div><div id="line"></div>${btn('calendar','Download voor agenda (.ics)','clock','primary')}<small>Importeer dit bestand in je agenda voor een melding 10 minuten vóór elke actieve fase en bij de start van de rijstkoker. Controleer of je agenda meldingen toestaat.</small></div>`)
 $('#serve').oninput=drawPlan;drawPlan()
}
function agenda(){
 let t=new Date($('#serve').value).getTime()-current.minutes*60000
 if(!Number.isFinite(t))return []
 return timeline(current).map(p=>({...p,start:t+p.offset*60000,end:t+(p.offset+p.minutes)*60000}))
}
function drawPlan(){
 const items=agenda(),quantities=quantityContext(current)
 $('#line').innerHTML=(items[0]?.start<Date.now()?'<p class="danger">De eerste fase is al begonnen. Kies eventueel een later tijdstip.</p>':'')+items.map(p=>`<div class="entry"><strong>${new Date(p.start).toLocaleString('nl-NL',{weekday:'short',day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'})} · ${phaseName(p)}</strong><p>${measuredStep(p.steps[0],current,portion,true,quantities)}</p></div>`).join('')
}
function calendar(){
 let data=['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//Sumak//Kookplan//NL']
 const stamp=n=>new Date(n).toISOString().replace(/[-:]|\.\d{3}/g,'')
 const safe=s=>s.replace(/\\/g,'\\\\').replace(/[,;]/g,'\\$&').replace(/\r?\n|\r/g,'\\n')
 if(!agenda().length)throw Error('Kies een geldig tijdstip.')
 const quantities=quantityContext(current)
 agenda().forEach((p,j)=>{
 if(p.kind=='wait')return
 data.push('BEGIN:VEVENT','UID:'+current.id+'-'+p.start+'-'+j+'@sumak.local','DTSTAMP:'+stamp(Date.now()),'DTSTART:'+stamp(p.start),'DTEND:'+stamp(Math.max(p.end,p.start+60000)),'SUMMARY:'+safe(phaseName(p)+' · '+current.title),'DESCRIPTION:'+safe(p.steps.map(s=>measuredStep(s,current,portion,false,quantities)).join('\n')),'BEGIN:VALARM',p.kind==='rice'?'TRIGGER:PT0M':'TRIGGER:-PT10M','ACTION:DISPLAY','DESCRIPTION:'+safe(measuredStep(p.steps[0],current,portion,false,quantities)),'END:VALARM','END:VEVENT')
 })
 data.push('END:VCALENDAR','')
 const a=document.createElement('a')
 a.href=URL.createObjectURL(new Blob([data.join('\r\n')],{type:'text/calendar;charset=utf-8'}))
 a.download='Sumak-kookplan.ics';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),10000)
}

async function settingsDialog(){
 let cfg=await api('settings')
 modal('AI-instellingen',`<form id="settings" class="stack">
 <label>Aanbieder<select name="provider">${Object.keys(cfg.profiles).map(k=>`<option value="${k}" ${cfg.active===k?'selected':''}>${k=='local'?'Lokaal · llama-swap':k=='ZAI'?'ZAI · GLM Coding Plan':k}</option>`).join('')}</select></label>
 <label>Model<input name="model" list="models" required maxlength="180" autocomplete="off"><datalist id="models"></datalist></label>
 <div id="secret"><label>API-sleutel<input name="key" type="password" autocomplete="new-password"></label><small>De sleutel wordt op deze server opgeslagen en niet teruggestuurd naar je browser. Iedereen die je profiel kan openen, kan je sleutel gebruiken. Kies een wachtwoord.</small></div>
 <p id="privacy"></p><div class="row spread"><span id="forget"></span><button class="primary">Opslaan</button></div></form>`)
 let f=$('#settings')
 function select(){
 let k=f.provider.value,profile=cfg.profiles[k],cloud=k!='local'
 f.model.value=profile.model
 f.model.placeholder=cloud?'Model-ID van je aanbieder':'Naam van je lokale model'
 f.key.value='';f.key.required=cloud&&!profile.hasKey
 f.key.placeholder=profile.hasKey?'Opgeslagen · leeg laten om te behouden':'Vul je API-sleutel in'
 $('#secret').hidden=!cloud
 $('#forget').innerHTML=cloud&&profile.hasKey?btn('forget','Sleutel wissen','','bare danger',k):''
 $('#privacy').textContent=cloud?'Recepten, foto’s en boodschappen die je met AI verwerkt gaan naar '+k+'. Hiervoor kunnen kosten gelden. Kies een model met JSON-ondersteuning en voor foto’s ook beeldherkenning.':'AI-verzoeken blijven op je eigen computer. Geen automatische overstap naar een clouddienst.'
 $('#models').innerHTML=''
 api('models?provider='+encodeURIComponent(k)).then(d=>{if(f.isConnected&&f.provider.value==k)$('#models').innerHTML=d.models.map(m=>`<option value="${esc(m)}"></option>`).join('')}).catch(()=>{})
 }
 f.provider.onchange=select;select();dialog.addEventListener('close',()=>{f.key.value=''},{once:true})
}
function shopReview(batch=null){
 const goods=batch||current.ingredients.filter(i=>!i.water)
 const describe=batch?i=>[amount(i),i.name].filter(Boolean).join(' '):label
 if(!goods.length)return notice('Geen boodschappen nodig.')
 modal('Naar boodschappen',`<form id="pick" class="stack">
 <label class="tick"><input id="pantry" type="checkbox" ${localStorage.getItem(profileKey('skipPantry'))=='1'?'checked':''}>Kruiden, specerijen en sauzen overslaan</label>
 <small>Ook olie, azijn en andere voorraadproducten kun je overslaan. Water blijft altijd uit de lijst.</small>
 <div>${goods.map((i,j)=>`<label class="entry tick"><input name="pick" type="checkbox" value="${j}" ${i.pantry?'class="basic"':''} checked><span>${esc(describe(i))}${i.pantry?' <small>· voorraad</small>':''}</span></label>`).join('')}</div>
 <label class="tick"><input name="lookup" id="lookup" type="checkbox" checked>Supermarktproducten zoeken</label>
 <div id="shopPick">${shopSelect(localStorage.getItem(profileKey('supermarket'))||'ah')}</div>
 <button class="primary">Producten vergelijken</button></form>`)
 const toggle=()=>document.querySelectorAll('#pick .basic').forEach(e=>e.checked=!$('#pantry').checked)
 $('#pantry').onchange=toggle;toggle()
 $('#pick').goods=goods.map(describe)
 $('#lookup').onchange=e=>{$('#shopPick').hidden=!e.target.checked;$('#pick .primary').textContent=e.target.checked?'Producten vergelijken':'Toevoegen'}
}
const stores={ah:'Albert Heijn',jumbo:'Jumbo',plus:'PLUS'}
const euro=c=>new Intl.NumberFormat('nl-NL',{style:'currency',currency:'EUR'}).format(c/100)
const priceSource=`<a class="source" href="https://www.checkjebon.nl/" target="_blank" rel="noopener noreferrer">Checkjebon ↗</a>`
const productName=p=>[p.name,p.size].filter(Boolean).join(' · ')
const productLink=p=>`<a class="source" href="${esc(p.url)}" target="_blank" rel="noopener noreferrer">${stores[p.shop]} ↗</a>`
function shopping(){
 const items=db.shopping.filter(i=>!i.water).sort((a,b)=>a.done-b.done)
 const open=items.filter(i=>!i.done),linked=open.filter(i=>i.product)
 main.innerHTML=`<section class="stack narrow">
 <div class="row spread wraprow"><h1>Boodschappenlijst</h1>${db.shopping.length?btn('clearAll','Wis hele lijst','','bare danger'):''}</div>
 <form id="item" class="row"><input name="item" placeholder="Product toevoegen" required maxlength="500"><button class="primary">Voeg toe</button></form>
 ${open.length?`<div class="shopbar row spread wraprow"><div><strong>${linked.length?euro(linked.reduce((n,i)=>n+i.product.total,0))+' · '+linked.length+' van '+open.length+' geprijsd':open.length+' nog te kopen'}</strong>${linked.length?`<small>Prijzen via ${priceSource}</small>`:''}</div>${btn('products','Zoek producten','search','primary')}</div>`:''}
 <div class="panel">${items.map(i=>{
 let p=i.product
 return `<div class="entry productRow"><div class="row spread">
 <label class="tick"><input type="checkbox" data-item="${i.id}" ${i.done?'checked':''}><span>${p?esc(p.count+' × '+productName(p)):esc(i.label)}</span></label>
 ${p?`<strong>${euro(p.total)}</strong>`:''}${btn('remove','','x','bare',i.id,'Product verwijderen')}</div>
 ${p?`<div class="productInfo"><small>${esc(i.label)}</small><div class="row wraprow">${productLink(p)}<small>${date(p.date)} · ${euro(p.cents)} per pak</small>${!i.done?btn('swap','Wijzig','','bare',i.id)+btn('unlink','Ontkoppel','','bare',i.id):''}</div></div>`:''}</div>`
 }).join('')||'<p>Voeg ingrediënten toe vanuit een recept of typ hierboven een product.</p>'}</div>
 ${items.some(i=>i.done)?btn('clear','Afgevinkte producten wissen'):''}</section>`
}
const shopSelect=chosen=>`<label>Supermarkt<select name="shop">${Object.entries(stores).map(([v,n])=>`<option value="${v}" ${chosen==v?'selected':''}>${n}</option>`).join('')}</select></label>`
function productDialog(){
 let items=db.shopping.filter(i=>!i.done&&!i.water)
 modal('Zoek producten',`<form id="products" class="stack">${shopSelect(localStorage.getItem(profileKey('supermarket'))||'ah')}
 <p>Sumak zoekt in de prijslijst van ${priceSource}. Per ingrediënt staat de goedkoopste passende verpakking voor de benodigde hoeveelheid vooraan.</p>
 <label class="tick"><input name="ai" type="checkbox">Extra zoektermen via ${esc(aiTitle())}</label>
 <small>Alleen bij deze optie gaan de geselecteerde regels naar je AI. Die extra resultaten kies je zelf.</small>
 <label class="tick"><input type="checkbox" id="allGoods" ${items.length<=60?'checked':''}>Alles selecteren (max. 60)</label>
 <div>${items.map((i,j)=>`<label class="entry tick"><input type="checkbox" name="product" value="${i.id}" ${j<60?'checked':''}><span>${esc(i.label)}${i.product?' · al gekoppeld':''}</span></label>`).join('')}</div>
 <button class="primary">Vergelijk prijzen</button></form>`)
 $('#allGoods').onchange=e=>document.querySelectorAll('[name=product]').forEach((x,j)=>x.checked=e.target.checked&&j<60)
}
function reviewProducts(result,adding=false){
 let items=result.items
 modal('Kies je producten',`<form class="stack" id="apply">
 <div><strong>${stores[result.shop]} · ${date(result.date)}</strong><p>${result.offline?'Laatste bewaarde prijzen. ':''}Bron ${priceSource}. Geen actuele winkelvoorraad. Controleer vooral varianten en allergenen.</p></div>
 <div id="results"></div>
 <div class="summary"><div class="row spread" id="subtotal"></div><button class="primary">${adding?'Toevoegen aan boodschappenlijst':'Keuze opslaan'}</button></div></form>`)
 const f=$('#apply')
 f.products=items;f.adding=adding
 function total(){
 const chosen=items.filter(i=>i.chosen)
 $('#subtotal').innerHTML=`<strong>${chosen.length} van ${items.length} gekoppeld</strong><strong>${euro(chosen.reduce((t,i)=>t+i.chosen.count*i.chosen.cents,0))}</strong>`
 }
 items.forEach((i,j)=>{
 let row=document.createElement('section')
 row.className='match'
 $('#results').append(row)
 const prior=i.previous
 if(prior&&prior.date==result.date&&prior.shop==result.shop&&!i.options.some(p=>p.sku==prior.sku))i.options.push({...prior,auto:false})
 i.chosen=prior?.shop==result.shop?i.options.find(p=>p.sku==prior.sku):i.options.find(p=>p.auto)
 if(i.chosen&&prior?.shop==result.shop)i.chosen={...i.chosen,count:prior.count}
 const original=i.options.slice()
 row.innerHTML=`<strong>${esc(i.original)}</strong><div class="pickOptions"></div>
 <details><summary>Zelf zoeken bij ${stores[result.shop]}</summary><div class="row"><input type="search" aria-label="Zoekterm" maxlength="100" value="${esc(i.query)}"><button type="button" class="searchAgain">Zoek</button></div><small class="found"></small></details>`
 function draw(){
 let p=i.chosen
 const best=i.options.find(x=>x.auto)
 const opts=row.querySelector('.pickOptions')
 opts.innerHTML=`<select aria-label="Product voor ${esc(i.original)}"><option value="-1">Geen koppeling · behoud ingrediënt</option>${i.options.map((x,k)=>`<option value="${k}" ${x.sku==p?.sku?'selected':''}>${x==best?'Goedkoopste · ':''}${x.count} × ${esc(productName(x))} · ${euro(x.count*x.cents)}${!x.compatible?' · controleer aantal':''}</option>`).join('')}</select>
 ${p?`<div class="row spread"><small>${esc(p.name)} · ${productLink(p)} · ${esc(p.size||'maat onbekend')} · ${euro(p.cents)} per pak</small><strong class="cost">${euro(p.count*p.cents)}</strong></div>
 <div class="row"><label class="row">Aantal<input type="number" value="${p.count}" min="1" max="9999" required></label>${best?.sku==p.sku&&best.count==p.count?'<small class="best">Goedkoopste</small>':''}<button type="button" class="bare skip">Overslaan</button></div>
 ${p.compatible?'':'<small>Afwijkende eenheid. Controleer het aantal.</small>'}`:
 `<small>${best?'Je oorspronkelijke regel blijft staan.':i.options.length?'Geen zekere match. Kies zelf een alternatief.':'Geen passend product gevonden. Probeer een andere zoekterm.'}</small>`}`
 opts.querySelector('select').onchange=e=>{i.chosen=i.options[e.target.value]?{...i.options[e.target.value]}:null;draw()}
 if(p){
  opts.querySelector('.skip').onclick=()=>{i.chosen=null;draw()}
  opts.querySelector('input').oninput=e=>{i.chosen={...p,count:+e.target.value};opts.querySelector('.cost').textContent=euro(i.chosen.count*p.cents);opts.querySelector('.best')?.remove();total()}
 }
 total()
 }
 draw()
 const search=row.querySelector('input[type=search]'),again=row.querySelector('.searchAgain')
 search.onkeydown=e=>{if(e.key=='Enter'){e.preventDefault();again.click()}}
 again.onclick=async()=>{
  again.disabled=true
  try{
   const data=await api('products',{shop:result.shop,...(adding?{labels:[i.original]}:{ids:[i.id]}),query:search.value})
   if(!f.isConnected)return
   const other=data.items[0].options
   i.options=[...new Map([...other,...original].map(o=>[o.sku,o])).values()]
   if(i.chosen&&!i.options.some(x=>x.sku==i.chosen.sku))i.options.push(i.chosen)
   row.querySelector('.found').textContent=other.length?other.length+' resultaten in de keuzelijst.':'Geen resultaten voor deze zoekterm.'
   draw()
   row.querySelector('select').focus()
  }catch(e){row.querySelector('.found').textContent=e.message}
  finally{again.disabled=false}
 }
 })
}

async function nutritionDialog(id){
 let data=await api('nutrition/'+id)
 const num=v=>v==null||v===''?'':String(v)
 const fields=[['grams','Grammen'],['kcal','kcal / 100 g'],['protein','Eiwit / 100 g'],['carbs','Koolhydraten / 100 g'],['fat','Vet / 100 g'],['fiber','Vezels / 100 g']]
 let rows=data.rows.map((row,i)=>{
  let p=row.per100||[]
  let inputs=fields.map(([k,label])=>`<label>${label}<input type="number" min="0" step="any" name="n_${i}_${k}" value="${num(k==='grams'?row.grams:p[['kcal','protein','carbs','fat','fiber'].indexOf(k)])}"></label>`).join('')
  let source={override:'handmatig',table:'tabel',category:'categorie-schatting'}[row.source]||'onbekend'
  return `<div class="nutri"><div class="row spread"><strong>${esc(row.name)}</strong><small>${source}</small></div><div class="nutriGrid">${inputs}</div><small>Bijdrage: <span data-contrib>${row.contribution?row.contribution[0]+' kcal · '+row.contribution[1]+' g eiwit':''}</span></small></div>`}).join('')
 modal('Voedingswaarde',`<form id="nutritionForm" class="stack">
 <p>Schatting voor ${data.servings} pers. · ${Math.round(data.covered*100)}% bekend. Pas grammen en/of de waarden per 100 g aan; een leeg veld gebruikt de automatische berekening.</p>
 ${rows}<p id="nutriTotals"></p>
 <div class="row spread">${btn('nutritionReset','Wis handmatige correcties','','bare',id)}<button class="primary">Opslaan</button></div></form>`)
 const f=dialog.querySelector('#nutritionForm')
 f.nutriId=id; f.nutriRows=data.rows.map(r=>({name:r.name,grams:r.grams,per100:r.per100}))
 const calc=()=>{
  let totals=[0,0,0,0,0]
  data.rows.forEach((row,i)=>{
   let grams=parseFloat(f.elements['n_'+i+'_grams'].value)
   let per100=['kcal','protein','carbs','fat','fiber'].map(k=>parseFloat(f.elements['n_'+i+'_'+k].value))
   let el=f.querySelectorAll('.nutri')[i].querySelector('[data-contrib]')
   if(isFinite(grams)&&per100.every(isFinite)){
    let share=per100.map(v=>grams/100*v); share.forEach((v,j)=>totals[j]+=v)
    el.textContent=share[0].toFixed(0)+' kcal · '+share[1].toFixed(1)+' g eiwit'
   }else el.textContent='—'
  })
  let per=totals.map(v=>v/data.servings)
  let el=document.getElementById('nutriTotals')
  if(el)el.textContent=`Totaal: ${totals[0].toFixed(0)} kcal · ${totals[1].toFixed(1)} g eiwit · ${totals[2].toFixed(1)} g koolhydraten · ${totals[3].toFixed(1)} g vet · ${totals[4].toFixed(1)} g vezels — per persoon: ${per[0].toFixed(0)} kcal · ${per[1].toFixed(1)} g eiwit · ${per[2].toFixed(1)} g koolhydraten · ${per[3].toFixed(1)} g vet · ${per[4].toFixed(1)} g vezels`
 }
 f.querySelectorAll('input').forEach(inp=>inp.addEventListener('input',calc));calc()
}
async function extraSubmit(f,d,submit){
 const selected=k=>new FormData(f).getAll(k).map(Number)
 if(f.id=='nutritionForm'){
  let values=f.nutriRows.map((row,i)=>{
   let grams=f.elements['n_'+i+'_grams'].value
   let per100=['kcal','protein','carbs','fat','fiber'].map(k=>f.elements['n_'+i+'_'+k].value)
   if(per100.some(v=>v!=='')&&per100.some(v=>v===''))throw Error('Vul alle vijf waarden per 100 g in of laat ze leeg.')
   let changed=(grams==='' ? null : Number(grams))!==row.grams || per100.some((v,j)=>(v==='' ? null : Number(v))!==(row.per100?.[j] ?? null))
   if(!changed)return null
   return {name:row.name,grams:grams==='' ? null : Number(grams),...(per100.some(v=>v!=='') ? {per100:per100.map(Number)} : {})}
  }).filter(Boolean)
  await change('nutrition',f.nutriId,{version:find(f.nutriId).version,nutrition:values})
  notice(values.length?'Voedingswaarden opgeslagen':'Geen wijzigingen')
 }else if(f.id=='urlImport'){
  let result=await api('draft',{provider:db.provider,mode:'url',source:d.source,text:''})
  if(dialog.open&&f.isConnected)editor(result)
 }else if(f.id=='pantrySearch'){
  let result=await api('pantry',{have:d.have.split(/[,\n;]+/).map(x=>x.trim()).filter(Boolean)})
  modal('Wat kan ik koken?',`<div class="stack">${result.results.map(x=>`<div class="panel"><strong>${esc(x.recipe.title)}</strong> · ${Math.round(x.match*100)}% in huis<p>In huis: ${esc(x.matched.join(', ')||'—')}</p><p>Nog nodig: ${esc(x.missing.join(', ')||'—')}</p>${btn('open','Bekijk recept','','primary',x.recipe.id)}</div>`).join('')||'<p>Geen recepten gevonden met deze ingrediënten.</p>'}</div>`)
 }else if(f.id=='importBackup'){
  let file=f.querySelector('input[type=file]').files[0]
  if(!file)throw Error('Kies eerst een exportbestand.')
  let result=await api('import',JSON.parse(await file.text()))
  db=await api('state');dialog.close();render();notice(`Import: ${result.imported} toegevoegd, ${result.skipped} dubbel, ${result.errors.length} fouten.`)
 }else if(f.id=='limits'){
 limits={...d,advance:!!d.advance};dialog.close();library()
 }else if(f.id=='settings'){
 db=await api('settings',d);f.key.value='';dialog.close();render();notice('AI-instellingen opgeslagen')
 }else if(f.id=='pick'){
 const labels=selected('pick').map(i=>f.goods[i])
 if(!labels.length)throw Error('Kies minstens één ingrediënt.')
 localStorage.setItem(profileKey('skipPantry'),$('#pantry').checked?'1':'0')
 if(d.lookup){
    submit.textContent='Producten zoeken…'
    localStorage.setItem(profileKey('supermarket'),d.shop)
    let result=await api('products',{shop:d.shop,labels})
    if(f.isConnected&&dialog.open)reviewProducts(result,true)
 }else{await change('add',null,{labels,fromRecipe:true});notice('Op je boodschappenlijst gezet')}
 }else if(f.id=='products'){
 submit.textContent='Producten zoeken…'
 localStorage.setItem(profileKey('supermarket'),d.shop);let result=await api('products',{provider:db.provider,shop:d.shop,ai:!!d.ai,ids:selected('product')})
 if(f.isConnected&&dialog.open)reviewProducts(result)
 }else if(f.id=='apply'){
 const items=f.products.map(i=>({id:i.id,original:i.original,previous:i.previous,product:i.chosen||null}))
 if(f.adding)await change('add',null,{labels:items.map(i=>i.original),choices:items.map(i=>i.product),fromRecipe:true})
 else await change('products',null,{items})
 notice('Boodschappen bijgewerkt')
 }
}
async function extraClick(a,id,b){
 if(a=='nutrition')await nutritionDialog(+id)
 if(a=='nutritionReset'&&confirm('Alle handmatige voedingscorrecties voor dit recept wissen?')){await change('nutrition',+id,{version:find(id).version,nutrition:[]});notice('Handmatige correcties gewist')}
 if(a=='export'){
  let data=await api('export')
  let url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}))
  let link=document.createElement('a');link.href=url;link.download='sumak-export.json';link.click();URL.revokeObjectURL(url)
 }
 if(a=='import')modal('Backup importeren',`<form id="importBackup" class="stack"><label>Sumak-exportbestand<input type="file" name="backup" accept="application/json" required></label><button class="primary">Importeren</button><small>Dubbelen op titel en bron worden overgeslagen.</small></form>`)
 if(a=='pantry')modal('Wat kan ik koken?',`<form id="pantrySearch" class="stack"><label>Wat heb je in huis?<textarea name="have" rows="4" required placeholder="kipfilet, rijst, ui, knoflook"></textarea></label><button class="primary">Zoek recepten</button></form>`)
 if(a=='share'){
  let result=await api('share',{id:+id})
  let url=location.origin+result.url
  try{await navigator.clipboard.writeText(url)}catch{}
  modal('Deel dit recept',`<div class="stack"><p>Deze link opent alleen dit recept, zonder inloggen.</p><input readonly value="${esc(url)}" onclick="this.select()"><button class="primary" onclick="navigator.clipboard.writeText(this.previousElementSibling.value)">Kopieer link</button></div>`)
 }
 if(a=='cost'){
  let result=await api('cost',{id:+id,portion})
  modal('Geschatte prijs',`<div class="stack"><p><strong>€ ${(result.totalCents/100).toFixed(2)}</strong> totaal voor ${result.portion} pers. · € ${(result.perServingCents/100).toFixed(2)} per persoon · ${result.found}/${result.totalItems} ingrediënten gevonden (schatting)</p>${result.items.map(i=>`<div class="entry row spread"><span>${esc(i.name)}</span><strong>${i.found?'€ '+(i.priceCents/100).toFixed(2):'niet gevonden'}</strong></div>`).join('')}</div>`)
 }
 if(a=='settings')await settingsDialog()
 if(a=='forget'&&confirm('Sleutel en model wissen en terug naar lokale AI?')){
 db=await api('settings',{provider:id,forget:true});dialog.close();render()
 }
 if(a=='products')productDialog()
 if(a=='clearAll'){
   modal('Hele lijst wissen?',`<div class="stack"><p>Alle boodschappen verdwijnen, ook de producten die nog niet zijn afgevinkt. Je recepten blijven bewaard.</p><div class="row spread">${btn('close','Annuleren')}${btn('confirmClear','Wis hele lijst','','primary')}</div></div>`)
 }
 if(a=='confirmClear'){await change('clearAll',null,{ids:db.shopping.map(i=>i.id)});notice('Boodschappenlijst gewist')}
 if(a=='swap'||a=='unlink'){
   let item=db.shopping.find(i=>i.id==id)
   if(a=='unlink')await change('products',null,{items:[{id:item.id,original:item.label,previous:item.product,product:null}]})
   else reviewProducts(await api('products',{shop:item.product.shop,ids:[item.id]}))
 }
 if(a=='time')timeFilters()
 if(a=='resetTimes'){limits={cook:'',work:'',wait:'',advance:false};dialog.close();library()}
 if(a=='plan')plan()
 if(a=='calendar')calendar()
 if(a=='phase')$('#phases').insertAdjacentHTML('beforeend',phaseBox({kind:'wait',minutes:30,steps:[]}))
 const p=b.closest('.phaseEdit')
 if(a=='up'&&p.previousElementSibling)p.previousElementSibling.before(p)
 if(a=='down'&&p.nextElementSibling)p.nextElementSibling.after(p)
 if(a=='addStep'){
   let group=p.querySelector('.stepFields')
   group.insertAdjacentHTML('beforeend',stepField('',group.children.length));group.lastElementChild.querySelector('textarea').focus()
 }
 if(a=='dropStep'){
   if(p.querySelectorAll('.stepField').length===1)throw Error('Elke fase moet minstens één stap hebben.')
   let step=b.closest('.stepField')
   if(!step.querySelector('textarea').value||confirm('Deze stap verwijderen?'))step.remove()
 }
 if(a=='dropPhase'){
   if($('#phases').children.length===1)throw Error('Bewaar minstens één fase.')
   if(confirm('Deze fase en alle bijbehorende stappen verwijderen?'))p.remove()
 }
}

function ingredientLine(i){
 return [amount(i).replace('≈ ',''),i.name].filter(Boolean).join(' ')
}
function readIngredients(text){
 const originals=draft.ingredients||[]
 return lines(text).map(line=>originals.find(i=>ingredientLine(i)===line)||parse(line))
}
function methodEditor(p){
 return (p.steps.length?p.steps:['']).map((s,j)=>stepField(s,j)).join('')
}
function stepField(s,j=0){
 return `<div class="stepField"><textarea aria-label="Stap ${j+1}" required placeholder="Beschrijf deze stap">${esc(s)}</textarea>${btn('dropStep','','x','bare danger','','Stap verwijderen')}</div>`
}
function editPreview(r,result){
 const changes=result.changes
 const format=x=>esc(typeof x=='string'?x:x?ingredientLine(x):'—')
 modal('Voorgestelde wijzigingen',`<p>${esc(result.notes)}</p>
 <p class="hint">${changes.length?'Vink alleen aan wat je wilt overnemen. Overige stappen en tijden blijven gelijk.':'Geen wijzigingen voorgesteld.'}</p>
 <div id="diffs">${changes.map((c,j)=>{
 let label=c.type=='ingredient'?(c.before?'Ingrediënt':'Nieuw ingrediënt'):`Fase ${c.phase+1} · ${types[r.phases[c.phase].kind]} · ${c.type=='insert'?'na stap':'stap'} ${c.index+1}`
 return `<label class="difference"><input type="checkbox" value="${j}"><span><strong>${label}</strong>${c.before?`<span class="was">${c.type=='insert'?'Na':'Nu'} · ${format(c.before)}</span>`:''}<span class="will">${c.type=='insert'?'Toevoegen':'Voorstel'} · ${c.after?format(c.after):'Verwijderen'}</span></span></label>`
 }).join('')}</div>
 <div class="row spread">${btn('revise','Terug','','bare')}${changes.length?btn('acceptEdits','Verder naar recept','','primary'):''}</div>`)
 $('#diffs').apply=()=>{
   let accepted=[...document.querySelectorAll('#diffs input:checked')].map(e=>changes[+e.value])
   if(!accepted.length)throw Error('Kies minstens één wijziging.')
   let next=structuredClone(r)
   for(let c of accepted){
     if(c.type=='ingredient'){
       if(c.index===null)next.ingredients.push(c.after)
       else next.ingredients[c.index]=c.after
     }else if(c.type=='step')next.phases[c.phase].steps[c.index]=c.after
   }
   next.ingredients=next.ingredients.filter(Boolean)
   for(let ph=0;ph<next.phases.length;ph++){
     next.phases[ph].steps=next.phases[ph].steps.flatMap((s,j)=>[s,...accepted.filter(c=>c.type=='insert'&&c.phase==ph&&c.index==j).map(c=>c.after)])
   }
   editor({...next,notes:'Controleer de gekozen wijzigingen. Je vorige recept blijft onder Vorige versies beschikbaar.'})
 }
}
async function versions(r){
 const {versions}=await api('revisions/'+r.id)
 if(current?.id!=r.id)return
 modal('Vorige versies',`<div class="stack"><p>${versions.length?'Herstel ingrediënten, tijden en stappen. Je foto en kookgeschiedenis blijven behouden.':'Na de volgende wijziging kun je hier de vorige versie herstellen.'}</p>
 ${versions.map(v=>`<details class="revision"><summary>Versie ${v.version} · ${esc(v.recipe.title)} · ${duration(v.recipe.minutes)}</summary>
 <small>Vervangen op ${new Date(v.saved.replace(' ','T')+'Z').toLocaleString('nl-NL')}</small>
 <ul>${v.recipe.ingredients.map(i=>`<li>${esc(ingredientLine(i))}</li>`).join('')}</ul>
 ${v.recipe.phases.map(p=>`<strong>${types[p.kind]} · ${duration(p.minutes)}</strong><ol>${p.steps.map(s=>`<li>${esc(s)}</li>`).join('')}</ol>`).join('')}
 ${btn('restore','Deze versie herstellen','','primary',v.version)}</details>`).join('')}</div>`)
}
