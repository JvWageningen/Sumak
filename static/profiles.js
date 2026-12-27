let signedIn=null,members=[],shelf='shared',exploreText='',webHits=[]
const identity=()=>signedIn?{'X-Profile':String(signedIn.id)}:{}
const profileKey=k=>'sumak.'+(signedIn?.id||0)+'.'+k
const avatar=name=>esc(Array.from(name)[0].toUpperCase())
async function startProfile(){
 try{
  const result=await api('account')
  members=result.members
  signedIn=result.user
  if(signedIn){
   await refresh()
   if(db){
    drawTimers()
    if(alarms().length)document.addEventListener('click',enableSound,{once:true})
   }
  }else{
   main.innerHTML=`<section class="welcome stack"><div class="kicker">Sumak · Kookboek</div><h1>Wie kookt er?</h1>
   ${members.map(m=>`<button class="choose" data-a="login" data-id="${m.id}"><span class="avatar">${avatar(m.name)}</span><strong>${esc(m.name)}</strong><small>${m.claim?'Activeren':m.protected?'Wachtwoord':'Open profiel'}</small></button>`).join('')}
   ${btn('register','Nieuw profiel','plus','primary')}<small>Deel recepten met iedereen of bewaar je eigen versie. Koppel je huishouden om samen je kookgeschiedenis bij te houden.</small></section>`
  }
 }catch(e){main.textContent=e.message}
}
function showProfile(){
 document.body.classList.remove('locked')
 const b=$('.headerActions .avatar')
 b.textContent=Array.from(db.user.name)[0].toUpperCase()
 b.title=db.user.name
}
window.addEventListener('storage',e=>{if(e.key==='sumak.account')location.reload()})
window.addEventListener('pageshow',e=>{if(e.persisted)location.reload()})
async function switchUser(fields){
 await api('account',fields)
 localStorage.setItem('sumak.account',String(Date.now()))
 location.replace(location.pathname+'#library')
 location.reload()
}
function accountDialog(op,m={}){
 const login=op==='login',update=op==='update'
 const pw=(key,label,required)=>`<label>${label}<input type="password" name="${key}" maxlength="256" autocomplete="${key==='password'&&op!=='register'?'current-password':'new-password'}" ${required?'required':''}></label>`
 modal(login?esc(m.name):update?'Profiel bewerken':'Nieuw profiel',`<form id="accountForm" class="stack">
 ${login?'':`<label>Naam<input autocomplete="username" name="name" maxlength="32" required value="${esc(m.name)}"></label>`}
 ${m.protected?pw('password',m.claim?'Eenmalige activatiecode':update?'Huidig wachtwoord':'Wachtwoord',true):''}
 ${update?'<label class="tick"><input type="checkbox" name="replace">Wachtwoord wijzigen of verwijderen</label>':''}
 ${!login||m.claim?pw(update||m.claim?'new':'password','Nieuw wachtwoord (optioneel)',false)+'<small>Zonder wachtwoord kan iedereen die Sumak bereikt dit profiel openen, inclusief de privégegevens.</small>':''}
 <button class="primary">${login?'Aanmelden':update?'Opslaan':'Profiel maken'}</button></form>`)
 const f=$('#accountForm')
 f.actionName=op;f.member=m.id
 if(update){
  f.elements.new.disabled=true
  f.elements.replace.onchange=e=>{f.elements.new.disabled=!e.target.checked}
 }
}
function profileMenu(){
 modal(esc(db.user.name),`<div class="stack"><small>${db.user.protected?'Beveiligd met wachtwoord':'Open profiel · iedereen kan dit profiel openen'}</small>
 ${btn('accountEdit','Profiel en wachtwoord','edit')}${btn('houseMenu',db.house?'Huishouden · '+esc(db.house.name):'Huishouden koppelen','people')}
 ${btn('logout','Uitloggen of wisselen','','primary')}</div>`)
}
function householdMenu(){
 const h=db.house
 const info='<small>Huisgenoten zien wie wanneer een gedeeld recept heeft gekookt, ook uit het verleden. Notities, weekmenu en boodschappen blijven persoonlijk. Bij vertrek stopt het delen.</small>'
 const form=(action,label,input)=>`<form class="stack household"><input type="hidden" name="action" value="${action}">${input}<button class="primary">${label}</button></form>`
 modal(h?esc(h.name):'Huishouden',`<div class="stack">${info}${h?
 h.members.map(m=>`<div class="row spread"><strong>${esc(m.name)}</strong>${m.id===db.user.id?'Jij':h.owner?btn('houseRemove','Verwijder','','bare danger',m.id):''}</div>`).join('')+
 (h.owner?`<label>Eenmalige uitnodigingscode<input readonly value="${h.code}"></label><small>Deel deze code alleen met je huisgenoot. Na gebruik verschijnt een nieuwe code.</small>
 ${btn('houseRotate','Nieuwe code')}${btn('houseDisband','Huishouden ontkoppelen','','bare danger')}`:btn('houseLeave','Huishouden verlaten','','bare danger')):
 form('join','Aansluiten','<label>Uitnodigingscode<input name="code" required autocomplete="off"></label>')+form('create','Huishouden maken','<label>Naam van nieuw huishouden<input name="name" required maxlength="32"></label>')} </div>`)
}
const collectionRecipes=()=>db.recipes.filter(r=>shelf==='shared'||r.favorite)
function libraryBar(){
 return `<div class="row spread wraprow shelves"><div class="row">${btn('shelf','Gedeeld','book',shelf==='shared'?'on':'','shared')}${btn('shelf','Van mij','heart',shelf==='mine'?'on':'','mine')}</div><div class="row">${btn('pantry','Wat kan ik koken?','search')}${btn('export','Exporteren','')} ${btn('import','Importeren','')}${btn('discover','Ontdek met AI','spark','gold')}</div></div>`
}
const sourceLink=r=>r.source?`<a class="source" href="${esc(r.source)}" target="_blank" rel="noopener noreferrer">Bron · ${esc(new URL(r.source).hostname.replace(/^www\./,''))} ↗</a>`:''
function sharingInfo(r){
 const photo=r.photoPending?'<small>Foto zoeken…</small>':r.photoSource&&r.source!==r.photoSource?sourceLink({source:r.photoSource}).replace('Bron ·','Foto ·'):r.photoMissing?'<small>Geen passende foto gevonden. Voeg via Bewerken een eigen foto toe.</small>':''
 return `<div class="row wraprow"><strong class="tag">Gedeeld</strong>
 ${btn('favorite',r.favorite?'Bewaard in Van mij':'Bewaar in Van mij','heart',r.favorite?'gold':'',r.id)}
 ${r.photoSource&&r.photoSource===r.source?sourceLink(r).replace('Bron ·','Recept en foto ·'):sourceLink(r)}${photo}</div>`
}
function scopeField(r){
 const check=r.sourceSteps?.length?`<details class="original"><summary>Controleer de bron · ${r.sourceSteps.length} stappen</summary><ol>${r.sourceSteps.map(step=>`<li>${esc(step)}</li>`).join('')}</ol></details>`:''
 return '<strong>Gedeeld met iedereen</strong>'+sourceLink(r)+check
}
function photoField(r){
 return `<label>Eigen foto (optioneel)<input type="file" name="dish" accept="image/*"></label>
 ${!r.id?'<small>Zonder upload zoekt Sumak automatisch een foto bij het originele recept of op titel bij receptsites. Je kunt de foto later vervangen.</small>':
 '<label class="tick"><input type="checkbox" name="findPhoto">Zoek een foto op receptsites</label><small>Je eigen upload heeft altijd voorrang.</small>'}`
}
function portionButton(r){
 return `<div class="row wraprow"><small>Mijn standaard · ${r.preferred||r.servings} pers.</small>${portion!==(r.preferred||r.servings)?btn('setPortions','Bewaar '+portion+' als standaard','','gold'):''}${r.preferred?btn('resetPortions','Herstel '+r.servings,'','bare'):''}</div>`
}

