'use client';
import {useEffect,useRef,useState} from 'react';
import {api,type Test} from '../../lib/api';
import MongolianKeyboard from '../../components/MongolianKeyboard';
import {physicalEdit,type KeyboardLayout} from '../../lib/keyboard';
type Drop={id:number;word:string;x:number;born:number;duration:number};
export default function Rain(){
 const [language,setLanguage]=useState('mn-Cyrl'),[phase,setPhase]=useState<'ready'|'playing'|'over'>('ready'),[drops,setDrops]=useState<Drop[]>([]),[input,setInput]=useState(''),[score,setScore]=useState(0),[lives,setLives]=useState(3),[error,setError]=useState(''),[loading,setLoading]=useState(false);
 const [keyboardLayout,setKeyboardLayout]=useState<KeyboardLayout>('standard');
 const [siteKeyboard,setSiteKeyboard]=useState(true);
 const isMongolian=language==='mn-Mong';
 const dropsRef=useRef<Drop[]>([]),pool=useRef<string[]>([]),next=useRef(0),last=useRef(0),startedAt=useRef(0),inputRef=useRef<HTMLInputElement>(null);
 async function start(){if(loading)return;setLoading(true);setError('');try{const t=await api<Test>('/tests',{language,mode:'words',category:'words',amount:100,demo:false});pool.current=t.text.split(' ');next.current=0;last.current=0;startedAt.current=Date.now();dropsRef.current=[];setDrops([]);setInput('');setScore(0);setLives(3);setPhase('playing');}catch(e){setError((e as Error).message);}finally{setLoading(false);}}
 useEffect(()=>{if(phase!=='playing')return;inputRef.current?.focus();const timer=window.setInterval(()=>{const now=Date.now();if(now-last.current>2100){last.current=now;const n=next.current++;const word=pool.current[n%pool.current.length];const duration=Math.max(5000,11000-(now-startedAt.current)/30);dropsRef.current=[...dropsRef.current,{id:n,word,x:20+(n*23)%61,born:now,duration}];}const expired=dropsRef.current.filter(x=>now-x.born>=x.duration).length;if(expired)setLives(l=>Math.max(0,l-expired));dropsRef.current=dropsRef.current.filter(x=>now-x.born<x.duration);setDrops(dropsRef.current);},100);return()=>clearInterval(timer);},[phase]);
 useEffect(()=>{if(phase==='playing'&&lives===0)setPhase('over');},[lives,phase]);
 function submitWord(){
  if(phase!=='playing')return;
  const match=dropsRef.current.filter(d=>d.word===input.trim())
   .sort((a,b)=>(a.born+a.duration)-(b.born+b.duration))[0];
  if(!match)return;
  dropsRef.current=dropsRef.current.filter(d=>d.id!==match.id);
  setDrops(dropsRef.current);
  setScore(s=>s+1);
  setInput('');
  inputRef.current?.focus();
 }
 function applyEdit(field:HTMLInputElement,text:string,caret:number){
  setInput(text);
  requestAnimationFrame(()=>{
   field.focus();
   field.setSelectionRange(caret,caret);
  });
 }
 function insertAtCursor(value:string,backspace=false){
  const field=inputRef.current;
  if(!field)return;
  let start=field.selectionStart??field.value.length;
  const end=field.selectionEnd??start;
  if(backspace&&start===end)start-=Array.from(field.value.slice(0,start)).at(-1)?.length||0;
  applyEdit(field,field.value.slice(0,start)+value+field.value.slice(end),start+value.length);
 }
 function handleKey(e:React.KeyboardEvent<HTMLInputElement>){
  if(!isMongolian||!siteKeyboard)return;
  const field=e.currentTarget;
  const edit=physicalEdit(e.nativeEvent,field.value,field.selectionStart??0,field.selectionEnd??0,keyboardLayout);
  if(edit){
   e.preventDefault();
   applyEdit(field,edit.text,edit.caret);
  }
 }
 const nextWord=drops.find(drop=>drop.word.startsWith(input));
 const expected=nextWord?Array.from(nextWord.word.slice(input.length))[0]||'':'';
 return <main className="rain-page">
  <div className="rain-heading"><div><div className="eyebrow">БИЧИХ ЧАДВАРАА СОРЬ</div><h1>Үгэн бороо <span>☂</span></h1><p>Үг бүрийг газарт хүрэхээс нь өмнө бариарай.</p></div><a href="/" className="rain-back">← Дасгал руу буцах</a></div>
  <section className="rain-game" aria-label="Үгэн бороо тоглоом">
   <div className="rain-toolbar"><div className="rain-stat"><span>ЦУГЛУУЛСАН</span><strong>{score}<small> үг</small></strong></div><div className="rain-stat rain-lives"><span>ҮЛДСЭН АМЬ</span><strong aria-label={`${lives} амь`}>{[0,1,2].map(i=><span key={i} aria-hidden="true" className={i<lives?'life-on':'life-off'}>♥</span>)}</strong></div><div className="rain-toolbar-note"><span className="rain-status-dot"/> {phase==='playing'?'Тоглож байна':phase==='over'?'Тоглоом дууссан':'Тоглоход бэлэн'}</div></div>
   {error&&<p role="alert" className="error-message rain-error">{error}</p>}
   <div className="rain-field rain-sky" aria-label="Унаж буй үгс"><div className="rain-sky-lines" aria-hidden="true"/><div className="rain-horizon" aria-hidden="true"><span>✦</span><span>✳</span><span>✦</span></div>
    {phase==='playing'&&drops.map(d=><span key={d.id} className={isMongolian?'rain-drop rain-script-drop':'rain-drop'} style={{left:`${d.x}%`,animationDuration:`${d.duration}ms`}}><span aria-hidden="true" className="drop-icon">✦</span><span lang={language}>{d.word}</span></span>)}
    {phase!=='playing'&&<div className="rain-overlay"><div className="rain-illustration" aria-hidden="true"><span>☁</span><i>✦</i><b>﹏</b></div><div className="rain-overlay-kicker">{phase==='ready'?'ЖИЖИГ ДАСГАЛ, ИХ АХИЦ':'САЙН ТОГЛОЛОО'}</div><h2>{phase==='ready'?'Бороонд бэлэн үү?':`${score} үг барилаа!`}</h2><p>{phase==='ready'?'Унаж буй үгийг бичээд Enter дараарай. Гурван үг алдвал тоглоом дуусна.':'Дахин тоглож, өөрийн амжилтыг ахиулаарай.'}</p><div className="rain-start-controls"><label htmlFor="rain-language">Хэл</label><select id="rain-language" disabled={loading} value={language} onChange={e=>setLanguage(e.target.value)}><option value="mn-Cyrl">Монгол кирилл</option><option value="mn-Mong">Монгол бичиг</option><option value="en">English</option></select><button className="rain-start" disabled={loading} onClick={start}>{loading?'Уншиж байна…':phase==='over'?'Дахин тоглох':'Тоглож эхлэх'} <span>↗</span></button></div></div>}
   </div>
   <form className="rain-form" onSubmit={e=>{e.preventDefault();submitWord();}}><div className="rain-form-heading"><label htmlFor="rain-input">ҮГЭЭ ЭНД БИЧЭЭРЭЙ</label><span>Үгээ бичээд Enter дарна</span></div><div className={isMongolian?'rain-input-wrap rain-script-input':'rain-input-wrap'}><span aria-hidden="true" className="rain-input-symbol">⌨</span><input ref={inputRef} id="rain-input" lang={language} onKeyDown={handleKey} value={input} onChange={e=>setInput(e.target.value)} disabled={phase!=='playing'} placeholder={isMongolian?undefined:phase==='playing'?'Энд бичиж эхлээрэй…':'Тоглоом эхлэхэд бичээрэй…'} autoComplete="off" spellCheck={false}/><button disabled={phase!=='playing'}>Илгээх <kbd>↵</kbd></button></div></form>
   {isMongolian&&phase==='playing'&&<MongolianKeyboard expected={expected} disabled={false}
    layout={keyboardLayout} onLayoutChange={setKeyboardLayout} siteKeyboard={siteKeyboard}
    onSiteKeyboardChange={setSiteKeyboard} onInsert={value=>insertAtCursor(value)}
    onBackspace={()=>insertAtCursor('',true)} onEnter={submitWord} onFocus={()=>inputRef.current?.focus()}/>}
  </section><div className="rain-footer"><span>✧ &nbsp; Анхаарлаа төвлөрүүлээд, нэг нэг үгээр урагшил.</span><span>Ижил үгнээс газарт ойрыг нь эхэлж авна.</span></div>
 </main>;
}
