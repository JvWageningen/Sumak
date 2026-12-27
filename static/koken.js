// Local calendar days, including weeks with a daylight saving transition.
function shiftDay(day,n){
 const d=new Date(day+'T12:00')
 d.setDate(d.getDate()+n)
 return new Date(+d-d.getTimezoneOffset()*60000).toISOString().slice(0,10)
}
const monday=day=>shiftDay(day,-((new Date(day+'T12:00').getDay()+6)%7))
let weekStart=null
const mealFromPath=()=>db.meals.find(m=>m.id==location.hash.split('/')[2]&&m.recipe===current?.id)
const weekMeals=()=>db.meals.filter(m=>m.serve>=weekStart&&m.serve<shiftDay(weekStart,7))
const shortDay=day=>new Date(day+'T12:00').toLocaleDateString('nl-NL',{weekday:'long',day:'numeric',month:'short'})
function mealRow(m){
 const r=find(m.recipe),start=new Date(Date.parse(m.serve)-r.minutes*60000)
 const sameDay=start.toDateString()===new Date(m.serve).toDateString()
 const time=start.toLocaleString('nl-NL',{...sameDay?{}:{day:'numeric',month:'short'},hour:'2-digit',minute:'2-digit'})
 return `<div class="row mealRow"><button class="bare" data-a="openMeal" data-id="${m.id}"><span class="pic">${picture(r)}</span><span>${esc(r.title)}<small>${m.serve.slice(11)} · ${m.portions} pers. · Begin ${time}</small></span></button>${btn('moveMeal','','edit','bare',m.id,'Planning aanpassen')}</div>`
}
function weekView(){
 weekStart??=monday(today())
 const meals=weekMeals()
 main.innerHTML=`<section class="week stack"><div class="row spread wraprow"><h1>Weekmenu</h1>${meals.length?btn('weeklyShop','Boodschappen','cart','primary'):''}</div>
 <div class="row spread wraprow"><strong>${date(weekStart).slice(0,-5)} – ${date(shiftDay(weekStart,6))}</strong><div class="row">${btn('shiftWeek','‹','','',-7,'Vorige week')}${btn('shiftWeek','Deze week','','',0)}${btn('shiftWeek','›','','',7,'Volgende week')}</div></div>
 ${!db.recipes.length?'<p>Voeg eerst een recept toe.</p>':''}
 <div class="panel">${Array.from({length:7},(_,i)=>{
 const day=shiftDay(weekStart,i),items=meals.filter(m=>m.serve.startsWith(day))
 return `<section class="day ${day===today()?'now':''}"><div class="row spread"><strong>${shortDay(day)}${day===today()?' · vandaag':''}</strong>${db.recipes.length?btn('newMeal',items.length?'':'Plan gerecht','plus','bare',day,'Plan gerecht op '+shortDay(day)):''}</div>${items.map(mealRow).join('')}</section>`
 }).join('')}</div></section>`
}
function editMeal(day,m){
 const recipes=[...db.recipes].sort((a,b)=>a.title.localeCompare(b.title,'nl'))
 modal(m?'Planning aanpassen':'Gerecht plannen',`<form id="meal" class="stack">
 <label>Recept<select name="recipe">${recipes.map(r=>`<option value="${r.id}" ${m?.recipe===r.id?'selected':''}>${esc(r.title)}</option>`).join('')}</select></label>
 <label>Aan tafel<input name="serve" type="datetime-local" value="${m?.serve||day+'T18:30'}" required></label>
 <label>Personen<input name="portions" type="number" min="1" max="1000" required value="${m?.portions||recipes[0].preferred||recipes[0].servings}"></label>
 <div class="row spread wraprow">${m?btn('unplan','Uit weekmenu','','bare danger',m.id):''}<button class="primary">Opslaan</button></div></form>`)
 const f=$('#meal')
 f.planned=m
 f.elements.recipe.onchange=e=>f.elements.portions.value=find(e.target.value).preferred||find(e.target.value).servings
}
async function saveMeal(m,recipe,serve,portions){
 if(!serve)throw Error('Kies een datum en tijd.')
 await change('meal',m?.id,{recipe,serve,portions:+portions,version:m?.version})
 weekStart=monday(serve.slice(0,10))
 if(location.hash==='#week')weekView()
 else go('week')
}
function combined(meals){
 const groups=new Map()
 for(const m of meals){
  const r=find(m.recipe),scale=m.portions/r.servings
  for(const i of r.ingredients){
   if(i.water)continue
   const [unit,factor]=({kg:['g',1000],l:['ml',1000],tbsp:['tsp',3]})[i.unit]||[i.unit,1]
   const key=JSON.stringify([i.name.trim().toLowerCase(),unit,i.qty==null])
   if(!groups.has(key))groups.set(key,{...i,unit,qty:i.qty==null?null:0,grams:i.grams?0:null})
   const g=groups.get(key)
   if(i.qty!=null)g.qty+=i.qty*scale*factor
   if(!i.grams)g.grams=null
   else if(g.grams!=null)g.grams+=i.grams*scale
  }
 }
 for(const i of groups.values())if(i.unit==='tsp'&&i.qty>=3&&Number.isInteger(i.qty/3)){i.qty/=3;i.unit='tbsp'}
 return [...groups.values()]
}
const noteField=value=>`<label>Voor de volgende keer<textarea name="note" rows="3" maxlength="1500" placeholder="Wat werkte goed? Wat zou je anders doen?">${esc(value)}</textarea></label>`
function lastNote(r){
 const c=logs(r.id).find(c=>c.note)
 return c?`<aside class="lastNote"><strong>Je notitie van ${date(c.day)}</strong><p>${esc(c.note)}</p></aside>`:''
}

