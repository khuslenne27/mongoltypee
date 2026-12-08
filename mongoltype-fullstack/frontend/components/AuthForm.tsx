'use client';
import {useEffect,useState,type FormEvent} from 'react';
import Link from 'next/link';
import {api,type AccountResponse} from '../lib/api';

function destination(){
 const next=new URLSearchParams(window.location.search).get('next');
 if(next==='/challenge')return next;
 if(next&&/^\/challenge\?id=[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(next))return next;
 return '/profile';
}
export default function AuthForm({register=false}:{register?:boolean}){
 const [username,setUsername]=useState(''),[password,setPassword]=useState(''),[confirm,setConfirm]=useState('');
 const [nextPath,setNextPath]=useState(''),[checking,setChecking]=useState(true),[checkError,setCheckError]=useState(false),[retry,setRetry]=useState(0);
 const [busy,setBusy]=useState(false),[error,setError]=useState(''),[show,setShow]=useState(false);
 useEffect(()=>{let alive=true;setChecking(true);setCheckError(false);setError('');setNextPath(destination());api<AccountResponse>('/auth/me').then(r=>{if(!alive)return;if(r.user)window.location.replace(destination());else setChecking(false);}).catch(e=>{if(alive){setError(e instanceof Error?e.message:'Нэвтрэх төлөвийг шалгаж чадсангүй.');setCheckError(true);setChecking(false);}});return()=>{alive=false;};},[retry]);
 async function submit(event:FormEvent<HTMLFormElement>){
  event.preventDefault();if(busy||checking)return;setError('');setCheckError(false);
  if(!username.trim()){setError('Нэвтрэх нэрээ оруулна уу.');return;}
  if(register&&password!==confirm){setError('Нууц үгийн давталт таарахгүй байна.');return;}
  setBusy(true);
  try{await api<AccountResponse>(register?'/auth/register':'/auth/login',{username:username.trim(),password});window.location.assign(destination());}
  catch(e){setError(e instanceof Error?e.message:'Дахин оролдоно уу.');setBusy(false);}
 }
 return <main className="auth-page"><section className="auth-card">
  <div className="eyebrow">MONGOLTYPE</div><h1>{register?'Бүртгэл үүсгэх':'Эргээд тавтай морил'}</h1>
  <p className="status-note">{register?'Бүртгэлтэй бол ахицаа хадгалж, найзуудтайгаа уралдаарай.':'Бүртгэлдээ нэвтэрч, бичих аяллаа үргэлжлүүлээрэй.'}</p>
  {checking?<p role="status" className="status-note">Нэвтрэх төлөвийг шалгаж байна…</p>:<form onSubmit={submit}>
   <label htmlFor="username">Нэвтрэх нэр</label><input id="username" name="username" value={username} onChange={e=>setUsername(e.target.value)} required maxLength={150} autoComplete="username" autoCapitalize="none" spellCheck={false} disabled={busy} placeholder="Нэвтрэх нэрээ оруулна уу"/>
   {register&&<small>Үсэг, тоо болон @ . + - _ ашиглана. Нэвтрэх нэр чинь бусдад харагдана.</small>}
   <label htmlFor="password">Нууц үг</label><input id="password" name="password" type={show?'text':'password'} value={password} onChange={e=>setPassword(e.target.value)} required minLength={register?8:undefined} maxLength={256} autoComplete={register?'new-password':'current-password'} disabled={busy} placeholder="Нууц үгээ оруулна уу"/>
   {register&&<><small>8-аас доошгүй тэмдэгттэй, түгээмэл бус, зөвхөн тооноос бүрдээгүй нууц үг сонгоорой.</small>
    <label htmlFor="confirm">Нууц үгээ давтах</label><input id="confirm" name="confirm" type={show?'text':'password'} value={confirm} onChange={e=>setConfirm(e.target.value)} required maxLength={256} autoComplete="new-password" disabled={busy} placeholder="Нууц үгээ дахин оруулна уу"/></>}
   <label className="password-toggle"><input type="checkbox" checked={show} onChange={e=>setShow(e.target.checked)}/> Нууц үг харуулах</label>
   {error&&<div role="alert" className="auth-error">{error} {checkError&&<button type="button" className="text-button" onClick={()=>setRetry(n=>n+1)}>Дахин шалгах</button>}</div>}
   <button className="primary-button" disabled={busy}>{busy?'Түр хүлээнэ үү…':register?'Бүртгүүлэх':'Нэвтрэх'} <span aria-hidden="true">→</span></button>
  </form>}
  <p className="auth-switch">{register?'Бүртгэлтэй юу?':'Бүртгэлгүй юу?'} <Link href={(register?'/login':'/register')+(nextPath&&nextPath!=='/profile'?'?next='+encodeURIComponent(nextPath):'')}>{register?'Нэвтрэх':'Бүртгүүлэх'}</Link></p>
  <p className="status-note">Энэ браузерийн зочин шалгалтууд нэвтрэх үед бүртгэлд чинь холбогдоно.</p>
  <Link href="/" className="text-button">Зочноор үргэлжлүүлэх</Link>
 </section></main>;
}
