"""From a version that was called Cookie Remote to this one: the settings, the phones and the icons on their home screens."""
from common import *
from client import Ws
c=Check(); KEY='abcdefghijkmnpqrstuvwxyz23'
def before(**k):
    """The folder an older version leaves behind, and the one of the new version next to it."""
    d=tempfile.mkdtemp(prefix='cookimote-t-'); old=os.path.join(d,'Cookie Remote'); new=os.path.join(d,'Cookimote'); os.makedirs(old)
    open(os.path.join(old,'settings.json'),'w').write(json.dumps({'key':KEY,'lang':'cs','skin':'oven','favs':[{'name':'M\u00fczik \u97f3\u697d','icon':'','url':'example.org'}],'tray_note':True,'paired':True,'version':'1',**k})); return d,old,new
def kept(d):
    try: return json.load(open(os.path.join(d,'settings.json')))
    except FileNotFoundError: return None
def knows(s):
    try: w=Ws('127.0.0.1',s.port,KEY); w.close(); return True
    except (EOFError,AssertionError): return False
with sync_playwright() as pw:
    d,old,new=before(); text=open(old+'/settings.json').read()
    with Server(2920,env={'COOKIMOTE_OLD':old},home=new) as s:
        j=kept(new); c('everything comes along',j['lang']=='cs' and j['skin']=='oven' and j['favs'][0]['name']=='M\u00fczik \u97f3\u697d',j); c('the old folder stays as it was',open(old+'/settings.json').read()==text); c('an old phone gets in',knows(s))
        p=Phone(pw,s,url=s.base+'/#k='+KEY).on(); c('and its page works',p.ev("document.title")=='Cookimote' and not [e for e in p.errors if 'net::' not in e],p.errors); c('the old name is nowhere on it','Cookie Remote' not in p.ev("document.body.innerText+document.title")); p.close()
        c('it says that it took them over',s.until(lambda st:any(e['id']=='moved' for e in st.get('log',[]))),s.state.get('log',[])[-3:])
        json.dump({**kept(new),'lang':'de'},open(new+'/settings.json','w'))
    d2=new; shutil.copytree(old,d+'/again/Cookie Remote'); os.makedirs(d2,exist_ok=True)
    # the setup has left its language in the new folder; none was chosen before
    d,old,new=before(lang=''); os.makedirs(new); open(new+'/settings.json','w').write('{"lang":"pl"}')
    with Server(2921,env={'COOKIMOTE_OLD':old},home=new) as s: j=kept(new); c('a file with only the language of the setup is no reason to forget the rest',j['lang']=='pl' and j['skin']=='oven' and knows(s),j)
    # they are there, but cannot be read: a folder stands in for a file that somebody holds on to
    d,old,new=before(); os.rename(old+'/settings.json',old+'/held'); os.makedirs(old+'/settings.json/x')
    with Server(2922,env={'COOKIMOTE_OLD':old},home=new) as s:
        c('old settings that cannot be read: nothing is made up',kept(new) is None and not knows(s),kept(new)); c('and it says so',s.until(lambda st:any(e['id']=='late' for e in st.get('log',[]))),s.state.get('log',[])[:2])
        shutil.rmtree(old+'/settings.json'); os.rename(old+'/held',old+'/settings.json'); s.win.send('{"t":"lang","v":"fr"}'); time.sleep(.6); c('as soon as they can be read, they are there',knows(s) and kept(new)['skin']=='oven',kept(new))
    # the new folder cannot be written, as on a full disk
    d,old,new=before(); open(new,'w').write('in the way')
    with Server(2923,env={'COOKIMOTE_OLD':old},home=new) as s: c('nowhere to put them: the old ones are safe',kept(old)['key']==KEY and open(new).read()=='in the way')
    os.remove(new)
    with Server(2923,env={'COOKIMOTE_OLD':old},home=new) as s: c('the next start does it again',knows(s) and kept(new)['skin']=='oven')
c.end()