let cooking=false,wakeWanted=false,screenLock=null,requesting=false
const progressKey=r=>profileKey('sumak.position.')+r.id+'.'+r.version
const stepList=r=>timeline(r).flatMap(p=>p.steps.map(text=>({text,phase:p})))
const position=r=>{let saved=db?.cookStates?.[r.id];if(saved&&saved.version===r.version)return Math.min(saved.step,stepList(r).length-1);return Math.min(+localStorage.getItem(progressKey(r))||0,stepList(r).length-1)}
const resumeTitle=r=>position(r)?'Verder bij stap '+(position(r)+1):'Kookmodus'
function forgetProgress(r){
 clearAdvice(r)
 localStorage.removeItem(progressKey(r))
 document.querySelectorAll('[data-step]').forEach(e=>sessionStorage.removeItem(profileKey('step')+e.dataset.step))
 render()
}
function wakeLabel(){
 const b=$('[data-a="awake"]')
 if(b){b.textContent=screenLock?'Scherm blijft aan ✓':'Scherm aanhouden';b.setAttribute('aria-pressed',!!screenLock)}
}
async function wake(){
 if(!cooking||!wakeWanted||document.hidden||screenLock||requesting)return
 requesting=true
 try{
  const lock=await navigator.wakeLock.request('screen')
  if(!cooking||!wakeWanted||document.hidden){await lock.release();return}
  screenLock=lock
  lock.addEventListener('release',()=>{if(screenLock===lock){screenLock=null;wakeLabel()}})
 }catch{wakeWanted=false;if(cooking)error(Error('Scherm aanhouden lukt niet op dit apparaat.'))}
 finally{requesting=false;wakeLabel()}
}
function unlock(){
 wakeWanted=false
 screenLock?.release().catch(()=>{})
 screenLock=null
 wakeLabel()
}
function leaveFocus(){
 if(!cooking)return
 cooking=false
 unlock()
 dialog.classList.remove('cooking')
 if(current)render()
}
function suggestedMinutes({text,phase}){
 if(phase.kind==='rice')return phase.minutes
 const match=text.match(/(\d+(?:[.,]\d+)?)(?:\s*(?:tot|–|—|-)\s*\d+(?:[.,]\d+)?)?\s*(?:min(?:uut|uten)?|uur|uren)\b/i)
 if(match)return +match[1].replace(',','.')*(/uur|uren/i.test(match[0])?60:1)
 return phase.steps.length===1&&phase.minutes||5
}
function showStep(index){
 const steps=stepList(current),step=steps[index]
 if(!step)return
 if(cooking&&index>dialog.stepIndex)sessionStorage.setItem(profileKey('step')+current.id+'-'+current.version+'-'+(index-1),'1')
 cooking=true
 dialog.stepIndex=index
 localStorage.setItem(progressKey(current),index)
 if(typeof api==='function')api('cook-state',{id:current.id,step:index,portion,version:current.version}).catch(()=>{})
 dialog.classList.add('cooking')
 modal(esc(current.title),`<div class="stack">
 <div><div class="row spread wraprow"><strong>${phaseName(step.phase)}</strong><small>Stap ${index+1} van ${steps.length}</small></div>
 <progress value="${index+1}" max="${steps.length}"></progress></div>
 ${step.phase.riceAfter&&step.phase.steps[0]===step.text?`<div class="riceInfo">${riceCue(step.phase)}${btn('riceAlert','Herinner me over '+duration(step.phase.riceAfter),'clock','',step.phase.riceAfter)}</div>`:''}
 <div class="instruction" tabindex="-1">${measuredStep(step.text,current,portion)}</div>
 <div class="row spread">${index?btn('stepBack','Vorige','back'):'<span></span>'}${index+1<steps.length?btn('stepNext','Volgende','','primary'):btn('log','Gekookt','chef','primary')}</div>
 <details><summary>Ingrediënten · ${portion} pers.</summary>${current.ingredients.map(i=>`<div class="entry">${esc(label(i))}</div>`).join('')}</details>
 ${advicePanel(current)}
 <form id="alarm" class="row wraprow"><label>Minuten<input type="number" step="any" name="minutes" min="0.01" max="43200" required value="${suggestedMinutes(step)}"></label><button class="primary">Start timer</button></form>
 <div id="stepTimers"></div><small>Houd Sumak op de voorgrond voor het geluid. Tik na het herladen op de pagina om geluid weer aan te zetten.</small>
 ${navigator.wakeLock?btn('awake','Scherm aanhouden','','bare'):''}</div>`)
 $('.instruction').focus({preventScroll:true})
 drawTimers();wakeLabel()
}
const alarmKey=()=>profileKey('sumak.timers')
const alarms=()=>JSON.parse(localStorage.getItem(alarmKey())||'[]')
let sound,alarmInterval
const notified=new Set()
function enableSound(){
 try{sound??=new AudioContext();sound.resume().catch(()=>{})}catch{}
}
function ring(){
 if(!sound)return
 for(let n=0;n<3;n++){
  const osc=sound.createOscillator(),gain=sound.createGain(),start=sound.currentTime+n*.4
  osc.frequency.value=880
  osc.connect(gain);gain.connect(sound.destination)
  gain.gain.setValueAtTime(.2,start);gain.gain.exponentialRampToValueAtTime(.001,start+.32)
  osc.start(start);osc.stop(start+.33)
 }
}
function drawTimers(){
 if(!db)return
 const list=alarms(),bar=$('#timerBar'),inside=dialog.open&&$('#stepTimers')
 bar.hidden=!list.length||!!inside
 if(!list.length){clearInterval(alarmInterval);alarmInterval=null}
 else if(!alarmInterval)alarmInterval=setInterval(drawTimers,1000)
 const target=inside||bar
 if(target.dataset.list!==JSON.stringify(list)){
  target.dataset.list=JSON.stringify(list)
  target.innerHTML=list.map(t=>`<div class="row"><span>${esc(t.name)}</span><strong></strong>${btn('stopAlarm','','x','bare',Number(t.id),'Timer verwijderen')}</div>`).join('')
 }
 list.forEach((t,n)=>{
  const left=Math.max(0,Math.ceil((t.end-Date.now())/1000))
  const el=target.children[n].querySelector('strong')
  el.textContent=left?Math.floor(left/60)+':'+String(left%60).padStart(2,'0'):'Klaar!'
  el.parentNode.classList.toggle('ready',!left)
  if(!left&&!notified.has(t.id)){notified.add(t.id);ring()}
 })
}
window.addEventListener('DOMContentLoaded',()=>{

 dialog.addEventListener('close',()=>{if(!dialog.open)leaveFocus();drawTimers()})
 document.addEventListener('visibilitychange',()=>{if(!document.hidden){wake();drawTimers()}})
 window.addEventListener('storage',e=>{if(e.key===alarmKey())drawTimers()})
 drawTimers()
})

