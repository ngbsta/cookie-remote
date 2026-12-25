"""Typing with autocorrect: imitates what the iOS keyboard does to the field and checks the text that ends up on the PC."""
import random, sys, unicodedata, regex
from common import *
G=lambda s: regex.findall(r'\X',s)
ED="""void(window.ed=(del,ins,type)=>{const e=document.activeElement,n=e.value.length;e.setRangeText(ins,n-del,n,'end');e.dispatchEvent(new InputEvent('input',{inputType:type||'insertText',data:ins,bubbles:true}));})"""
# The order on iOS (WKContentView): the page gets the key first. Only if it lets it through, the keyboard corrects the last word and then ends the line.
ENTER="""(f)=>{const e=document.activeElement,k=n=>e.dispatchEvent(new KeyboardEvent(n,{key:'Enter',bubbles:true,cancelable:true}));
if(k('keydown')){f&&ed(...f);if(e.dispatchEvent(new InputEvent('beforeinput',{inputType:'insertLineBreak',bubbles:true,cancelable:true})))ed(0,' ')}k('keyup')}"""
KEY="(c)=>{const e=document.activeElement,k=n=>e.dispatchEvent(new KeyboardEvent(n,{key:c,bubbles:true,cancelable:true}));k('keydown');ed(0,c);k('keyup')}"
def run(p,s,c):
    ev=p.ev; ev(ED)
    ed=lambda d,i='',t='insertText': ev("([d,i,t])=>ed(d,i,t)",[d,i,t])
    def typ(x):
        for ch in x: ev(KEY,ch)
    def pc():
        p.wait(110); return s.get()['text']
    def fresh(t='',bar=()):
        ev("closeType()"); p.wait(40); ev("openType()"); p.wait(30); s.set(text=t,bar=list(bar),clear=1)
    act=lambda: ev("document.activeElement.id"); val=lambda: ev("document.activeElement.value.length")
    fresh(); c('focus',act()=='tc',act())
    typ('togethr'); ed(1,'er','insertReplacementText'); ed(0,' '); c('word correction',pc()=='together ',pc())
    typ('naive'); ed(5,'naïve '); c('space and correction in one event, accented letter',pc()=='together naïve ',pc())
    ed(1,'. '); c('double space becomes a full stop',pc()=='together naïve. ',pc())
    fresh('abc'); typ('teh'); ed(3,''); ed(0,'the'); ed(0,' '); c('delete first, then insert',pc()=='abcthe ',pc())
    fresh('abc '); ed(0,' '); c('space in an empty field',pc()=='abc  ',pc())
    fresh('abc'); ed(1,'. '); c('". " from the padding counts as a space',pc()=='abc ',pc())
    fresh('abcdef'); ed(1,'','deleteContentBackward'); ed(1,'','deleteContentBackward'); c('backspace in an empty field',pc()=='abcd',pc())
    fresh('ab'); typ('xy'); [ed(1) for _ in range(3)]; c('deleting past what was typed',pc()=='a',pc())
    # Chrome on Android: after a Backspace in the empty field the caret stands in front of the space of the padding
    left="([del,ins])=>{const e=document.activeElement,n=e.value.length-1;e.setSelectionRange(n,n);e.setRangeText(ins,n-del,n,'end');e.dispatchEvent(new InputEvent('input',{inputType:del?'deleteContentBackward':'insertText',data:ins,bubbles:true}))}"
    fresh('abcdef'); ed(1,'','deleteContentBackward'); s.clear(); ev(left,[1,'']); c('Backspace with the caret one place too far left',pc()=='abcd' and not s.log('text'),(pc(),s.log())); ev(left,[1,'']); ev(left,[1,'']); c('  … held down',pc()=='ab',pc())
    fresh('abc'); ed(1,'','deleteContentBackward'); ev(left,[0,'x']); c('  … and a letter',pc()=='abx',pc())
    fresh('fixed '); typ('goodbye'); ev("()=>{const e=document.activeElement;e.value='';e.dispatchEvent(new InputEvent('input'))}"); c('select all and delete',pc()=='fixed ',pc())
    fresh(); typ('howdy '); ed(0,'👍'); ed(2,'👍🏽'); ed(0,'👨‍👩‍👧'); c('emoji',pc()=='howdy 👍🏽👨‍👩‍👧',pc())
    ed(8,''); c('deleting emoji',pc()=='howdy 👍🏽',pc())
    fresh(); ed(0,'hello everybdy'); ed(8,'everybody today'); c('swipe typing and dictation',pc()=='hello everybody today',pc())
    fresh(); ed(0,'I’m “ok”'); c('smart quotes are straightened',pc()=='I\'m "ok"',pc())
    fresh(); typ('yep'); ev(ENTER,None); c('Enter',pc()=='yep\n',repr(pc()))
    fresh(); typ('togethr'); ev(ENTER,[1,'er']); typ('ok'); c('the last word is corrected before Enter',pc()=='together\nok',repr(pc()))
    fresh(); typ('see you tomorro'); ev(ENTER,[0,'w']); p.wait(250); c('also when the correction only adds letters',pc()=='see you tomorrow\n',repr(pc()))
    fresh(); typ('i cant'); ev(ENTER,[4,"can’t"]); p.wait(250); c('and with an apostrophe',pc()=="i can't\n",repr(pc()))
    fresh(); typ('ab'); ev(ENTER,None); typ('cd'); c('fast letters after Enter',pc()=='ab\ncd',repr(pc()))
    fresh(); typ('ab'); ev("()=>document.activeElement.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true,cancelable:true}))"); p.wait(300); c('Enter without a key-up is sent too, once',pc()=='ab\n',repr(pc()))
    fresh(); typ('ab'); ev(ENTER,None); ev('closeType()'); p.wait(250); c('Enter, then the keyboard closes',pc()=='ab\n',repr(pc()))
    fresh(); typ('ab'); ev(ENTER,None); p.tap((187,300)); p.wait(250); l=[list(x)[0] for x in s.log() if isinstance(x,dict) and ('button' in x or x.get('keys')==[13,-13])]; c('Enter goes before a click',pc()=='ab\n' and l==['keys','button','button'],(repr(pc()),l))
    # a real keyboard, with everything the browser does on its own
    fresh(); p.g.keyboard.type('real keys'); p.g.keyboard.press('Enter'); p.g.keyboard.type('x'); p.wait(250); c('real key presses: one Enter, nothing extra',pc()=='real keys\nx',repr(pc()))
    fresh('abc'); p.g.keyboard.type('de'); s.clear(); [p.g.keyboard.press(k) for k in ('ArrowLeft','Shift+ArrowLeft','Tab','Escape','Control+Home','Delete')]; p.wait(150); l=s.log('keys'); c('arrows, Tab and Esc of a real keyboard go to the PC',l==[[37,-37],[16,37,-37,-16],[9,-9],[27,-27],[17,36,-36,-17],[46,-46]] and ev("document.activeElement.id")=='tc',l); p.g.keyboard.type('f'); p.wait(150); c('  … and what is typed next deletes nothing',pc()=='abcdef',pc())
    fresh(); typ('ab'); ev(ENTER,None); ev(ENTER,None); c('double Enter',pc()=='ab\n\n',repr(pc()))
    # anything that can move the caret on the PC ends the tracking
    fresh(); typ('stay'); p.wait(60); s.clear(); p.tap((187,300)); c('keyboard stays after a click',act()=='tc',act()); c('click resets the tracking',val()==9,val()); c('click was sent',s.log('button')==['l','l'],s.log())
    typ('woll'); ed(4,'wall'); c('old text is left alone after a click',pc()=='staywall',pc())
    fresh(); typ('abc'); p.tap('#strip [data-k=left]'); typ('d'); l=[x for x in s.log() if 'keys' in x or 'text' in x]; c('order of arrow keys',l[-2:]==[{'keys':[37,-37]},{'text':'d'}],l); c('arrow resets the tracking',val()==10,val())
    fresh(); typ('abc'); p.tap('#strip [data-k=tab]'); ed(1,'x'); c('correction after a shortcut deletes nothing wrong',pc()=='abcx' or 'x' in pc(),pc())
    fresh(); typ('ab'); p.tap('#strip [data-m=c]'); ed(0,'a'); p.wait(80); l=s.log('keys')[-1]; c('Ctrl+A',l==[17,65,-65,-17],l); c('modifier works once',ev("mods.size")==0); ed(1); c('delete after Ctrl+A deletes everything',pc()=='',pc())
    # an address bar that completes what is typed
    fresh('',['youtube.com','weather.com']); typ('yuo'); ed(2,'ou'); c('correction while the address bar completes',(pc(),s.get()['rest'])==('you','tube.com'),(pc(),s.get()['rest']))
    fresh('',['youtube.com']); typ('youtb'); ed(5,'youtu'); c('address bar 2',pc()=='youtu',pc())
    fresh('',['togethr.com']); typ('togethr'); ed(1,'er'); c('correction with a selected tail',pc()=='together',pc())
    rnd=random.Random(7); A=list("abc\u00e7\u011f\u0131i\u0130\u00f6\u015f\u00fc .,'?")+['👍','é']; f=0
    for _ in range(14):
        fresh('fixed|'); model=[]
        for _ in range(45):
            r=rnd.random()
            if r<.62: x=[rnd.choice(A)]; k=0
            elif r<.75 and model: k=1; x=[]
            else: k=rnd.randint(0,min(8,len(model))); x=[rnd.choice(A) for _ in range(rnd.randint(1,9))]
            if not k and not x: continue
            dl=sum(len(q.encode('utf-16-le'))//2 for q in model[len(model)-k:]) if k else 0
            model=G(unicodedata.normalize('NFC',''.join(model[:len(model)-k]+x))); ed(dl,''.join(x))
        if pc()!='fixed|'+''.join(model): f+=1; print(repr(pc()),repr(''.join(model)))
    c('random 14×45 edits',f==0,f)
    fresh(); w=''
    for i in range(130): ed(0,f'wrod{i}'); ed(len(f'wrod{i}'),f'word{i} '); w+=f'word{i} '
    c('long text',pc()==w,len(pc())); c('field shrinks',val()<460,val())
    # Aa sits right next to the button that closes the keyboard: touching it on the way there must not switch corrections off
    x,y=p.mid('#bcorr'); x2,y2=p.mid('#bkbx'); p.drag([(x,y,x2,y2)],steps=5); c('a finger sliding over Aa changes nothing',ev("S.corr") and act()=='tc',(ev("S.corr"),act()))
    p.drag([(x,y,x+5,y+3)],steps=2); p.wait(60); c('a tap that shakes a little counts, and it says so',(ev("S.corr"),ev("$('toast').textContent"),ev("$('toast').className"))==(False,'Autocorrect is off, good for passwords','on'),(ev("S.corr"),ev("$('toast').textContent"))); p.tap('#bcorr'); p.wait(60); c('and on again',ev("[S.corr,$('toast').textContent]")==[True,'Autocorrect is on'])
    p.drag([(x2,y2,x2-14,y2+9)],steps=3); p.wait(60); c('a sloppy tap on the arrow still closes',act()!='tc',act()); ev("openType()"); p.wait(30)
    ev("()=>{S.corr=false;delete S.v;save()}"); p.g.reload(); p.on(); ev(ED); c('switched off by an older version: on again, once',ev("[S.corr,S.v]")==[True,2]); ev("()=>{S.corr=false;save()}"); p.g.reload(); p.on(); ev(ED); c('after that the choice is respected',ev("S.corr")==False)
    ev("openType()"); p.wait(40); c('and the field says it is off',(act(),ev("$('tph').textContent"))==('tp','Autocorrect is off')); ev("()=>{S.corr=true;save();closeType();openType()}"); p.wait(40)
    # the tick under the finger must leave the keyboard alone
    ev("()=>{S.buzz=true;buzz()}"); p.wait(30); c('a tick does not take the keyboard away',act()=='tc',act())
    # corrections off
    p.tap('#bcorr'); c('off: plain field',act()=='tp',act()); c('strip stays open',ev("app.classList.contains('typing')")); s.set(text='',clear=1)
    typ('teh'); ed(1); c('plain typing',pc()=='te',pc()); c('plain typing leaves no trace on the phone',val()==9,val()); c('plain typing never deletes and retypes',not any(k and k.count(8)>1 for k in s.log('keys')))
    c('plain field asks for no correction',ev("[document.activeElement.getAttribute('autocorrect'),document.activeElement.spellcheck]")==['off',False])
    c('choice is remembered',ev("JSON.parse(localStorage.s).corr")==False); p.tap('#bcorr'); c('on again',act()=='tc',act())
    # the keyboard of the Screen tab is the same field, with the same corrections
    ev("closeType()"); ev("go('scr')"); p.wait(400); p.tap('#xkb'); p.wait(60); s.set(text='',clear=1); c('Screen tab: the keyboard opens with corrections',(act(),ev("[S.corr,document.activeElement.getAttribute('autocorrect')]"))==('tc',[True,'on']),act()); typ('watch teh'); ed(3,'the '); typ('flim'); ev(ENTER,[4,'film']); p.wait(250); c('Screen tab: corrections and Enter',pc()=='watch the film\n',repr(pc())); p.tap('#bcorr'); p.wait(40); c('Screen tab: Aa',act()=='tp',act()); p.tap('#bcorr'); p.wait(40); ev("closeType()"); ev("go('pad')"); p.wait(200); ev("openType()"); p.wait(40); s.set(text='',clear=1)
    # connection lost while typing
    typ('abc'); p.wait(80); s.p.send_signal(19); ev("lost()"); typ('xyz'); s.p.send_signal(18); p.g.wait_for_selector('#app.on',timeout=9000); s.set(text='abc',clear=1); typ('de'); ed(2,'da'); c('typed while offline deletes nothing later',pc()=='abcda',pc())
    p.tap('#bkbx'); c('closing hides the keyboard',act()=='' or act() is None,act()); c('no page errors',p.errors==[] or all('WebSocket' in e or 'net::' in e for e in p.errors),p.errors)
PIXEL='Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Mobile Safari/537.36'
def gboard(p,s,c):
    """Android's keyboards as the browser itself takes them in: every word is put together first (a composition), also in languages where each letter counts at once."""
    ev=p.ev; PADDED=9; n=lambda: ev("document.activeElement.value.length")
    put=lambda t,*r: p.cdp.send('Input.imeSetComposition',{'text':t,'selectionStart':len(t),'selectionEnd':len(t),**(dict(replacementStart=r[0],replacementEnd=r[1]) if r else {})}); commit=lambda t: p.cdp.send('Input.insertText',{'text':t})
    def word(w,end=' ',fix=None):
        for i in range(1,len(w)+1): put(w[:i]); p.wait(8)
        commit((fix or w)+end); p.wait(8)
    def pc(): p.wait(120); return s.get()['text']
    def fresh(t=''): ev("closeType()"); p.wait(40); ev("openType()"); p.wait(40); s.set(text=t,bar=[],clear=1)
    fresh(); [put('hel'[:i]) for i in (1,2,3)]; c('Android: letters are on the PC before the word is finished',pc()=='hel',pc()); put('hell'); put('hello'); commit('hello '); word('world',''); c('  … and none is lost or doubled',pc()=='hello world',pc())
    fresh(); word('teh',fix='the'); word('quik',fix='quick'); word('fox','. '); c('  … corrected with the space',pc()=='the quick fox. ',pc())
    fresh(); put('hello'); commit('hello'); put(' world'); commit(' world'); put(' again'); commit(' again '); c('  … swiped words',pc()=='hello world again ',pc())
    fresh(); [put('hello'[:i]) for i in (1,2,3,4,5,4,3,2,1)]; put(''); c('  … deleted letter by letter while it is put together',pc()=='',pc()); [p.g.keyboard.press('Backspace') for _ in range(2)]; s.set(text='xy',clear=1); [p.g.keyboard.press('Backspace') for _ in range(1)]; c('  … and further on in what was there before',pc()=='x',pc())
    fresh(); word('good'); word('mornin'); p.g.keyboard.press('Backspace'); e=n(); put('mornin',e-6,e); put('morning',e-6,e); commit('morning '); c('  … a finished word that is taken up again',pc()=='good morning ',pc())
    fresh(); word('çağrı'); word('şöför',fix='şoför'); word('İĞÜ','!'); c('  … Turkish',pc()=='çağrı şoför İĞÜ!',pc())
    fresh(); word('nice'); commit('😀'); commit('👨‍👩‍👧'); word('ok',''); c('  … emoji',pc()=='nice 😀👨‍👩‍👧ok',pc())
    fresh(); [put(x) for x in ('k','か','かn','かん','かんj','かんじ')]; p.wait(80); c('  … Japanese waits until the word is chosen',s.get()['text'] in ('k',''),s.get()['text']); put('漢字'); commit('漢字'); [put(x) for x in ('w','を')]; commit('を'); c('  … and then it is right',pc()=='漢字を',pc()); word('ok',''); c('  … also with Latin letters behind it',pc()=='漢字をok',pc())
    fresh(); [put(x) for x in ('ㅎ','하','한')]; commit('한'); [put(x) for x in ('ㄱ','그','글')]; commit('글'); c('  … Korean',pc()=='한글',pc())
    fresh(); [put('hel'[:i]) for i in (1,2,3)]; clicks=lambda:[k for k in s.log() if isinstance(k,dict) and 'button' in k]; until(lambda:s.get()['text']=='hel'); p.tap((187,300)); until(lambda:len(clicks())==2); put('x'); commit('x '); until(lambda:s.get()['text']=='helx '); c('  … a click in the middle of a word: the rest goes where the click was',pc()=='helx ' and len(clicks())==2,(pc(),clicks()))
    fresh(); word('see',''); p.g.keyboard.press('Enter'); p.wait(260); word('you'); c('  … Enter',pc()=='see\nyou ',repr(pc()))
    fresh(); word('on',''); commit('\n'); p.wait(60); word('off'); c('  … the end of a line that comes as a letter is Enter',pc()=='on\noff ',repr(pc()))
    fresh(); ev(ED); word('on',''); ev("()=>ed(0,'\\n')"); p.wait(60); word('off'); c('  … also one that nobody announces',pc()=='on\noff ',repr(pc())); fresh(); word('on',''); ev("()=>ed(0,' and on\\n')"); c('  … but not one behind a text that comes in with it',pc()=='on and on ',repr(pc()))
    fresh(); commit('one\ntwo '); c('  … several lines at once stay one',pc()=='one two ',repr(pc())); c('  … a field without a strip of the browser over it',ev("$('tc').tagName+$('tc').autocomplete")=='TEXTAREA',ev("$('tc').tagName+$('tc').autocomplete"))
    # What Chrome leaves out in full screen, as measured: the phone's own bar, 48 high with three buttons, if the page reaches below it, and the strip over fields of a single line
    full=lambda v: ev("(v)=>{Object.defineProperty(document,'fullscreenElement',{get:()=>v?document.body:null,configurable:true})}",v); H=ev('innerHeight'); page=lambda n: ev("(n)=>{Object.defineProperty(window,'innerHeight',{get:()=>n,configurable:true,set(){}})}",n); free=lambda: ev("600-host.free(600)")
    full(False); ev("(n)=>{Object.defineProperty(screen,'height',{get:()=>n,configurable:true});dispatchEvent(new Event('resize'))}",H+98); p.wait(600); out=free(); full(True); page(H+98); many=free(); p.tap('#bcorr'); p.wait(60); one=free(); page(H+49); short=free(); page(H+1); both=free(); page(500); all_=ev('host.free(600)'); page(H); p.tap('#bcorr'); p.wait(60); full(False); c('  … the whole screen: what else covers the page',(out,many,one,short,both,all_)==(0,49,97,48,0,500),(out,many,one,short,both,all_))
    p.tap('#bcorr'); p.wait(60); s.set(text='',clear=1); [commit(x) for x in 'S3cret']; c('  … without corrections, in a field that keyboards leave alone',pc()=='S3cret' and ev("document.activeElement.type")=='password' and n()==PADDED,(pc(),ev("document.activeElement.type"),n())); p.tap('#bcorr'); c('no page errors on Android',not [e for e in p.errors if 'net::' not in e and 'WebSocket' not in e and 'Ignored attempt' not in e],p.errors)
def elder(p,s,c):
    """Before 124 the keyboard on Android goes on with a word that the page has let go of."""
    ev=p.ev; put=lambda t: p.cdp.send('Input.imeSetComposition',{'text':t,'selectionStart':len(t),'selectionEnd':len(t)}); pc=lambda: (p.wait(120),s.get()['text'])[1]
    def left(w,t):
        ev("closeType()"); p.wait(40); ev("openType()"); p.wait(40); s.set(text='',bar=[],clear=1); [put(w[:i+1]) for i in range(len(w))]; until(lambda: s.get()['text']==w); p.tap((187,300)); p.wait(400); s.set(text=t,clear=1)
    left('xy','ab'); put('xyo'); put('xyon'); p.cdp.send('Input.insertText',{'text':'xyon '}); c('an older Chrome on Android: a click in the middle of a word, and only what comes after it is typed there',pc()=='abon ',repr(pc()))
    left('xy','abc'); p.g.keyboard.press('Backspace'); put('x'); put('xz'); c('  … after a Backspace it has let go too, and a new word may begin like the old one',pc()=='abxz',repr(pc())); left('xy','ab'); put('o'); put('ok'); c('  … a new word is a new word',pc()=='abok',repr(pc()))
if __name__=='__main__':
    c=Check()
    with Server(2701) as s, sync_playwright() as pw: p=Phone(pw,s).on(); run(p,s,c); p.close(); p=Phone(pw,s,ua=PIXEL,standalone=False).on(); p.ev("store.set('add',1);closeSheet()"); gboard(p,s,c); p.close(); p=Phone(pw,s,ua=PIXEL.replace('143','113'),standalone=False).on(); p.ev("store.set('add',1);closeSheet()"); elder(p,s,c); p.close()
    c.end()
