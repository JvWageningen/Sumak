import os, tempfile, unittest, json, io
from unittest.mock import patch
temp=tempfile.TemporaryDirectory()
os.environ['DATA']=temp.name
from server import app
app.testing=True
def sign_up(client):
    import uuid
    return client.post("/api/account",json=dict(op="register",name=uuid.uuid4().hex),headers={"X-Sumak":"1"})

class Library(unittest.TestCase):
    def setUp(self):
        self.client=app.test_client()
        sign_up(self.client)
        self.recipe=self.client.get('/api/state').json['recipes'][0]
    def post(self,data,route='change'):
        return self.client.post('/api/'+route,json=data,headers={'X-Sumak':'1'})
    def test_import(self):
        with patch('server.urllib.request.urlopen') as call:
            for src in [{'text':'Import spaghetti'}, {'photo':'YWJj','text':'Read this recipe'}, {'text':'Make the sauce thicker'}]:
                call.return_value=io.BytesIO(json.dumps({'choices':[{'message':{'content':json.dumps(self.recipe)}}]}).encode())
                res=self.post(src,'draft')
                self.assertEqual(res.status_code,200)
                self.assertEqual(res.json['ingredients'],[{k:v for k,v in i.items() if k not in ('water','pantry')} for i in self.recipe['ingredients']])
                sent=json.loads(call.call_args.args[0].data)['messages'][1]
                if 'photo' in src:
                    self.assertTrue(sent['content'][1]['image_url']['url'].endswith(src['photo']))
                    sent['content']=sent['content'][0]['text']
                self.assertEqual(sent['content'],src['text'])
    def test_wake(self):
        import server
        with patch.dict(os.environ,{'WOL_MAC':'02:00:00:00:00:01','WOL_BROADCAST':'192.0.2.255'}), patch('server.socket.socket') as sock, patch('server.time.sleep'), patch('server.urllib.request.urlopen') as call:
            from unittest.mock import MagicMock
            response=MagicMock()
            response.__enter__.return_value.status=200
            call.side_effect=[TimeoutError(),response]
            server.wait_for_pc()
            sock.return_value.__enter__.return_value.sendto.assert_called_once_with(bytes.fromhex('ff'*6+'020000000001'*16),('192.0.2.255',9))
    def test_wait_for_pc_http_error_means_awake(self):
        import server, urllib.error
        with patch.dict(os.environ,{'WOL_MAC':'02:00:00:00:00:01','WOL_BROADCAST':'192.0.2.255'}), patch('server.socket.socket') as sock, patch('server.time.sleep'), patch('server.urllib.request.urlopen',side_effect=urllib.error.HTTPError('http://127.0.0.1:8080/v1/models',401,'Unauthorized',{},None)) as call:
            server.wait_for_pc()
            call.assert_called_once()
            sock.assert_not_called()
    def test_connect_uses_wal(self):
        import server
        with server.connect() as db:
            self.assertEqual(db.execute('pragma journal_mode').fetchone()[0],'wal')
    def test_catalog_missing_cache_is_stale_not_500(self):
        import market
        with tempfile.TemporaryDirectory() as d, patch.object(market,'CACHE',__import__('pathlib').Path(d)/'gone.json'), patch.object(market,'_current',None), patch.object(market,'_retry',0), patch('market.urllib.request.urlopen',side_effect=OSError('offline')):
            with self.assertRaises(ValueError):
                market.catalog()
    def test_edit_conflict(self):
        data=dict(self.recipe,op='save')
        self.assertEqual(self.post(data).status_code,200)
        self.assertEqual(self.post(data).status_code,409)
    def test_validation(self):
        for updates in [dict(servings=0),dict(ingredients=[dict(name='salt',qty=1,unit='tsp')]),dict(ingredients=[dict(name='sugar',qty=1,unit='cup')])]:
            self.assertEqual(self.post(dict(self.recipe,op='save',**updates)).status_code,400)
        self.assertEqual(self.client.post('/api/change',json={'op':'clear'}).status_code,403)
    def test_history(self):
        for day in ['2026-02-02','2026-01-03']:
            result=self.post(dict(op='cook',id=self.recipe['id'],day=day)).json
        self.assertEqual([x['day'] for x in result['cooks']],['2026-02-02','2026-01-03'])
    def test_rounding(self):
        from kitchen import metric,water,pantry
        def convert(q,u,n):return metric(dict(qty=q,unit=u,name=n))
        self.assertEqual(convert(1.5,'oz','shiitake')['qty'],45)
        self.assertEqual(convert(42.52,'g','shiitake')['qty'],45)
        self.assertEqual(convert(.25,'cup','bieslook')['qty'],12)
        self.assertEqual(convert(1,'cup','prei')['qty'],90)
        self.assertEqual(convert(1.25,'g','gist')['qty'],1.25)
        self.assertTrue(water('koud water'))
        self.assertFalse(water('kokoswater'))
        self.assertTrue(pantry('lichte sojasaus'))
        self.assertFalse(pantry('verse bieslook'))
    def test_metric_normalizes(self):
        from kitchen import metric, clean_name, split_phases
        self.assertEqual(metric(dict(qty=0.45,unit='kg',name='rundvlees'))['qty'],450)
        self.assertEqual(metric(dict(qty=0.45,unit='kg',name='rundvlees'))['unit'],'g')
        self.assertEqual(metric(dict(qty=1.92,unit='l',name='water'))['qty'],1920)
        self.assertEqual(metric(dict(qty=59.15,unit='ml',name='gochugaru'))['qty'],60)
        self.assertEqual(metric(dict(qty=59.15,unit='ml',name='lente-uitjes'))['unit'],'g')
        self.assertEqual(metric(dict(qty=59.15,unit='ml',name='lente-uitjes'))['qty'],25)
        self.assertEqual(metric(dict(qty=236.59,unit='ml',name='paksoi'))['unit'],'g')
        self.assertEqual(clean_name(dict(name='gr bloem',qty=400,unit=''))['unit'],'g')
        self.assertEqual(clean_name(dict(name='gr bloem',qty=400,unit=''))['name'],'bloem')
        self.assertEqual(clean_name(dict(name='eetlepel olijfolie',qty=1,unit=''))['unit'],'tbsp')
        self.assertEqual(clean_name(dict(name='3 bosuitjes',qty=2,unit=''))['name'],'bosuitjes')
        split=split_phases(dict(phases=[dict(kind='cook',minutes=30,steps=['Snijd de ui en was de sla.','Laat de bonen 8 uur weken.','Fruit de ui in de pan.','Garneer met peterselie en serveer.'])]))
        self.assertEqual([p['kind'] for p in split['phases']],['prep','wait','cook','finish'])
    def test_profiles(self):
        info={'provider':'Mistral','model':'example','key':'secret-test'}
        try:
            self.assertEqual(self.post(info,'settings').json['local'],False)
            self.assertNotIn('secret-test',self.client.get('/api/settings').text)
            self.assertNotIn('secret-test',self.client.get('/api/state').text)
            self.assertEqual(self.post({'provider':'local','text':'foo'},'draft').status_code,409)
            with patch('server.urllib.request.urlopen') as call:
                call.return_value=io.BytesIO(json.dumps({'choices':[{'message':{'content':json.dumps(self.recipe)}}]}).encode())
                self.assertEqual(self.post({'provider':'Mistral','text':'foo'},'draft').status_code,200)
                req=call.call_args.args[0]
                self.assertEqual(req.full_url,'https://api.mistral.ai/v1/chat/completions')
                self.assertEqual(req.get_header('Authorization'),'Bearer secret-test')
        finally:
            self.post({'provider':'Mistral','forget':True},'settings')
    def test_shopping(self):
        result=self.post({'op':'add','fromRecipe':True,'labels':['600 ml water (inclusief weekvocht)','12 g bieslook']}).json
        self.assertEqual(len(result['shopping']),1)
        item=result['shopping'][0]
        self.post({'op':'check','id':item['id'],'done':True})
        self.assertEqual(self.post({'op':'products','items':[dict(id=item['id'],original=item['label'],label='test')]}).status_code,400)
    def test_phases(self):
        data=dict(self.recipe,op='save',id=None,phases=[dict(kind='early',minutes=2,steps=['Week.']),dict(kind='wait',minutes=240,steps=['Wacht.']),dict(kind='cook',minutes=6,steps=['Bak.'])])
        self.assertEqual(self.post(data).json['recipes'][0]['minutes'],248)
    def test_catalogue(self):
        import market
        def product(key,name,size,cents):
            return (dict(sku=key,shop='ah',name=name,size=size,cents=cents,url='https://www.ah.nl/producten/product/'+key),market.norm(name),set(market.norm(name).split()))
        rows={'a':product('a','AH Prei','90 g',110),'b':product('b','AH Prei','150 g',150),'c':product('c','AH Prei soep','150 g',80),'d':product('d','AH Prei','per stuk',40)}
        options=market.search(rows,'1 × 130 g Prei','2026-12-12')['options']
        self.assertEqual([(i['sku'],i['total']) for i in options if i['auto']],[('b',150),('a',220)])
        self.assertFalse(market.search(rows,'gedroogde prei','2026-12-12')['options'])
        with patch('market.catalog',return_value=({'ah':rows},'2026-12-12',False)):
            data=self.post({'op':'add','labels':['130 g Prei'],'choices':[options[0]]}).json
            new=data['shopping'][-1]
            self.assertEqual(new['product']['sku'],'b')
            self.assertEqual(new['label'],'130 g Prei')
            update=dict(id=new['id'],original=new['label'],previous=new['product'],product=options[1])
            saved=self.post({'op':'products','items':[update]}).json['shopping'][-1]
            self.assertEqual(saved['product']['total'],220)
            update.update(previous=saved['product'],product=None)
            self.assertIsNone(self.post({'op':'products','items':[update]}).json['shopping'][-1]['product'])
        self.post({'op':'remove','id':new['id']})
    def test_full_clear(self):
        items=self.post({'op':'add','labels':['a','b']}).json['shopping']
        self.post({'op':'check','id':items[0]['id'],'done':True})
        self.assertEqual(self.post({'op':'clearAll','ids':[]}).status_code,400)
        self.assertEqual(self.post({'op':'clearAll','ids':[r['id'] for r in items]}).json['shopping'],[])

