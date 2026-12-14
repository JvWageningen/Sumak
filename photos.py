"""One persistent queue. An upload or deletion invalidates outstanding work."""
import json,logging,threading,uuid
import discover

lock=threading.Lock()
running=False

def migrate(db):
    db.execute('''create table if not exists lookup(
        recipe integer primary key references recipes on delete cascade,
        ticket text, page text)''')

def queue(db,key):
    db.execute('insert or replace into lookup values(?,?,null)',(key,uuid.uuid4().hex))

def finish(db,key,ticket,match):
    with db:
        row=db.execute('update lookup set ticket=null,page=? where recipe=? and ticket=?',
                       (match[1] if match else None,key,ticket))
        if row.rowcount and match:
            db.execute('insert or replace into covers values(?,?)',(key,match[0]))

def start(connect):
    global running
    with lock:
        if running:return
        running=True
        threading.Thread(target=work,args=(connect,),daemon=True).start()

def work(connect):
    global running
    db=connect()
    try:
        while True:
            with lock:
                row=db.execute('select recipe,ticket,body from lookup join recipes on id=recipe where ticket is not null limit 1').fetchone()
                if not row:
                    running=False
                    return
            key,ticket,body=row
            r=json.loads(body)
            match=None
            try:match=discover.find_photo(r['title'],r.get('source'))
            except Exception:logging.exception('Photo lookup failed for recipe %d',key)
            finish(db,key,ticket,match)
    except Exception:
        with lock:running=False
        logging.exception('Photo queue unavailable')
    finally:db.close()