async function kitchenClick(a,id){
 switch(a){
 case 'shiftWeek':weekStart=+id?shiftDay(weekStart,+id):monday(today());weekView();break
 case 'newMeal':editMeal(id);break
 case 'moveMeal':editMeal(null,db.meals.find(m=>m.id==id));break
 case 'openMeal':go('recipe/'+db.meals.find(m=>m.id==id).recipe+'/'+id);break
 case 'unplan':
  if(confirm('Dit gerecht uit het weekmenu halen?'))await change('unplan',+id,{version:$('#meal').planned.version})
  break
 case 'savePlan':await saveMeal(mealFromPath(),current.id,$('#serve').value,portion);break
 case 'weeklyShop':
  modal('Voor welke gerechten?',`<form id="weekly" class="stack">${weekMeals().map(m=>`<label class="tick"><input type="checkbox" name="dish" value="${m.id}" checked><span>${esc(find(m.recipe).title)}<small>${shortDay(m.serve.slice(0,10))} · ${m.serve.slice(11)} · ${m.portions} pers.</small></span></label>`).join('')}<button class="primary">Ingrediënten bekijken</button></form>`)
  break
 case 'note':{
  const c=db.cooks.find(c=>c.id==id)
  modal('Notitie · '+date(c.day),`<form id="note" class="stack">${noteField(c.note)}<button class="primary">Opslaan</button></form>`)
  $('#note').entry=c
  break
 }
 case 'focus':showStep(position(current));break
 case 'stepBack':showStep(dialog.stepIndex-1);break
 case 'stepNext':showStep(dialog.stepIndex+1);break
 case 'riceAlert':{
  enableSound()
  const now=Date.now(),name=current.title+' · Start rijstkoker'
  localStorage.setItem(alarmKey(),JSON.stringify([...alarms().filter(t=>t.name!==name),{id:now,name,end:now+60000*Number(id)}]))
  drawTimers();break
 }
 case 'awake':if(wakeWanted)unlock();else{wakeWanted=true;await wake()}break
 case 'log':leaveFocus();drawTimers();break
 case 'stopAlarm':
  localStorage.setItem(alarmKey(),JSON.stringify(alarms().filter(t=>t.id!=id)))
  drawTimers();break
 }
}
async function kitchenSubmit(f,d){
 if(f.id==='meal')await saveMeal(f.planned,+d.recipe,d.serve,d.portions)
 if(f.id==='note')await change('note',f.entry.id,{original:f.entry.note,note:d.note})
 if(f.id==='weekly'){
  const ids=new FormData(f).getAll('dish').map(Number)
  if(!ids.length)throw Error('Kies minstens één gerecht.')
  const items=combined(weekMeals().filter(m=>ids.includes(m.id)))
  if(!items.length)throw Error('Geen boodschappen nodig.')
  shopReview(items)
 }
 if(f.id==='alarm'){
  enableSound()
  const id=Date.now(),name=current.title+' · stap '+(dialog.stepIndex+1)
  localStorage.setItem(alarmKey(),JSON.stringify([...alarms(),{id,name,end:id+60000*Number(d.minutes)}]))
  drawTimers()
 }
}