class RevisionTests(unittest.TestCase):
    def setUp(self):
        self.client=app.test_client()
        sign_up(self.client)
        self.headers={'X-Sumak':'1'}
        self.sample=dict(title='Proefrecept',category='Dinner',servings=2,
            ingredients=[dict(name='kaas',qty=80,unit='g',grams=None)],
            phases=[dict(kind='early',minutes=2,steps=['Maak de marinade.']),
                    dict(kind='wait',minutes=30,steps=['Laat staan.']),
                    dict(kind='prep',minutes=4,steps=['Snijd fijn.\nHoud apart.']),
                    dict(kind='wait',minutes=30,steps=['Laat staan.']),
                    dict(kind='finish',minutes=5,steps=['Verdeel de kaas. Laat 3–5 minuten smelten.'])])
        self.saved=self.change(dict(self.sample,op='save')).json['recipes'][0]
    def change(self,d):
        return self.client.post('/api/change',json=d,headers=self.headers)
    def test_patch(self):
        from server import proposals
        patch=dict(ingredients=[],steps=[dict(id='S5.1',find='kaas',replace='mozzarella')],notes='')
        out=proposals(self.saved,patch)
        self.assertEqual(len(out),1)
        self.assertEqual(out[0]['after'],'Verdeel de mozzarella. Laat 3–5 minuten smelten.')
        self.assertEqual(out[0]['phase'],4)
        for ref,fragment,replace in [('S5.1','onbekend',''),('S10.3','kaas',''),('S5.1',self.saved['steps'][-1],'')]:
            patch['steps']=[dict(id=ref,find=fragment,replace=replace)]
            with self.assertRaises(ValueError): proposals(self.saved,patch)
        with self.assertRaises(ValueError):proposals(self.saved,self.saved)
    def test_repeated_edits_restore(self):
        saved=self.saved
        for n in range(3):
            data=dict(saved,op='save',title='Gewijzigd '+str(n))
            saved=self.change(data).json['recipes'][0]
            self.assertEqual(saved['phases'],self.sample['phases'])
            self.assertEqual(saved['minutes'],71)
        key=saved['id']
        versions=self.client.get('/api/revisions/'+str(key)).json['versions']
        self.assertEqual([i['version'] for i in versions],[3,2,1])
        restore=dict(id=key,version=4,restore=1,op='restore')
        restored=self.change(restore).json['recipes'][0]
        self.assertEqual(restored['phases'],self.sample['phases'])
        self.assertEqual(restored['title'],self.sample['title'])
        self.assertEqual(self.change(restore).status_code,409)
        self.assertEqual(self.change(dict(restored,op='save',phases=None)).status_code,400)
    def test_no_whole_recipe_fallback(self):
        from unittest.mock import patch
        data=dict(id=self.saved['id'],version=self.saved['version'],text='Halveer kaas')
        with patch('server.generate',return_value=self.sample):
            self.assertEqual(self.client.post('/api/revise',json=data,headers=self.headers).status_code,400)
        with patch('server.generate') as generate:
            self.assertEqual(self.client.post('/api/revise',json=dict(data,version=0),headers=self.headers).status_code,409)
            generate.assert_not_called()
        self.assertEqual(self.client.get('/api/state').json['recipes'][0],self.saved)
    def test_week_menu(self):
        recipe=self.saved['id']
        plan=dict(op='meal',recipe=recipe,serve='2026-12-31T18:30',portions=4)
        meal=self.change(plan).json['meals'][0]
        self.assertEqual(meal['portions'],4)
        for v in [0,1.5,-1]:
            self.assertEqual(self.change(dict(plan,portions=v)).status_code,400)
        edit=dict(plan,id=meal['id'],version=meal['version'],serve='2027-01-01T20:00')
        updated=self.change(edit).json['meals'][0]
        self.assertEqual(updated['serve'],edit['serve'])
        self.assertEqual(self.change(edit).status_code,400)
        self.assertEqual(self.change(dict(edit,op='unplan')).status_code,400)
        self.assertEqual(self.change(dict(updated,op='unplan')).json['meals'],[])
        self.change(plan)
        self.assertEqual(self.change(dict(op='delete',id=recipe)).json['meals'],[])

    def test_cook_notes(self):
        event=dict(op='cook',id=self.saved['id'],day='2026-12-14')
        c=self.change(event).json['cooks'][0]
        self.assertEqual(c['note'],'')
        edit=dict(op='note',id=c['id'],original='',note='Meer gember')
        result=self.change(edit).json
        self.assertEqual(result['cooks'][0],dict(c,note=edit['note']))
        self.assertEqual(self.change(edit).status_code,400)
        self.assertEqual(result['recipes'][0],self.saved)
        self.assertEqual(self.change(dict(edit,original=edit['note'],note='')).json['cooks'][0],c)

