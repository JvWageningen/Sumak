const assert=require('node:assert/strict')
const vm=require('node:vm')
const fs=require('node:fs')
const ctx={esc:s=>s.replaceAll('<','&lt;')}
vm.runInNewContext(fs.readFileSync(__dirname+'/static/quantities.js','utf8'),ctx)
function render(ingredients,steps,servings=4){
 const recipe={servings:2,ingredients,phases:[{steps}]}
 const original=JSON.stringify(recipe)
 const result=steps.map(s=>ctx.measuredStep(s,recipe,servings))
 assert.equal(JSON.stringify(recipe),original)
 return result.map(s=>s.replaceAll(/<\/?b[^>]*>/g,''))
}
const oil={name:'olie',qty:3,unit:'tbsp',grams:42}
const juice={name:'citroen',qty:1,unit:''}
const sugar={name:'suiker',qty:100,unit:'g'}
const water={name:'water',qty:600,unit:'ml'}
assert.deepEqual(render([oil],['Verhit 2 el olie.','Voeg de resterende 1 el olie toe.']),['Verhit 4 el (≈ 56 g) olie.','Voeg de resterende 2 el (≈ 28 g) olie toe.'])
assert.deepEqual(render([sugar],['Meng de helft van de suiker.','Voeg de rest van de suiker toe.']),['Meng de helft van de suiker 100 g.','Voeg de rest van de suiker 100 g toe.'])
assert.deepEqual(render([water],['Voeg 2 koppen water toe.','Voeg eventueel nog ½ tot 1 kop water toe.','Breng een pan water aan de kook.']),['Voeg 960 ml water toe.','Voeg eventueel nog max. 240 ml water toe.','Breng een pan water aan de kook.'])
assert.deepEqual(render([juice,sugar],['Meng de citroen en suiker. Bak 30–35 minuten op 220 °C.'],3),['Meng de citroen 1,5 en suiker 150 g. Bak 30–35 minuten op 220 °C.'])
assert.deepEqual(render([{...oil,name:'lichte sojasaus'},{...oil,name:'donkere sojasaus'}],['Meng de sojasaus.']),['Meng de sojasaus.'])
assert.deepEqual(render([oil],['<i>Voeg extra olie toe.']),['&lt;i>Voeg extra olie toe.'])
assert.deepEqual(render([water],['Voeg water toe volgens de handleiding van de rijstkoker.']),['Voeg water toe volgens de handleiding van de rijstkoker.'])
assert.deepEqual(render([oil],['Voeg 1 1/2 tablespoons olie toe.'],2),['Voeg 1,5 el (≈ 21 g) olie toe.'])
assert.deepEqual(render([water],['Voeg 3/4 cup water toe.']),['Voeg 360 ml water toe.'])
assert.equal(ctx.amount({name:'x',qty:59.15,unit:'ml'}),'60 ml')
assert.equal(ctx.amount({name:'x',qty:1892.7,unit:'ml'}),'1900 ml')
assert.equal(ctx.amount({name:'x',qty:42.52,unit:'g'}),'45 g')
assert.equal(ctx.amount({name:'x',qty:0.45,unit:'kg'}),'0,45 kg')
assert.equal(ctx.amount({name:'x',qty:236.59,unit:'ml'}),'240 ml')
console.log('Ingredient quantity checks passed')
