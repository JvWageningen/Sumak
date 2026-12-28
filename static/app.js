const $=s=>document.querySelector(s), main=$('main'), dialog=$('dialog'), statusBox=$('[role=status]')
const icons={
calendar:'M4 5H20Q21 5 21 6V20Q21 21 20 21H4Q3 21 3 20V6Q3 5 4 5M3 10H21M8 3V7M16 3V7M8 14H10M14 14H16M8 17H10',
chef:'M6 17V12A4 4 0 1 1 8 4A5 5 0 0 1 16 4A4 4 0 1 1 18 12V17ZM6 20H18M6 17V20M18 17V20',
settings:'M4 6H14M18 6H20M4 12H7M11 12H20M4 18H13M17 18H20M18 6A2 2 0 1 1 14 6A2 2 0 1 1 18 6M11 12A2 2 0 1 1 7 12A2 2 0 1 1 11 12M17 18A2 2 0 1 1 13 18A2 2 0 1 1 17 18',
book:'M12 6Q7 3 2 5V20Q7 18 12 21Q17 18 22 20V5Q17 3 12 6V21',
cart:'M5 8H19L21 22H3ZM8 10V6A4 4 0 0 1 16 6V10',
clock:'M22 12A10 10 0 1 1 2 12A10 10 0 1 1 22 12M12 6V12L16 14',
heart:'M12 21L3 12C-2 5 7 -1 12 6C17 -1 26 5 21 12Z',
plus:'M12 4V20M4 12H20',minus:'M5 12H19',x:'M5 5L19 19M19 5L5 19',
spark:'M10 3Q10 12 2 13Q10 13 10 22Q11 13 19 13Q11 12 10 3M19 2V8M16 5H22',
search:'M18 10A8 8 0 1 1 2 10A8 8 0 1 1 18 10M16 16L22 22',
people:'M14 8A4 4 0 1 1 6 8A4 4 0 1 1 14 8M2 21Q2 15 10 15Q18 15 18 21M17 5Q23 8 17 12M19 15Q22 16 22 21',
back:'M10 5L3 12L10 19M3 12H21',edit:'M4 16L17 3L21 7L8 20L3 21Z'}
const icon=k=>k?`<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${icons[k]}"/></svg>`:''
const esc=x=>String(x??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const btn=(a,t,k='',cls='',id='',aria='')=>`<button type="button" class="${cls}" data-a="${a}" data-id="${id}" ${aria?`aria-label="${aria}"`:''}>${icon(k)}${t}</button>`
const cats=['Breakfast','Lunch','Dinner','Side','Dessert','Component','Other']
let db,filter='Alle',query='',portion,current,timer,draft,loading=false,dietary=null
const find=id=>db.recipes.find(r=>r.id==id),logs=id=>db.cooks.filter(c=>c.recipe==id)
const today=()=>new Date(Date.now()-new Date().getTimezoneOffset()*60000).toISOString().slice(0,10)
const date=d=>new Date(d+'T12:00:00').toLocaleDateString('nl-NL',{day:'numeric',month:'short',year:'numeric'})
function notice(t){clearTimeout(timer);statusBox.hidden=false;statusBox.textContent=t;timer=setTimeout(()=>statusBox.hidden=true,3200)}
function error(e){if(dialog.open){const el=dialog.querySelector('.error');el.textContent=e.message;el.scrollIntoView({block:'nearest'})}else notice(e.message)}
async function api(path,body){
 let res=await fetch('/api/'+path,body?{method:'POST',headers:{'Content-Type':'application/json','X-Sumak':'1',...identity()},body:JSON.stringify(body)}:{headers:identity()})
 let data=await res.json()
 if(res.status===401&&db){location.reload();throw Error('Meld je opnieuw aan.')}
 if(!res.ok)throw Error(data.error||'Request failed')
 return data
}
async function change(op,id,extra={}){
 db=await api('change',{op,id,...extra})
 if(dialog.open)dialog.close()
 render()
}
function modal(title,html){
 dialog.innerHTML=`<div class="row spread"><h2>${title}</h2>${btn('close','','x','bare','','Sluiten')}</div>${html}<p class="error" role="alert"></p>`
 if(!dialog.open)dialog.showModal()
 dialog.scrollTop=0
}
function go(path){if(dialog.open)dialog.close();location.hash=path}
const kitchen={Dinner:'Hoofdgerecht',Breakfast:'Ontbijt',Lunch:'Lunch',Side:'Bijgerecht',Dessert:'Dessert',Component:'Component',Other:'Overig'}
const picture=r=>r.cover?'<img alt="" src="/cover/'+r.id+'?v='+r.version+'">':'<div class="fallback"><img src="/mark.png" alt=""></div>'
const meta=r=>`<div class="meta">${icon('clock')}<span>${duration(r.minutes)}${mins(r,"wait")?" · "+duration(active(r))+" actief":""}</span>${icon('people')}<span>${r.preferred||r.servings} pers.</span>${logs(r.id).length?`· ${logs(r.id).length}× gekookt`:''}</div>`
const card=r=>`<article class="card" tabindex="0" data-a="open" data-id="${r.id}"><div class="pic">${picture(r)}</div>${btn('favorite','','heart','heart '+(r.favorite?'liked':''),r.id,r.favorite?'Uit favorieten':'Bewaar als favoriet')}<section><div class="tag">${kitchen[r.category]}</div><h3>${esc(r.title)}</h3>${meta(r)}</section></article>`
let featured=0
const arrow='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 12H21M14 5L21 12L14 19"/></svg>'
function slide(n=0){
 const all=collectionRecipes()
 if(!all.length)return
 let idx=all.findIndex(r=>r.id==featured)
 if(idx<0){
   const ranked=all.slice().sort((a,b)=>(logs(a.id)[0]?.day||'').localeCompare(logs(b.id)[0]?.day||'')||logs(a.id).length-logs(b.id).length)
   const picks=ranked.filter(r=>(logs(r.id)[0]?.day||'')===(logs(ranked[0].id)[0]?.day||''))
   idx=all.indexOf(!db.cooks.length&&all.length===3&&all.some(r=>r.art=='aubergine')?all.find(r=>r.art=='aubergine'):picks[Math.floor(Date.parse(today())/86400000)%picks.length])
 }
 idx=(idx+n+all.length)%all.length
 let r=all[idx];featured=r.id
 $('.hero').innerHTML=`<div class="heroText"><div class="kicker"><span>✳</span> Vandaag op tafel</div><h1>${esc(r.title)}</h1>${meta(r)}<div class="heroFoot row spread">${btn('open','Bekijk recept '+arrow,'','action',r.id)}${all.length>1?`<div class="row switches">${btn('rotate','','back','round',-1,'Vorig gerecht')}${btn('rotate',arrow,'','round',1,'Volgend gerecht')}</div>`:''}</div></div><div class="food" data-a="open" data-id="${r.id}">${picture(r)}</div>`
 cards()
}
function visibleRecipes(){
 return collectionRecipes().filter(r=>(filter=='Alle'||filter=='Snel'&&r.minutes<=30||filter=='Favorieten'&&r.favorite||filter==r.category)&&(!dietary||r.dietary?.[dietary])&&matches(r)&&[r.title,kitchen[r.category],...r.ingredients.map(i=>i.name)].join(' ').toLowerCase().includes(query.toLowerCase()))
}
function cards(){
 let list=visibleRecipes()
 list.sort((a,b)=>(a.id==featured)-(b.id==featured))
 $('.grid').innerHTML=list.map(card).join('')||(shelf==='mine'&&!collectionRecipes().length?'<p>Geef een recept een hartje om het hier te zien.</p>':'<p>Geen recepten gevonden.</p>')
 if($('.hero'))$('.hero').hidden=!!query||filtered()||filter!="Alle"
}
function library(){
 main.innerHTML=`${libraryBar()}${collectionRecipes().length?'<div class="hero"></div>':''}<div class="row spread heading"><h2>${shelf==='shared'?'Samen koken':'Mijn recepten'}</h2><div class="row"><label class="search">${icon('search')}<input type="search" aria-label="Zoek in recepten" placeholder="${innerWidth<600?'Zoeken…':'Zoek op recept of ingrediënt'}" value="${esc(query)}"></label>${btn('suggest','Verras me','spark','gold')}</div></div>
 ${db.recent?.length?`<div class="row chips"><small>Recent gekookt</small>${db.recent.slice(0,6).map(id=>{let r=find(id);return r?btn('open',esc(r.title),'','',r.id):''}).join('')}</div>`:''}
 <div class="row chips">${btn("time",filtered()?"Tijd ✓":"Tijd","settings",filtered()?"on":"")}${['Alle','Favorieten','Snel',...cats.filter(k=>db.recipes.some(r=>r.category==k))].map(k=>btn('filter',kitchen[k]||(k=='Snel'?'Binnen 30 min':k),k=='Favorieten'?'heart':k=='Snel'?'clock':'',filter==k?'on':'',k)).join('')}${[['vegetarian','Vegetarisch'],['vegan','Vegan'],['glutenFree','Glutenvrij'],['lactoseFree','Lactosevrij'],['spicy','Pittig']].map(([k,l])=>btn('diet',l,'',dietary===k?'on':'',k)).join('')}</div><div class="grid"></div>`
 $('.search input').oninput=e=>{query=e.target.value;cards()}
 if(collectionRecipes().length)slide();else cards()
 let hero=$('.hero')
 if(hero){
 let origin
 hero.ontouchstart=e=>origin=e.touches[0].clientX
 hero.ontouchend=e=>{let dx=e.changedTouches[0].clientX-origin;if(Math.abs(dx)>65)slide(dx>0?-1:1)}
 }
}
const label=i=>[amount(i,portion/current.servings),i.name].filter(Boolean).join(' ')
function detail(r){
 let history=logs(r.id)
 main.innerHTML=`<div class="stack"> <div class="row spread wraprow">${btn('library','Recepten','back','bare')}<div class="row">${btn('share','Delen','','gold',r.id)}${btn('cost','Prijs','','gold',r.id)}${btn('nutrition','Voeding','','gold',r.id)}${btn('revise','Pas aan met AI','spark','gold')}${btn('edit','Bewerken','edit')}</div></div>
 <div class="row spread wraprow cookTitle"><h1>${esc(r.title)}</h1>${btn('focus',resumeTitle(r),'chef','primary')}</div>${r.nutrition?`<p class="meta">≈ ${r.nutrition.kcal} kcal · ${r.nutrition.protein} g eiwit · ${r.nutrition.carbs} g koolhydraten · ${r.nutrition.fat} g vet · ${r.nutrition.fiber} g vezels per persoon (schatting, ${Math.round(r.nutrition.covered*100)}% bekend)</p>`:''}${r.dietary?`<p class="meta">${[['vegetarian','Vegetarisch'],['vegan','Vegan'],['glutenFree','Glutenvrij'],['lactoseFree','Lactosevrij'],['spicy','Pittig']].filter(([k])=>r.dietary[k]).map(([,l])=>'<span class="tag">'+l+'</span>').join(' ')}</p>`:''}${sharingInfo(r)}${advicePanel(r)}${lastNote(r)}${timing(r)}
 <div class="detail"><div class="stack">${picture(r)}<section class="panel stack"><h2>Ingrediënten</h2>
 <div class="row spread">${btn('less','','minus','','','Minder personen')}<strong>${portion} pers.</strong>${btn('more','','plus','','','Meer personen')}</div>
 ${portionButton(r)}<div>${r.ingredients.map(i=>`<div class="entry row spread"><span>${esc(i.name)}</span><strong>${i.estimate?"≈ ":""}${amount(i,portion/r.servings)}</strong></div>`).join('')}</div>
 ${btn('list','Op de boodschappenlijst','cart','primary')}</section></div>
 <div class="stack"><section class="panel stack"><h2>Bereiding</h2>${method(r)}${btn('log','Dit heb ik gekookt','plus','primary')}</section>
 <section class="panel"><h3>${history.length}× gekookt</h3>${history.map(c=>entry(c,false)).join('')}</section>${btn('versions','Vorige versies','clock')}${r.mine?btn('delete','Recept verwijderen','','bare danger'):''}</div></div></div>`
}
const entry=(c,full)=>`<div class="entry logrow"><div class="row spread wraprow"><div>${full?btn('open',esc(find(c.recipe).title),'','bare',c.recipe):''}<small>${esc(c.cook)} · ${date(c.day)}</small></div><div class="row">${c.member===db.user.id?btn('note' ,c.note?'Bewerk':'Notitie','edit','bare',c.id)+btn('undo','','x','bare danger',c.id,'Kookbeurt verwijderen'):''}</div></div>${c.note?`<p>${esc(c.note)}</p>`:''}</div>`
let photoPoll
function render(){
 clearTimeout(photoPoll)
 if(db?.recipes.some(r=>r.photoPending))photoPoll=setTimeout(async function poll(){
  await refresh()
  if(db?.recipes.some(r=>r.photoPending)){clearTimeout(photoPoll);photoPoll=setTimeout(poll,2500)}
 },2500)
 if(!db)return
 showProfile()
 let path=location.hash.slice(1);document.body.dataset.view=path||'library'
 current=path.startsWith('recipe/')?find(path.split('/')[1]):null
 if(!portion&&current)portion=mealFromPath()?.portions||current.preferred||current.servings
 let count=db.shopping.filter(i=>!i.done&&!i.water).length
 $('nav').innerHTML=[['library','Recepten','book'],['week','Weekmenu','calendar'],['history','Geschiedenis','clock'],['shopping','Boodschappen'+(count?` <span class="badge">${count}</span>`:''),'cart']].map(([a,t,k])=>btn(a,t,k,(path=='history'||path=='week'||path=='shopping'?path:'library')==a?'on':'')).join('')
 if(current)detail(current)
 else if(path=='week')weekView()
 else if(path=='shopping')shopping()
 else if(path=='history')main.innerHTML=`<section class="stack narrow"><h1>Kookgeschiedenis</h1><div class="panel">${db.cooks.map(c=>entry(c,true)).join('')||'<p>Tik bij een recept op ‘Dit heb ik gekookt’ om je eerste kookbeurt te bewaren.</p>'}</div></section>`
 else library()
}
function suggest(skip){
 let list=visibleRecipes().filter(r=>r.id!=skip)
 if(!list.length)list=visibleRecipes()
 if(!list.length)return notice(db.recipes.length?'Geen recepten met deze filters.':'Voeg eerst een recept toe.')
 const score=r=>{let h=logs(r.id);return (h.length?Math.min(60,(Date.parse(today())-Date.parse(h[0].day))/86400000):65)-Math.min(h.length,10)*2+Math.random()*12}
 let r=list.map(r=>[score(r),r]).sort((a,b)=>b[0]-a[0])[0][1],h=logs(r.id)
 modal('Zin in iets anders?',`<div class="stack">${card(r).replace(/<button.*?<\/button>/,'')}<p>${h.length?`Laatst gekookt op ${date(h[0].day)} · ${h.length} keer in totaal.`:'Dit gerecht heb je nog niet gemaakt.'} Gerechten die je minder vaak of al een tijdje niet hebt gemaakt, krijgen voorrang.</p><div class="row">${btn('open','Bekijk recept','','primary',r.id)}${btn('suggest','Verras me','spark','',r.id)}</div></div>`)
}
function editor(r={}){
 draft=r
 modal(r.notes?'Controleer je recept':r.id?'Recept bewerken':'Nieuw recept',`<form id="edit" class="stack">
 ${r.notes?`<p>${esc(r.notes)}</p>`:''}
 ${scopeField(r)}<label>Naam van het gerecht<input name="title" value="${esc(r.title)}" maxlength="150" required></label>
 <div class="row"><label>Personen<input name="servings" type="number" min="1" max="1000" required value="${r.servings||2}"></label>

 <label>Categorie<select name="category">${cats.map(k=>`<option value="${k}" ${(r.category||'Dinner')==k?'selected':''}>${kitchen[k]}</option>`).join('')}</select></label></div>
 <label>Ingrediënten<small>Eén per regel. Geef bij tl en el ook het totale gewicht op. Gebruik AI voor cups en breuken.</small>
 <textarea name="ingredients" placeholder="200 g bloem&#10;2 eieren&#10;1 el (13,5 g) olie" required>${esc(r.ingredients?.map(ingredientLine).join('\n'))}</textarea></label>
 ${r.riceCooker?'<label class="tick"><input name="riceCooker" type="checkbox" checked>Zilvervliesrijst in de rijstkoker · 45–50 minuten parallel</label><small>Sumak plant de start automatisch vóór het afmaken. Controleer de hoeveelheid droge rijst. Gebruik de watermarkering van je rijstkoker.</small>':''}
 ${phaseForm(r)}
 ${photoField(r)}<button class="primary">Recept opslaan</button></form>`)
}
const lines=t=>t.trim().split('\n').map(s=>s.trim()).filter(Boolean)
function parse(s){
 if(/^\d+\s*\/|^\d+\s+\d+\/|^[½¼¾⅓⅔]/.test(s))throw Error('Gebruik een decimaal getal voor breuken.')
 let m=s.match(/^(\d+(?:[.,]\d+)?)\s*(?:(kg|g|ml|l|tsp|tbsp|el|tl|oz|lb|lbs)\b\s*)?(?:\(([\d.,]+)\s*g\)\s*)?(.+)$/i)
 if(!m){if(/^\d/.test(s))throw Error('Vul de naam van het ingrediënt in.');return {name:s,qty:null,unit:''}}
 let [,q,u='',g,name]=m
 u=u.toLowerCase();u=({el:"tbsp",tl:"tsp"})[u]||u;q=Number(q.replace(',','.'))
 if(/^(cups?|ounces?|pounds?|teaspoons?|tablespoons?|fl oz)\b/i.test(name))throw Error('Gebruik AI voor cups of schrijf de maten als g, ml, tl of el.')
 if(['lb','lbs','oz'].includes(u)){q=num(q*(u=='oz'?28.349523:453.59237));u='g'}
 if(['tbsp','tsp'].includes(u)&&!g)throw Error(`Geef het totale gewicht van ${name} op, bijvoorbeeld 1 tl (4 g) suiker.`)
 return {name,unit:u,qty:q,grams:g?Number(g.replace(',','.')):null}
}
function ask(edit){
 modal(edit?'Aanpassen met AI':'Recept toevoegen',`<form id="ai" class="stack">
 <p>${edit?'Wat wil je veranderen? Kies straks welke wijzigingen je wilt overnemen. Pas fasen en tijden handmatig aan.':'Plak een recept of kies een foto van de tekst. AI zet de hoeveelheden om naar metrische maten.'}</p>
 <textarea name="text" placeholder="${edit?'Maak de saus wat dikker zonder room…':'Plak hier je recept…'}" ${edit?'required':''}></textarea>
 ${edit?'':'<label>Foto van het recept<input type="file" name="photo" accept="image/*"></label>'}
 <small>${db.local?'Lokale AI · llama-swap':esc(db.provider)} · ${esc(db.model)}</small>
 <button class="primary">${edit?'Bekijk aanpassingen':'Recept inlezen'}</button>
 ${edit?'':btn('discover','Zoek online of bedenk een recept','spark','gold')}${edit?'':btn('write','Zelf schrijven','edit')}</form>`)
 $('#ai').original=edit?current:null
}
async function resize(file){
 let img=await createImageBitmap(file),c=document.createElement('canvas'),k=Math.min(1,1800/Math.max(img.width,img.height))
 c.width=img.width*k;c.height=img.height*k;c.getContext('2d').drawImage(img,0,0,c.width,c.height);img.close()
 return c.toDataURL('image/jpeg',.84).split(',')[1]
}
document.addEventListener('submit',async e=>{
 e.preventDefault()
 let f=e.target,d=Object.fromEntries(new FormData(f)),submit=f.querySelector('button:not([type=button])')
 if(submit.disabled)return
 let old=submit.textContent;submit.disabled=true
 try{
 if(f.matches('.adviceForm'))await askAdvice(f,d)
 else if(f.matches('#accountForm,#explore,.webResult,.household'))await profileSubmit(f,d,submit)
 else if(f.id=='edit'){
 if(draft.id&&!confirm('Dit gedeelde recept voor iedereen wijzigen?'))return
 let fields={...d,source:draft.source,ingredients:readIngredients(d.ingredients),phases:readPhases(),art:draft.art,version:draft.version,estimated:draft.estimated}
 fields.ingredients.forEach(i=>{if(draft.ingredients?.some(x=>x.name===i.name&&x.qty===i.qty&&x.estimate))i.estimate=true});if(d.dish?.size)fields.coverPhoto=await resize(d.dish);delete fields.dish;await change('save',draft.id,fields);shelf='shared';portion=null;go('recipe/'+db.saved);render();notice('Recept opgeslagen')
 }else if(f.id=='item'){await change('add',null,{labels:[d.item]});$('#item input').focus()}
 else if(f.id=='cook'){
 await change('cook',current.id,{day:d.day,note:d.note});forgetProgress(current)
 notice('Kookbeurt bewaard')
 }
 else if(f.id=='ai'){
 let r=f.original
 if(!r&&!d.photo?.size&&!d.text.trim())throw Error('Plak een recept of kies een foto.')
 submit.textContent=db.local?'Lokale AI is bezig…':'Even geduld…'
 let photo=d.photo?.size?await resize(d.photo):null
 if(r){
   let result=await api('revise',{provider:db.provider,id:r.id,version:r.version,text:d.text})
   if(dialog.open&&f.isConnected)editPreview(r,result)
 }else{
   let result=await api('draft',{provider:db.provider,photo,text:d.text.trim()||'Import the recipe in this image.'})
   if(dialog.open&&f.isConnected)editor({...result,notes:result.notes||'Controleer hoeveelheden, temperaturen en geschatte gewichten.'})
 }
 }
 else if(['meal','note','weekly','alarm'].includes(f.id))await kitchenSubmit(f,d)
 else await extraSubmit(f,d,submit)
 }catch(e){if(f.isConnected)error(e);else notice(e.message)}
 finally{submit.disabled=false;submit.textContent=old}
})
document.addEventListener('change',async e=>{
 if(e.target.dataset.step){let k=profileKey('step')+e.target.dataset.step;if(e.target.checked)sessionStorage.setItem(k,"1");else sessionStorage.removeItem(k);return}
 let id=e.target.dataset.item
 if(id)try{await change('check',+id,{done:e.target.checked})}catch(err){render();error(err)}
})
document.addEventListener('keydown',e=>{if(e.key=='Enter'&&e.target.matches('.card'))e.target.click()})
document.addEventListener('click',async e=>{
 let b=e.target.closest('[data-a]')
 if(!b)return
 let a=b.dataset.a,id=b.dataset.id
 try{
 if(['library','shopping','history','week'].includes(a))go(a)
 if(a=='close')dialog.close()
 if(a=='open'){if(!find(id)?.favorite)shelf='shared';go('recipe/'+id)}
 if(a=='rotate'){slide(+id)}
 if(a=='filter'){filter=id;document.querySelectorAll('[data-a=filter]').forEach(el=>el.classList.toggle('on',el==b));cards()}
 if(a=='diet'){dietary=dietary===id?null:id;cards()}
 if(a=='acceptEdits')$('#diffs').apply()
 if(a=='versions')await versions(current)
 if(a=='restore'&&confirm('Dit gedeelde recept voor iedereen herstellen?')){
   portion=null;await change('restore',current.id,{version:current.version,restore:+id});notice('Recept hersteld')
 }
 if(a=='new'||a=='revise')ask(a=='revise')
 if(a=='write'||a=='edit')editor(a=='edit'?current:{})
 if(a=='more'||a=='less'){portion=Math.min(1000,Math.max(1,portion+(a=='more'?1:-1)));detail(current)}
 if(a=='log')modal('Kookbeurt toevoegen',`<form class="stack" id="cook"><label>Gekookt op<input type="date" name="day" required value="${today()}" max="${today()}"></label>${noteField('')}<button class="primary">Bewaren</button></form>`)
 if(a=='clearAdvice')clearAdvice()
 if(a=='list')shopReview()
 if(a=='suggest')suggest(+id)
 if(a=='delete'&&confirm('Voor iedereen verwijderen! '+'Dit recept, alle versies, ingeplande maaltijden en de kookgeschiedenis verwijderen?')){await change(a,current.id);go('library')}
 if(['remove','favorite','clear'].includes(a)||a=='undo'&&confirm('Deze kookbeurt verwijderen?'))await change(a,+id)
 await profileClick(a,id,b);await extraClick(a,id,b);await kitchenClick(a,id,b)
 }catch(e){error(e)}
})
window.onhashchange=()=>{leaveFocus();dialog.close();portion=null;render();scrollTo(0,0)}
async function refresh(){
 if(!signedIn||loading||dialog.open)return
 loading=true
 try{let next=await api('state');if(!dialog.open&&JSON.stringify(next)!=JSON.stringify(db)){db=next;render()}}
 catch(e){if(!db)main.textContent='Sumak is niet bereikbaar. Controleer je verbinding.';else error(e)}
 finally{loading=false}
}
window.addEventListener('online',refresh)
document.addEventListener('visibilitychange',()=>{if(!document.hidden&&!document.activeElement.matches('input,textarea'))refresh()})
startProfile()
if('serviceWorker' in navigator)navigator.serviceWorker.register('/sw.js')