class Profiles(unittest.TestCase):
    def setUp(self):
        self.a,self.b=app.test_client(),app.test_client()
        self.headers={'X-Sumak':'1'}
        for c in (self.a,self.b):sign_up(c)
        self.r=self.state(self.a)['recipes'][0]
    def state(self,c):
        return c.get('/api/state').json
    def post(self,c,op,route='change',**p):
        return c.post('/api/'+route,json=dict(op=op,**p),headers=self.headers)
    def test_isolation(self):
        a,b=self.a,self.b
        k=self.r['id']
        self.post(a,'favorite',id=k)
        self.post(a,'portions',id=k,portions=7)
        self.assertEqual(self.state(a)['recipes'][0]['preferred'],7)
        self.assertIsNone(self.state(b)['recipes'][0]['preferred'])
        self.assertFalse(self.state(b)['recipes'][0]['favorite'])
        self.assertEqual(self.post(a,'portions',id=k,portions=-1).status_code,400)
        new=dict(self.r,title='Samen',scope='private',coverPhoto='/9j/2Q==')
        new.pop('id')
        key=self.post(a,'save',**new).json['saved']
        self.assertIn(key,[r['id'] for r in self.state(b)['recipes']])
        self.assertEqual(b.get('/cover/'+str(key)).status_code,200)
        self.assertEqual(self.post(b,'delete',id=key).status_code,403)
        self.post(a,'add',labels=['secret'])
        self.post(b,'clearAll',ids=[])
        self.assertFalse(self.state(b)['shopping'])
        self.assertEqual(self.state(a)['shopping'][0]['label'],'secret')
        self.post(a,'set','settings',provider='Mistral',key='test',model='abc')
        self.assertTrue(self.state(b)['local'])
        self.assertFalse(self.state(a)['local'])
    def test_household(self):
        a,b=self.a,self.b
        k=self.r['id']
        self.post(a,'cook',id=k,note='privé',day='2026-12-10')
        self.assertFalse(self.state(b)['cooks'])
        invite=self.post(a,'house',action='create',name='Home').json['house']['code']
        joined=self.post(b,'house',action='join',code=invite).json
        self.assertEqual(len(joined['cooks']),1)
        log=joined['cooks'][0]
        self.assertEqual(log['recipe'],k)
        self.assertEqual(log['note'],'')
        self.post(b,'undo',id=log['id'])
        self.assertEqual(len(self.state(a)['cooks']),1)
        self.assertNotEqual(self.state(a)['house']['code'],invite)
        self.assertEqual(self.post(b,'house',action='disband').status_code,403)
        self.post(a,'house',action='disband')
        self.assertFalse(self.state(b)['cooks'])
        self.assertFalse(self.state(b)['house'])
    def test_password(self):
        c=app.test_client()
        self.assertEqual(c.get('/api/state').status_code,401)
        self.post(c,'register','account',name='Voedsel',password='test-pass')
        uid=self.state(c)['user']['id']
        self.post(c,'logout','account')
        self.assertEqual(c.get('/api/state').status_code,401)
        self.assertEqual(self.post(c,'login','account',id=uid,password='wrong').status_code,403)
        self.assertEqual(self.post(c,'login','account',id=uid,password='test-pass').status_code,200)
    def test_web_drafts(self):
        import discover
        for url in ('http://localhost/','https://www.lekkerensimpel.com@invalid.com/path','https://www.recipetineats.com/../'):
            self.assertIsNone(discover.valid_source(url))
        url='https://thewoksoflife.com/panko-chicken/'
        with patch('discover.read',return_value={'steps':['Cook']}),patch('server.generate',return_value=self.r.copy()) as ai:
            for mode in ('source','adapt','create'):
                ai.return_value=dict(self.r,phases=self.r['phases'] if mode=='create' else {'step1':self.r['phases'][0]})
                result=self.post(self.a,'draft','draft',mode=mode,source=url,text='Test')
                self.assertEqual(result.status_code,200)
                self.assertEqual(result.json.get('source'),url if mode!='create' else None)
        self.assertEqual(self.state(self.a)['recipes'][0],self.r)