// Temporary advice belongs only to the current browser page and selected portions.
const adviceSession=new Map()
const advicePrefix=r=>profileKey(`advice.${r.id}.`)
const adviceKey=r=>advicePrefix(r)+r.version+'.'+portion
function advicePanel(r){
 const key=adviceKey(r),state=adviceSession.get(key)
 return `<details class="advice" data-key="${key}">
 <summary>${icon('spark')}<span>Alleen voor nu<small>${state?.pending?'AI denkt mee…':state?.result?'Bekijk je advies':'Vervanger of aanpassing vragen'}</small></span></summary>
 <div class="adviceBody">${adviceBody(state)}</div></details>`
}
function adviceBody(state){
 const options=state?.result?.suggestions||[]
 return `<form class="stack adviceForm">
 <label>Wat wil je deze keer anders doen?
 <textarea name="question" rows="3" required maxlength="1200" placeholder="Ik heb geen tahin. Kan het met pindakaas? Of: hoe maak ik de saus wat dikker?" ${state?.pending?'readonly':''}>${esc(state?.question)}</textarea></label>
 <small>${esc(aiTitle())} · ${portion} pers. · Het recept blijft hetzelfde. Sumak wist dit advies bij herladen of na het opslaan van je kookbeurt.</small>
 <div class="row wraprow"><button class="primary" ${state?.pending?'disabled':''}>${state?.pending?'AI denkt mee…':'Vraag advies'}</button>${state?btn('clearAdvice','Wis advies','','bare'):''}</div></form>
 <div aria-live="polite">${state?.error?`<p class="error">${esc(state.error)}</p>`:''}
 ${options.map(o=>`<article><h3>${esc(o.title)}</h3><p>${esc(o.advice)}</p>${o.effect?`<small>${esc(o.effect)}</small>`:''}</article>`).join('')}</div>`
}
function updateAdvice(key){
 for(const el of document.querySelectorAll('.advice')){
  if(el.dataset.key!==key)continue
  const state=adviceSession.get(key)
  el.querySelector('.adviceBody').innerHTML=adviceBody(state)
  el.querySelector('summary small').textContent=state?.pending?'AI denkt mee…':state?.result?'Bekijk je advies':'Vervanger of aanpassing vragen'
 }
}
function clearAdvice(r=current){
 for(const key of adviceSession.keys())if(key.startsWith(advicePrefix(r))){
  adviceSession.delete(key)
  updateAdvice(key)
 }
}
async function askAdvice(f,d){
 const key=f.closest('.advice').dataset.key
 if(key!==adviceKey(current)||adviceSession.get(key)?.pending)return
 const state={question:d.question.trim(),pending:true}
 adviceSession.set(key,state)
 updateAdvice(key)
 try{
  state.result=await api('advice',{id:current.id,version:current.version,servings:portion,provider:db.provider,question:state.question})
 }catch(e){state.error=e.message}
 finally{
  state.pending=false
  if(adviceSession.get(key)===state)updateAdvice(key)
 }
}
