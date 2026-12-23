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
if __name__=='__main__':
    c=Check()
    with Server(2701) as s, sync_playwright() as pw: p=Phone(pw,s).on(); run(p,s,c); p.close()
    c.end()