class Upgrade(unittest.TestCase):
    def test_claim_once(self):
        import accounts,sqlite3
        with sqlite3.connect(':memory:') as db:
            db.executescript('''
                pragma user_version=1;
                create table recipes(id integer primary key,favorite integer);
                insert into recipes values(8,1);
                create table cooks(id integer);
                create table meals(id integer);
                create table shopping(id integer);
                insert into shopping values(1);
                create table ai(provider text,model text,token text,active integer);
                insert into ai values('local','old','',1);
            ''')
            accounts.migrate(db)
            accounts.migrate(db)
            self.assertEqual(db.execute('select member,recipe,heart from prefs').fetchall(),[(1,8,1)])
            self.assertEqual(db.execute('select member from shopping').fetchone()[0],1)
            self.assertEqual(db.execute('select member,model from ai').fetchone(),(1,'old'))
            self.assertEqual(db.execute('select claim from members').fetchone(),(1,))
    def test_source_data(self):
        import discover
        page='<script type="application/ld+json">'+json.dumps({'@graph':[{'@type':'Recipe','recipeIngredient':['a'],'recipeInstructions':[{'itemListElement':[{'text':'one'},{'text':'two'}]},{'text':'three'}]}]})+'</script>'
        with patch('discover.fetch',return_value=page):
            self.assertEqual(discover.read('https://thewoksoflife.com/example/')['steps'],['one','two','three'])