function explore(hits=null){
 webHits=hits?.items||[]
 modal('Ontdek met AI',`<form id="explore" class="stack">
 <label>Waar heb je zin in?<textarea maxlength="500" name="text" required placeholder="Koreaanse kip met gochujang, iets minder pittig en zonder melk…">${esc(exploreText)}</textarea></label>
 <label class="tick"><input type="checkbox" name="smart" checked>Laat AI Nederlandse en Engelse zoektermen kiezen</label>
 <small>Zoektermen gaan naar Lekker en Simpel, RecipeTin Eats en The Woks of Life. AI gebruikt ${esc(aiTitle())}. Je controleert altijd eerst het recept.</small>
 <button class="primary">Zoek op het web</button>${btn('invent','Bedenk zelf een recept','spark','gold')}</form>
 <form id="urlImport" class="stack"><label>Recept-URL (Schema.org)<input type="url" name="source" required placeholder="https://…"></label><button>Importeer URL</button><small>Alleen openbare https-pagina's met een Schema.org-recept.</small></form>
 ${hits?`<section class="stack hits"><strong>${hits.items.length?esc(hits.terms.join(' · ')):'Geen resultaten. Probeer een kortere zoekterm.'}</strong>
 ${hits.unavailable.length?`<small>Niet bereikbaar · ${esc(hits.unavailable.join(', '))}</small>`:''}
 ${webHits.map((item,i)=>`<form class="stack panel webResult"><input type="hidden" name="hit" value="${i}"><small>${esc(item.site)}</small><a class="source" href="${esc(item.url)}" target="_blank" rel="noopener noreferrer">${esc(item.title)} ↗</a>
 <label>Wat wil je doen?<select name="mode"><option value="source">Origineel in het Nederlands</option><option value="adapt">Aanpassen aan mijn wensen</option></select></label>
 <button>Maak een voorbeeld</button></form>`).join('')}</section>`:''}`)
 if(hits){
  const returnButton=btn('close','','x','bare','','Sluiten')
  $('.hits').insertAdjacentHTML('afterbegin','<div class="row spread"><strong>Zoekresultaten</strong>'+returnButton+'</div>')
  $('.hits').scrollIntoView({block:'start'})
 }
}
async function preview(f,mode,source){
 const text=$('#explore textarea').value.trim()
 if(!text)throw Error('Beschrijf eerst een gerecht.')
 exploreText=text
 const result=await api('draft',{provider:db.provider,mode,source,text})
 if(f.isConnected&&dialog.open)editor(result)
}
async function profileSubmit(f,d,submit){
 if(f.classList.contains('household')){await change('house',null,d);householdMenu();return}
 if(f.id==='accountForm')return switchUser({...d,op:f.actionName,id:f.member})
 if(f.id==='explore'){
  exploreText=d.text
  submit.textContent='Bronnen doorzoeken…'
  const result=await api('search',{text:d.text,smart:!!d.smart,provider:db.provider})
  if(f.isConnected&&dialog.open)explore(result)
 }else if(f.classList.contains('webResult')){
  submit.textContent='Recept uitwerken…'
  await preview(f,d.mode,webHits[+d.hit].url)
 }
}
async function profileClick(a,id,b){
 switch(a){
 case 'login':{
  const m=members.find(x=>x.id==id)
  if(m.protected)accountDialog('login',m)
  else await switchUser({op:'login',id:m.id})
  break
 }
 case 'register':accountDialog('register');break
 case 'accountEdit':accountDialog('update',db.user);break
 case 'profile':profileMenu();break
 case 'logout':await switchUser({op:'logout'});break
 case 'houseMenu':householdMenu();break
 case 'houseLeave':case 'houseDisband':case 'houseRotate':case 'houseRemove':
  if(confirm('Deze wijziging in je huishouden uitvoeren?')){
   await change('house',null,{action:a.slice(5).toLowerCase(),member:+id})
   householdMenu()
  }
  break
 case 'shelf':shelf=id;query='';filter='Alle';featured=null;library();break
 case 'setPortions':case 'resetPortions':
  if(a==='resetPortions')portion=current.servings
  await change('portions',current.id,{portions:a==='setPortions'?portion:null})
  notice('Persoonlijke porties bijgewerkt');break
 case 'discover':explore();break
 case 'invent':
  b.disabled=true;b.textContent='Recept bedenken…'
  try{await preview($('#explore'),'create')}finally{b.disabled=false;b.textContent='Bedenk zelf een recept'}
  break
 }
}
