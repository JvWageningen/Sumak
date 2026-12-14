"""Household accounts and migration of the original single-user library."""
import hashlib, secrets, time, os, re
from flask import request, g, jsonify, abort
from werkzeug.security import generate_password_hash, check_password_hash

def migrate(db):
    if db.execute("select 1 from sqlite_master where name='members'").fetchone():return
    db.execute('begin immediate')
    db.execute('create table members(id integer primary key autoincrement,name text, handle text unique, password text, claim integer default 0, failures integer default 0, retry integer default 0)')
    db.execute('create table households(id integer primary key autoincrement,name text,owner integer unique references members,code text unique)')
    db.execute('alter table members add column house integer references households on delete set null')
    db.execute('create table sessions(token text primary key,member integer references members,expires integer)')
    db.execute('create table prefs(member integer references members, recipe integer references recipes on delete cascade, heart integer default 0, portions integer,primary key(member,recipe))')
    db.execute('alter table recipes add column owner integer references members')
    db.execute('alter table recipes add column creator integer references members')
    db.execute('alter table recipes add column parent integer references recipes on delete set null')
    # Preserve the old account only on an existing installation.
    if db.execute('pragma user_version').fetchone()[0]:
        name=os.getenv('SUMAK_OWNER','Owner')
        db.execute('insert into members(id,name,handle,password) values(1,?,?,?)',(name,name.casefold(),generate_password_hash(secrets.token_urlsafe(32))))
        db.execute('insert into prefs(member,recipe,heart) select 1,id,1 from recipes where favorite=1')
        db.execute('update recipes set creator=1')
        db.execute('update members set claim=1')
    for table in ('shopping','meals','cooks'):
        db.execute(f'alter table {table} add column member integer not null default 1')
    db.execute('alter table ai rename to legacy_ai')
    db.execute('create table ai(provider text, model text, token text, active integer,member integer,primary key(member,provider))')
    db.execute('insert into ai select *,1 from legacy_ai')
    db.execute('drop table legacy_ai')
    db.commit()

def digest():
    return hashlib.sha256(request.cookies.get('sumak','').encode()).hexdigest()

def identify():
    row=g.db.execute('select m.id,name,password from members m join sessions s on m.id=s.member where token=? and expires>?',(digest(),time.time())).fetchone()
    g.uid=row['id'] if row else None
    g.user=dict(id=g.uid,name=row['name'],protected=bool(row['password'])) if row else None
    if request.path=='/api/account':return
    if not row:return {'error':'Meld je aan bij Sumak.'},401
    expected=request.headers.get('X-Profile')
    if expected and expected!=str(g.uid):return {'error':'Ander profiel actief. Vernieuw de pagina.'},401

def name_of(s):
    name=' '.join(s.split())
    if not re.fullmatch(r"[\w .’'-]{1,32}",name):raise ValueError('Gebruik 1 tot 32 letters, cijfers, spaties of naamtekens.')
    return name

def password_of(p):
    if not isinstance(p,str) or len(p)>256:raise ValueError('Kies een korter wachtwoord.')
    return generate_password_hash(p) if p else ''