class ImportChecks(unittest.TestCase):
    def test_six_steps(self):
        import imports
        keys=imports.fields(['bron']*6)
        result={'phases':{'step'+str(n):{'kind':'cook','minutes':1,'steps':[str(n)]} for n in range(6,0,-1)}}
        with self.assertRaises(ValueError):imports.arrange({'phases':{'step1':result['phases']['step1']}},keys)
        imports.arrange(result,keys)
        self.assertEqual([x['steps'][0] for x in result['phases']],list('123456'))
        self.assertEqual(imports.listed_steps('## Instructions\n### Prep\n- Snijd.\n### Cook\n- Kook.\n- Serveer.'),['Snijd.','Kook.','Serveer.'])
    def test_photo_race(self):
        import server,photos
        with server.connect() as db:
            k=db.execute("insert into recipes(body) values('{}')").lastrowid
            photos.queue(db,k)
            ticket=db.execute('select ticket from lookup where recipe=?',(k,)).fetchone()[0]
            db.execute('delete from lookup where recipe=?',(k,))
            db.execute("insert into covers values(?,?)",(k,b'upload'))
            photos.finish(db,k,ticket,(b'web','source'))
            self.assertEqual(db.execute('select photo from covers where recipe=?',(k,)).fetchone()[0],b'upload')
            db.execute('delete from recipes where id=?',(k,))
    def test_photo_sources(self):
        import discover
        self.assertEqual(discover.photo_type(b'RIFFxxxxWEBP'),'image/webp')
        self.assertIsNone(discover.photo_type(b'<svg>'))
        with patch('discover.fetch',return_value='<script type="application/ld+json">{"@type":"Recipe","image":"https://other.example/unsafe.jpg"}</script>'),patch('urllib.request.build_opener') as network:
            self.assertIsNone(discover.publisher_photo('https://thewoksoflife.com/recipe/'))
            network.assert_not_called()
class OneTimeAdvice(unittest.TestCase):
    def test_scoped_read_only_advice(self):
        client=app.test_client()
        sign_up(client)
        state=lambda:client.get('/api/state').json
        before=state()
        r=next(r for r in before['recipes'] if r['ingredients'][0]['qty'])
        data=dict(id=r['id'],version=r['version'],servings=2*r['servings'],question='Kan ik dit minder pittig maken?')
        def ask(**updates):
            return client.post('/api/advice',json=dict(data,**updates),headers={'X-Sumak':'1'})
        answer=dict(suggestions=[dict(title='Minder pittig',advice='Halveer de chili.',effect='Milder')])
        with patch('server.generate',return_value=answer) as ai:
            self.assertEqual(ask(servings=0).status_code,400)
            self.assertEqual(ask(question='').status_code,400)
            self.assertEqual(ask(version=0).status_code,409)
            ai.assert_not_called()
            self.assertEqual(ask().json,answer)
            sent=json.loads(ai.call_args.args[1])
            self.assertEqual(sent['recipe']['ingredients'][0]['qty'],2*r['ingredients'][0]['qty'])
            self.assertEqual(sent['question'],data['question'])
            self.assertNotIn('cooks',sent['recipe'])
            ai.return_value={'suggestions':[]}
            self.assertEqual(ask().status_code,400)
        self.assertEqual(state(),before)

class RiceCooker(unittest.TestCase):
    def dish(self,name='witte rijst'):
        return dict(title='Curry',servings=2,ingredients=[dict(name=name,unit='g',qty=150),dict(name='water voor rijst',unit='ml',qty=300),dict(name='tofu',qty=200,unit='g')],
            phases=[dict(kind='cook',minutes=15,steps=['Breng de rijst aan de kook in het water en laat 15 minuten zachtjes koken.']),
                    dict(kind='cook',minutes=20,steps=['Bak de tofu.']),dict(kind='finish',minutes=2,steps=['Serveer met witte rijst.'])])
    def test_head_start(self):
        import rice,server
        r=self.dish('jasmijnrijst')
        rice.prepare(r)
        saved=server.recipe(r)
        self.assertEqual(saved['minutes'],52)
        self.assertEqual(saved['riceCooker']['headStart'],30)
        self.assertEqual(saved['steps'],['Bak de tofu.','Serveer met zilvervliesrijst.'])
        self.assertEqual([x['name'] for x in saved['ingredients']],[rice.NAME,'tofu'])
        self.assertEqual(server.recipe(saved),saved)
    def test_long_and_mixed(self):
        import rice,server
        r=self.dish()
        r['phases'][0]['steps']=['Kook de rijst volgens de verpakking. Snijd de paprika.']
        r['phases'][1]['minutes']=70
        r['ingredients'].append(dict(name='water voor de saus',unit='ml',qty=100))
        rice.prepare(r)
        result=server.recipe(r)
        self.assertEqual(result['minutes'],87)
        self.assertEqual(result['riceCooker']['start'],35)
        self.assertIn('Snijd de paprika.',result['steps'])
        self.assertEqual(result['ingredients'][-1]['name'],'water voor de saus')
    def test_special(self):
        import rice
        for n in ('rijstazijn','rijstwijn','rice vinegar','rice noodles','rijstolie','water voor rijst','rijstpapier'):
            self.assertFalse(rice.is_rice(n))
        for title in ('Paella','Risotto','Nasi goreng','Sushi','Pilaf'):
            r=self.dish()
            r['title']=title
            rice.prepare(r)
            self.assertNotIn('riceCooker',r)
    def test_draft_marker(self):
        import server,rice
        c=app.test_client()
        sign_up(c)
        r=self.dish()
        r['ingredients']=r['ingredients'][2:]
        r['phases'][0]['steps']=[rice.MARK]
        with patch('server.generate',return_value=r):
            saved=c.post('/api/draft',json={'text':'curry with rice'},headers={'X-Sumak':'1'}).json
        self.assertEqual(saved['riceCooker']['minutes'],50)
        self.assertEqual(saved['ingredients'][-1]['qty'],150)
        self.assertTrue(saved['ingredients'][-1]['estimate'])
        self.assertNotIn(rice.MARK,str(saved))

