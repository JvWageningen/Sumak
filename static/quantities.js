function roundAmount(q,u){
 if(u==='g'||u==='ml')return Number.isInteger(q)?q:q<10?Math.round(q):q<150?Math.round(q/5)*5:q<500?Math.round(q/10)*10:Math.round(q/25)*25
 if(u==='kg'||u==='l')return Math.round(q*100)/100
 if(u==='tsp'||u==='tbsp')return Math.round(q*4)/4
 return q
}
function fmt(q,u){const v=roundAmount(q,u);return v.toLocaleString('nl-NL',{maximumFractionDigits:u==='kg'||u==='l'||u==='tsp'||u==='tbsp'?2:u?0:2,useGrouping:false})}
function amount(i,scale=1){
 return i.qty==null?'':`${fmt(i.qty*scale,i.unit)} ${({tsp:'tl',tbsp:'el'})[i.unit]||i.unit}${i.grams?` (≈ ${fmt(i.grams*scale,'g')} g)`:''}`.trim()
}

// Annotate a presentation copy only. Neither editors nor timers consume this markup.
const ingredientWords=text=>Array.from(text.matchAll(/[\p{L}\p{M}]+(?:['’][\p{L}]+)*/gu),m=>({
 start:m.index,end:m.index+m[0].length,word:m[0].toLowerCase().replaceAll('’',"'")
}))
const ingredientVariants=[
 ['bosui','bosuien','bosuitjes','bosuitje','lente-ui','lente-uitjes'],
 ['ui','uien','uitje','uitjes'],['ei','eieren'],['teen','tenen','teentje','teentjes'],
 ['kippendijblokjes','kippendijen','kippendij'],['kippenbout','kippenbouten'],
 ['knoflook','knoflookteen','knoflookteentjes'],['sesam','sesamzaad','sesamzaadjes'],
 ['chiliolie','chili-olie'],['rijstazijn','azijn'],['gochujang','gojuchang'],
 ['honing','honig'],['tahin','tahini'],['citroen','citroenen','citroensap'],
 ['limoen','limoenen','limoensap'],['tomaat','tomaten'],['aardappel','aardappelen','aardappels'],
 ['bladgroente','bladgroenten'],['ramennoedels','ramen'],
 ['peper','pepers'],['aubergine','aubergines'],['komkommer','komkommers'],
 ['wortel','wortels','wortelen'],['champignon','champignons'],['paprika',"paprika's"],
 ['pinda',"pinda's"],['pistachenoot','pistachenoten'],['plakje','plakjes']
]
const qualifiers=new Set(('verse vers gedroogde gemalen geraspte geroosterde fijn fijngehakte gehakte gesneden gesnipperde geperste geschilde gerookte ongezouten gezouten rauwe rijpe gepelde grote kleine middelgrote rijpe neutrale krokante platte fijngehakt koud koude warm warme heet hete biologische extra vierge ah tenen teen teentjes teentje plakjes plakje stuk stuks blik blikje bos bosje takjes takje eetlepels theelepels').split(' '))
const wordKey=w=>w.replace(/[\s-]/g,'').replaceAll("’","'")
function ingredientIndex(r){
 const names=new Map()
 function add(words,i,score){
  const key=wordKey(words.join(''))
  if(key.length<2)return
  const old=names.get(key)
  if(!old||old.score<score)names.set(key,{i,score})
  else if(old.score===score&&old.i!==i)old.i=null
 }
 for(const i of r.ingredients){
  const words=ingredientWords(i.name.split(/[,(]/)[0]).map(t=>t.word)
  add(words,i,4)
  const core=words.filter(w=>!qualifiers.has(w))
  add(core,i,3)
  for(const w of core){
   if(['en','of','met','voor','van','in','de','het','pasta','poeder','flakes','saus','groen','vega','rode','groene','zoete','bruine','milde','zwarte','witte','donkere','lichte','smaak'].includes(w))continue
   add([w],i,2)
   for(const forms of ingredientVariants)if(forms.includes(w))for(const alias of forms)add([alias],i,1)
  }
  if(core.includes('bonenpasta')&&/doubanjiang/i.test(i.name))add(['doubanjiang'],i,3)
  if(core.includes('shiitake'))add(['paddenstoelen'],i,1)
  if(core.includes('kippendijblokjes')||core.includes('kippendijen'))add(['kip'],i,1)
  if(core.includes('haverdrank'))add(['haver','of','sojadrink'],i,2)
 }
 return names
}
const measures={el:['tbsp',1],tl:['tsp',1],eetlepel:['tbsp',1],eetlepels:['tbsp',1],theelepel:['tsp',1],theelepels:['tsp',1],tablespoon:['tbsp',1],tablespoons:['tbsp',1],teaspoon:['tsp',1],teaspoons:['tsp',1],g:['g',1],gram:['g',1],kg:['g',1000],ml:['ml',1],l:['ml',1000],liter:['ml',1000],kop:['ml',240],koppen:['ml',240],cup:['ml',240],cups:['ml',240]}
const numWord=String.raw`(?:\d+\s+\d+\/\d+|\d+\/\d+|\d+(?:[.,]\d+)?|½|¼|¾|⅓|⅔)`
const explicitMeasure=new RegExp(`(^|[^\\p{L}\\d.,/–-])(${numWord})(?:\\s*(?:tot|–|-)\\s*(${numWord}))?\\s*(el|tl|eetlepels?|theelepels?|tablespoons?|teaspoons?|g|gram|kg|ml|l|liter|koppen|kop|cups?)?\\s+$`,'iu')
const valueOfMeasure=v=>({'½':.5,'¼':.25,'¾':.75,'⅓':1/3,'⅔':2/3})[v]??(v.includes('/')?(v.split(/\s+/).reduce((a,p)=>a+(p.includes('/')?(p.split('/').map(Number).reduce((x,y)=>x/y)):Number(p)),0)):Number(v.replace(',','.')))
function partOf(i,v,unit){
 const [kind,size]=measures[unit]||[unit,1]
 const [base,factor]=measures[i.unit]||[i.unit,1]
 if(kind!==base||!i.qty)return null
 return valueOfMeasure(v)*size/(i.qty*factor)
}

function mentions(text,names){
 const words=ingredientWords(text),matches=[]
 for(let n=0;n<words.length;n++){
  const start=words[n].start
  for(let j=Math.min(words.length,n+6);j>n;j--){
   const stop=words[j-1].end,phrase=text.slice(start,stop)
   if(!/^[\p{L}\p{M}'’ -]+$/u.test(phrase)||/\s(?:en|of)$/i.test(phrase))continue
   const hit=names.get(wordKey(phrase.toLowerCase()))
   if(!hit)continue
   const i=hit.i
   n=j-1
   if(!i?.qty||text[stop]==='-'||text[start-1]==='-')break
   const before=text.slice(0,start),after=text.slice(stop)
   const literal=before.match(explicitMeasure)
   const unit=literal?.[4]?.toLowerCase()||''
   const part=literal?partOf(i,literal[2],unit):null
   matches.push({i,start,stop,phrase,before,after,literal,part,unit})
   break
  }
 }
 return matches
}

// Include only unambiguous uses. For split amounts keep the share of the base
// quantity; baking times, dimensions, temperatures and serving counts stay literal.
function quantityContext(r){
 const names=ingredientIndex(r),parts=new Map()
 for(const p of r.phases)for(const step of p.steps){
  for(const m of mentions(step,names)){
   if(m.part==null&&!(halfOf.test(m.before)))continue
   const prior=parts.get(m.i)||{count:0,sum:0,split:false}
   if(m.literal&&restOf.test(m.before.slice(0,m.literal.index+m.literal[1].length)))prior.split=true
   prior.count++
   prior.sum+=m.part??0.5
   parts.set(m.i,prior)
  }
 }
 return {names,parts}
}
const halfOf=/(?:helft van(?: de| het)?|half|halve) $/i
const restOf=/(?:resterende|rest van(?: de| het)?|overgebleven) $/i
function incidental({phrase,before,after},r){
 if(/(?:\bextra|\bwat|\bnaar smaak|\bscheutje|\bsnufje|\been|\bper persoon|\bwit van de|\bgroen van de|\bdelen van de) $/i.test(before))return true
 if(/^\s+per persoon\b/i.test(after))return true
 if(/water$/i.test(phrase)&&(/rijstkoker/i.test(before+after)||/(?:pan|heet|kokend|ruim|koud kraan) $/i.test(before)||/^\s+(?:aan de kook|om |voor |glijden)/i.test(after)))return true
 if(r.riceCooker&&/zilvervliesrijst/i.test(phrase)&&!after.startsWith(' in de rijstkoker'))return true
 if(/(?:zodat|tot|of) (?:de |het )?$/i.test(before)||/^(?:laat |dek |controleer )/i.test(before)&&/minuten|uur|°C/i.test(after))return true
 return false
}
function measuredStep(text,r,servings,html=true,ctx=quantityContext(r)){
 const out=html?esc:x=>x
 const badge=v=>html?`<b class="stepAmount">${esc(v)}</b>`:`(${v})`
 const seen=new Set(),scale=servings/r.servings
 let result='',cursor=0
 for(const m of mentions(text,ctx.names)){
  const {i,start,stop,phrase,before,literal,part,unit}=m
  const parts=ctx.parts.get(i)
  let begin=start,quantity=''
  if(literal&&part!=null){
   begin=literal.index+literal[1].length
   const high=literal[3]&&partOf(i,literal[3],unit)
   // Optional top-up after an initial measure must fit the listed total.
   const remaining=parts&&Math.max(0,1-parts.sum+part)
   if(high&&parts?.count>1&&/eventueel|nog/i.test(before)&&remaining>0){
    quantity='max. '+amount(i,scale*Math.min(remaining,high))
   }else if(high)quantity=amount(i,scale*part)+' – '+amount(i,scale*high)
   else{
    const ratio=parts?.split&&parts.count>1?part/parts.sum:part
    quantity=amount(i,scale*ratio)
   }
  }else{
   if(literal||(seen.has(i)&&!restOf.test(before))||incidental(m,r))continue
   if(parts&&/^water$/i.test(phrase)&&!restOf.test(before)&&!halfOf.test(before))continue
   const rest=restOf.test(before)
   if(rest&&(!parts||parts.sum>=1))continue
   const share=rest?1-parts.sum:halfOf.test(before)?0.5:1
   quantity=(i.estimate?'≈ ':'')+amount(i,scale*share)
   if(!i.unit&&/^knoflook$/i.test(phrase)){
    quantity+=i.qty*scale*share===1?' teen':' tenen'
   }
  }
  if(begin<cursor)continue
  if(i.grams&&literal)quantity=quantity.replace(/≈ (\d+,\d{2,}) g/g,(_,n)=>'≈ '+Number(n.replace(',','.')).toLocaleString('nl-NL',{maximumFractionDigits:1})+' g')
  result+=out(text.slice(cursor,begin))
  result+=literal?badge(quantity)+' '+out(phrase):out(phrase)+' '+badge(quantity)
  cursor=stop
  seen.add(i)
 }
 return result+out(text.slice(cursor))
}