def account():
    db=g.db
    if request.method=='GET':
        return dict(user=g.user,members=[dict(id=r[0],name=r[1],protected=bool(r[2]),claim=bool(r[3])) for r in db.execute('select id,name,length(password),claim from members order by handle')])
    p=request.json
    op=p['op']
    password=p.get('password','')
    if not isinstance(password,str) or len(password)>256:abort(400)
    now=int(time.time())
    with db:
        db.execute('begin immediate')
        db.execute('delete from sessions where expires<=?',(now,))
        if op=='logout':
            db.execute('delete from sessions where token=?',(digest(),))
            res=jsonify(ok=True)
            res.delete_cookie('sumak')
            return res
        if op in ('register','update'):
            name=name_of(p['name'])
            if db.execute('select 1 from members where handle=? and id!=?',(name.casefold(),g.uid if op=='update' else -1)).fetchone():
                raise ValueError('Deze naam is al in gebruik.')
        if op=='register':
            uid=db.execute('insert into members(name,handle,password) values(?,?,?)',(name,name.casefold(),password_of(password))).lastrowid
            if uid==1:db.execute('update recipes set creator=1 where creator is null')
        elif op in ('login','update'):
            uid=g.uid if op=='update' else int(p['id'])
            row=db.execute('select * from members where id=?',(uid,)).fetchone()
            if not row:abort(401)
            if row['retry']>now:return {'error':'Wacht even voor de volgende poging.'},429
            if row['password'] and not check_password_hash(row['password'],password):
                db.execute('update members set failures=failures+1,retry=? where id=?',(now+min(60,2**min(6,row['failures'])) if row['failures']>=4 else 0,uid))
                return {'error':'Onjuist wachtwoord.'},403
            db.execute('update members set failures=0,retry=0 where id=?',(uid,))
            if row['claim']:
                if 'new' not in p:raise ValueError('Kies een nieuw wachtwoord of laat het veld leeg.')
                db.execute('update members set password=?,claim=0 where id=?',(password_of(p['new']),uid))
            elif op=='update':
                new=password_of(p['new']) if 'new' in p else row['password']
                db.execute('update members set name=?,handle=?,password=? where id=?',(name,name.casefold(),new,uid))
                db.execute('delete from sessions where member=?',(uid,))
        else:abort(400)
        secret=secrets.token_urlsafe(32)
        db.execute('delete from sessions where token=?',(digest(),))
        db.execute('insert into sessions values(?,?,?)',(hashlib.sha256(secret.encode()).hexdigest(),uid,now+2592000))
    res=jsonify(ok=True)
    res.set_cookie('sumak',secret,httponly=True,samesite='Lax',secure=request.is_secure or request.host.split(':')[0].endswith('.ts.net') or request.headers.get('X-Forwarded-Proto')=='https',max_age=2592000)
    return res

def visible(key):
    row=g.db.execute('select * from recipes where id=? and (owner is null or owner=?)',(key,g.uid)).fetchone()
    if not row:abort(404)
    return row

def bootstrap():
    # Executed locally by the NAS operator, never exposed by the web service.
    import server
    with server.connect() as db:
        if not db.execute('select 1 from members where id=1 and claim=1').fetchone():raise ValueError('Geen openstaande activatie')
        code=secrets.token_urlsafe(12)
        db.execute('update members set password=?,failures=0,retry=0 where id=1',(generate_password_hash(code),))
        db.execute('delete from sessions where member=1')
        print(code)

def household():
    db=g.db
    group=db.execute('select h.* from households h join members m on m.house=h.id where m.id=?',(g.uid,)).fetchone()
    if not group:return None
    owner=group['owner']==g.uid
    members=[dict(r) for r in db.execute('select id,name from members where house=? order by handle',(group['id'],))]
    return dict(name=group['name'],owner=owner,code=group['code'] if owner else None,members=members)

def update_house(p):
    db=g.db
    group=household()
    op=p['action']
    code=secrets.token_hex(8)
    if op in ('create','join'):
        if group:raise ValueError('Verlaat eerst je huidige huishouden.')
        if op=='create':
            key=db.execute('insert into households(name,owner,code) values(?,?,?)',(name_of(p['name']),g.uid,code)).lastrowid
        else:
            row=db.execute('select id from households where code=?',(p['code'].strip().lower(),)).fetchone()
            if not row:raise ValueError('Deze uitnodigingscode is niet geldig.')
            key=row[0]
            db.execute('update households set code=? where id=?',(code,key))
        db.execute('update members set house=? where id=?',(key,g.uid))
    elif group and op=='leave' and not group['owner']:
        db.execute('update members set house=null where id=?',(g.uid,))
    elif group and group['owner']:
        if op=='disband':
            db.execute('delete from households where owner=?',(g.uid,))
        elif op in ('remove','rotate'):
            if op=='remove':
                db.execute('update members set house=null where id=? and id!=? and house=(select id from households where owner=?)',(p['member'],g.uid,g.uid))
            db.execute('update households set code=? where owner=?',(code,g.uid))
        else:abort(400)
    else:abort(403)

def history():
    rows=g.db.execute("""select c.id,c.recipe,c.day,c.member,m.name as cook,
        case when c.member=? then c.note else '' end as note from cooks c
        join members m on m.id=c.member join recipes r on r.id=c.recipe
        where c.member=? or (r.owner is null and m.house=(select house from members where id=?))
        order by c.day desc,c.id desc""",(g.uid,g.uid,g.uid))
    return [dict(r) for r in rows]