class ZaiProvider(unittest.TestCase):
    def setUp(self):
        self.client=app.test_client()
        sign_up(self.client)
    def post(self,data,route='settings'):
        return self.client.post('/api/'+route,json=data,headers={'X-Sumak':'1'})
    def test_defaults(self):
        import server
        with patch.dict(server.provider_tokens,{'ZAI':''}):
            profiles=self.client.get('/api/settings').json['profiles']
        self.assertEqual(profiles['local']['model'],server.model)
        self.assertEqual(profiles['ZAI']['model'],'glm-5.3')
        self.assertFalse(profiles['ZAI']['hasKey'])
    def test_zai_draft_uses_coding_plan_endpoint(self):
        self.assertEqual(self.post({'provider':'ZAI','model':'glm-5.3-flash','key':'zai-test'}).status_code,200)
        recipe=self.client.get('/api/state').json['recipes'][0]
        with patch('server.urllib.request.urlopen') as call:
            call.return_value=io.BytesIO(json.dumps({'choices':[{'message':{'content':json.dumps(recipe)}}]}).encode())
            res=self.post({'provider':'ZAI','text':'foo'},'draft')
            self.assertEqual(res.status_code,200)
            req=call.call_args.args[0]
            self.assertEqual(req.full_url,'https://api.z.ai/api/coding/paas/v4/chat/completions')
            self.assertEqual(req.get_header('Authorization'),'Bearer zai-test')
            sent=json.loads(req.data)
            self.assertEqual(sent['model'],'glm-5.3-flash')
            self.assertEqual(sent['response_format'],{'type':'json_object'})
            self.assertNotIn('temperature',sent)
    def test_models_discovery(self):
        self.post({'provider':'ZAI','model':'glm-5.3','key':'zai-test'})
        with patch('server.urllib.request.urlopen') as call:
            call.return_value=io.BytesIO(json.dumps({'data':[{'id':'glm-5.3'},{'id':'glm-5.3-flash'}]}).encode())
            res=self.client.get('/api/models?provider=ZAI')
            self.assertEqual(res.json,{'provider':'ZAI','models':['glm-5.3','glm-5.3-flash']})
            req=call.call_args.args[0]
            self.assertEqual(req.full_url,'https://api.z.ai/api/coding/paas/v4/models')
            self.assertEqual(req.get_header('Authorization'),'Bearer zai-test')
        self.assertEqual(self.client.get('/api/models?provider=Nope').status_code,400)

class NewFeatures(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        sign_up(self.client)
        self.recipe = self.client.get('/api/state').json['recipes'][0]
    def post(self, data, route):
        return self.client.post('/api/' + route, json=data, headers={'X-Sumak': '1'})

    def test_nutrition_and_dietary_in_state(self):
        state = self.client.get('/api/state').json
        self.assertIn('recent', state)
        self.assertIn('cookStates', state)
        self.assertIn('nutrition', state['recipes'][0])
        self.assertIn('dietary', state['recipes'][0])
        self.assertIsInstance(state['recipes'][0]['dietary'], dict)

    def test_nutrition_estimate_and_pantry_rank(self):
        import nutrition, pantry
        recipe = {'servings': 2, 'ingredients': [{'name': 'kipfilet', 'qty': 200, 'unit': 'g'}, {'name': 'rijst', 'qty': 200, 'unit': 'g'}, {'name': 'boter', 'qty': 10, 'unit': 'g'}]}
        estimate = nutrition.estimate(recipe)
        self.assertGreater(estimate['kcal'], 200)
        self.assertTrue(estimate['perServing'])
        ranked = pantry.rank([recipe], ['kipfilet', 'rijst'])
        self.assertEqual(ranked[0]['matched'], ['kipfilet', 'rijst'])
        self.assertEqual(ranked[0]['missing'], ['boter'])

    def test_nutrition_fallback_estimates_unlisted_ingredients(self):
        import nutrition
        # boerenkool (vegetable fallback), margarine 2 tbsp (fallback oil
        # density), mandarijn by count (piece default) — none in the table.
        recipe = {'servings': 1, 'ingredients': [
            {'name': 'kipfilet', 'qty': 200, 'unit': 'g'},
            {'name': 'boerenkool', 'qty': 200, 'unit': 'g'},
            {'name': 'margarine', 'qty': 2, 'unit': 'tbsp'},
            {'name': 'mandarijn', 'qty': 1, 'unit': ''}]}
        estimate = nutrition.estimate(recipe)
        self.assertIsNotNone(estimate)
        self.assertEqual(estimate['covered'], 1.0)
        self.assertLess(estimate['direct'], 1.0)
        self.assertIn('boerenkool', estimate['approximate'])
        self.assertIn('mandarijn', estimate['approximate'])
        self.assertEqual(estimate['unknown'], [])
        self.assertAlmostEqual(nutrition.grams_for({'name': 'mandarijn', 'qty': 2, 'unit': ''}), 120)
        self.assertAlmostEqual(nutrition.grams_for({'name': 'margarine', 'qty': 2, 'unit': 'tbsp'}), 2 * 14.79 * 0.92, places=1)

    def test_nutrition_unknown_only_for_unclassifiable(self):
        import nutrition
        recipe = {'servings': 1, 'ingredients': [
            {'name': 'kipfilet', 'qty': 200, 'unit': 'g'},
            {'name': 'onbekend ding', 'qty': 50, 'unit': 'g'}]}
        estimate = nutrition.estimate(recipe)
        self.assertIsNotNone(estimate)
        self.assertEqual(estimate['covered'], 0.8)
        self.assertEqual(estimate['unknown'], ['onbekend ding'])
        self.assertIsNone(nutrition.estimate({'servings': 1, 'ingredients': [
            {'name': 'onbekend ding', 'qty': 50, 'unit': 'g'}]}))
        self.assertIsNone(nutrition.estimate({'servings': 1, 'ingredients': [
            {'name': 'kipfilet', 'qty': None, 'unit': 'g'}]}))

    def test_nutrition_corrections_override_estimate(self):
        import nutrition
        recipe = {'servings': 1, 'ingredients': [{'name': 'kipfilet', 'qty': 200, 'unit': 'g'}]}
        baseline = nutrition.estimate(recipe)
        corrected = dict(recipe, nutrition=[{'name': 'kipfilet', 'grams': 200, 'per100': [100, 20, 0, 0, 0]}])
        data = nutrition.breakdown(corrected)
        self.assertEqual(data['rows'][0]['source'], 'override')
        self.assertEqual(data['rows'][0]['per100'], [100, 20, 0, 0, 0])
        self.assertEqual(data['rows'][0]['contribution'], [200, 40, 0, 0, 0])
        estimate = nutrition.estimate(corrected)
        self.assertEqual((estimate['kcal'], estimate['protein']), (200, 40))
        self.assertNotEqual(estimate['kcal'], baseline['kcal'])
        excluded = nutrition.breakdown(dict(recipe, ingredients=[
            {'name': 'kipfilet', 'qty': 200, 'unit': 'g'}, {'name': 'rijst', 'qty': 200, 'unit': 'g'}],
            nutrition=[{'name': 'kipfilet', 'grams': 0}]))
        self.assertEqual(excluded['rows'][0]['contribution'], [0, 0, 0, 0, 0])

    def test_nutrition_validate(self):
        import nutrition
        self.assertEqual(nutrition.validate(None), [])
        self.assertEqual(nutrition.validate([{'name': 'zout'}]), [])
        self.assertEqual(nutrition.validate([{'name': 'zout', 'grams': 0}]), [{'name': 'zout', 'grams': 0}])
        with self.assertRaises(ValueError): nutrition.validate({'name': 'zout'})
        with self.assertRaises(ValueError): nutrition.validate([{'name': 'kip', 'per100': [1, 2, 3]}])
        with self.assertRaises(ValueError): nutrition.validate([{'name': 'kip', 'grams': -1}])

    def test_nutrition_endpoint_and_change_op(self):
        recipe = self.recipe
        res = self.client.get('/api/nutrition/' + str(recipe['id']))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json['servings'], recipe['servings'])
        self.assertEqual(len(res.json['rows']), len(recipe['ingredients']))
        name = recipe['ingredients'][0]['name']
        bad = self.post({'op': 'nutrition', 'id': recipe['id'], 'version': recipe['version'] + 99,
                         'nutrition': [{'name': name, 'grams': 123}]}, 'change')
        self.assertEqual(bad.status_code, 409)
        res = self.post({'op': 'nutrition', 'id': recipe['id'], 'version': recipe['version'],
                         'nutrition': [{'name': name, 'grams': 123, 'per100': [100, 1, 2, 3, 4]},
                                       {'name': 'niet in dit recept', 'grams': 10}]}, 'change')
        self.assertEqual(res.status_code, 200)
        row = self.client.get('/api/nutrition/' + str(recipe['id'])).json['rows'][0]
        self.assertEqual((row['grams'], row['source']), (123, 'override'))
        self.assertEqual(row['per100'], [100, 1, 2, 3, 4])

    def test_nutrition_corrections_survive_recipe_save(self):
        sample = dict(title='Voedingstest', category='Dinner', servings=2,
                      ingredients=[dict(name='kaas', qty=80, unit='g', grams=None)],
                      phases=[dict(kind='cook', minutes=10, steps=['Smelt de kaas.'])], op='save')
        saved = self.post(sample, 'change').json['recipes'][0]
        saved = self.post({'op': 'nutrition', 'id': saved['id'], 'version': saved['version'],
                   'nutrition': [{'name': 'kaas', 'per100': [400, 25, 1, 33, 0]}]}, 'change').json['recipes'][0]
        saved = self.post(dict(saved, op='save', id=saved['id'], title='Voedingstest gewijzigd'), 'change').json['recipes'][0]
        row = self.client.get('/api/nutrition/' + str(saved['id'])).json['rows'][0]
        self.assertEqual((row['source'], row['per100']), ('override', [400, 25, 1, 33, 0]))

    def test_pantry_endpoint(self):
        res = self.post({'have': 'kipfilet, rijst'}, 'pantry')
        self.assertEqual(res.status_code, 200)
        self.assertIn('results', res.json)
        self.assertEqual(self.post({'have': ''}, 'pantry').status_code, 400)

    def test_export_import_roundtrip_skips_duplicates(self):
        exported = self.client.get('/api/export').json
        self.assertEqual(exported['format'], 'sumak-library')
        self.assertGreater(len(exported['recipes']), 0)
        before = self.client.get('/api/state').json['recipes'][0]
        fresh = dict(before, title='Unieke importtest ' + __import__('uuid').uuid4().hex[:8], id=None, version=None)
        res = self.post({'format': 'sumak-library', 'recipes': [fresh]}, 'import')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json['imported'], 1)
        again = self.post({'format': 'sumak-library', 'recipes': [fresh]}, 'import')
        self.assertEqual(again.json['skipped'], 1)
        self.assertEqual(again.json['imported'], 0)

    def test_share_page_is_public_and_known_token(self):
        res = self.post({'id': self.recipe['id']}, 'share')
        self.assertEqual(res.status_code, 200)
        page = self.client.get(res.json['url'])
        self.assertEqual(page.status_code, 200)
        self.assertIn(self.recipe['title'], page.get_data(as_text=True))
        self.assertEqual(self.client.get('/s/unknown-token').status_code, 404)

    def test_cook_state_roundtrip(self):
        res = self.post({'id': self.recipe['id'], 'step': 2, 'portion': 3, 'version': self.recipe['version']}, 'cook-state')
        self.assertEqual(res.status_code, 200)
        state = self.client.get('/api/state').json
        self.assertEqual(state['cookStates'][str(self.recipe['id'])], {'step': 2, 'portion': 3, 'version': self.recipe['version']})
        self.assertEqual(self.post({'id': self.recipe['id'], 'step': -1, 'portion': 3, 'version': 1}, 'cook-state').status_code, 400)

    def test_cost_endpoint_offline_is_503(self):
        import market
        with patch.object(market, 'catalog', side_effect=ValueError('offline')):
            self.assertEqual(self.post({'id': self.recipe['id']}, 'cost').status_code, 503)

    def test_cost_returns_total_and_per_serving(self):
        import market
        row = dict(shop='ah', sku='wi123/rijst', name='Rijst basmati 1 kg', size='1 kg',
                   cents=199, url='https://www.ah.nl/producten/product/wi123/rijst')
        fake = {'ah': {row['sku']: (row, market.norm(row['name']), set(market.norm(row['name']).split()))}}
        data = dict(title='Rijsttest ' + __import__('uuid').uuid4().hex[:8], category='Dinner', servings=2,
                    ingredients=[dict(name='rijst', qty=200, unit='g')],
                    phases=[dict(kind='cook', minutes=10, steps=['Kook.'])])
        saved = self.post(dict(data, op='save', id=None), 'change').json['recipes'][0]
        with patch.object(market, 'catalog', return_value=(fake, '2026-12-12', False)):
            res = self.post({'id': saved['id'], 'portion': 2}, 'cost')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json['portion'], 2)
        self.assertEqual(res.json['totalCents'], 199)
        self.assertEqual(res.json['perServingCents'], round(199 / 2))
        self.assertEqual(res.json['found'], 1)

    def test_read_url_rejects_private_and_parses_schema(self):
        import discover
        self.assertRaises(ValueError, discover._public_host, 'http://127.0.0.1/x')
        self.assertRaises(ValueError, discover._public_host, 'https://localhost/x')
        page = '<script type="application/ld+json">' + json.dumps({'@type': 'Recipe', 'name': 'Test', 'recipeYield': '2', 'recipeIngredient': ['200 g rijst'], 'recipeInstructions': [{'@type': 'HowToStep', 'text': 'Kook.'}]}) + '</script>'
        with patch.object(discover, '_public_host', return_value=None), patch.object(discover, 'fetch', return_value=page):
            data = discover.read_url('https://example.com/r')
        self.assertEqual(data['name'], 'Test')
        self.assertEqual(data['steps'], ['Kook.'])


if __name__=='__main__':unittest.main()
