'use client';
import {useEffect,useState} from 'react';
type Project={id:string;topic:string;language:string;format:string;status:string};
type Script={content:string;provider:string};
type Render={id:string;status:string;error:string;duration_seconds:number;narration:string;video_url:string|null;thumbnail_url:string|null};
const API=process.env.NEXT_PUBLIC_API_URL||'http://localhost:8000';
export default function Home(){
  const [topic,setTopic]=useState(''),[language,setLanguage]=useState('Hindi'),[format,setFormat]=useState('short');
  const [projects,setProjects]=useState<Project[]>([]),[current,setCurrent]=useState<Project|null>(null);
  const [outline,setOutline]=useState<string[]>([]),[script,setScript]=useState(''),[provider,setProvider]=useState('');
  const [error,setError]=useState(''),[busy,setBusy]=useState(false);
  const [renders,setRenders]=useState<Render[]>([]);
  async function call<T>(path:string,init?:RequestInit):Promise<T>{
    const r=await fetch(API+path,{...init,headers:{'Content-Type':'application/json',...init?.headers}});
    if(!r.ok){const err=await r.json().catch(()=>({}));throw new Error(err.detail||'Request failed: '+r.status)}
    return r.json();
  }
  async function refresh(){setProjects(await call<Project[]>('/api/v1/projects'))}
  useEffect(()=>{refresh().catch(e=>setError(e.message))},[]);
  async function open(p:Project){
    setCurrent(p);setScript('');setProvider('');setRenders([]);
    try{const s=await call<Script>('/api/v1/projects/'+p.id+'/script');setScript(s.content);setProvider(s.provider)}catch{}
    const o=await call<{sections:string[]}>('/api/v1/projects/'+p.id+'/outline',{method:'POST'});setOutline(o.sections);
    setRenders(await call<Render[]>('/api/v1/projects/'+p.id+'/renders'));
  }
  async function run(fn:()=>Promise<void>){setBusy(true);setError('');try{await fn();await refresh()}catch(e){setError(e instanceof Error?e.message:'Unknown error')}finally{setBusy(false)}}
  async function refreshRenders(){if(!current)return;setRenders(await call<Render[]>('/api/v1/projects/'+current.id+'/renders'))}
  async function renderVideo(){if(!current)return;await call('/api/v1/projects/'+current.id+'/renders',{method:'POST'});await refreshRenders()}
  async function create(e:React.FormEvent){e.preventDefault();await run(async()=>{const p=await call<Project>('/api/v1/projects',{method:'POST',body:JSON.stringify({topic,language,format})});await open(p);setTopic('')})}
  async function save(){if(!current)return;const s=await call<Script>('/api/v1/projects/'+current.id+'/script',{method:'PUT',body:JSON.stringify({content:script})});setProvider(s.provider);setCurrent({...current,status:'review'})}
  async function generate(){if(!current)return;const s=await call<Script>('/api/v1/projects/'+current.id+'/generate-script',{method:'POST'});setScript(s.content);setProvider(s.provider);setCurrent({...current,status:'review'})}
  async function change(action:'approve'|'reopen'){if(!current)return;setCurrent(await call<Project>('/api/v1/projects/'+current.id+'/'+action,{method:'POST'}))}
  return <main className="shell"><aside><h2>✦ CreatorFlow AI</h2><p>Creator Studio · Alpha</p><nav>Dashboard<br/>Projects<br/>Script Studio<br/>Content review<br/><span style={{opacity:.5}}>Video Studio (planned)<br/>Social Publisher (planned)<br/>Analytics (planned)</span></nav></aside><section className="content">
    <p className="eyebrow">CREATOR STUDIO · DEVELOPMENT BUILD</p><h1>Build your next video</h1><p className="muted">Create projects and scripts with a human approval gate. Media rendering and uploads are not implemented yet.</p>
    <form className="panel" onSubmit={create}><h2>New project</h2><label>Topic<input required minLength={5} maxLength={300} value={topic} onChange={e=>setTopic(e.target.value)} placeholder="How do startups make money?"/></label><div className="fields"><label>Language<select value={language} onChange={e=>setLanguage(e.target.value)}><option>Hindi</option><option>English</option><option>Hinglish</option></select></label><label>Format<select value={format} onChange={e=>setFormat(e.target.value)}><option value="short">Short / Reel</option><option value="long">Long-form</option></select></label></div><button disabled={busy}>Create project</button></form>
    {error&&<p className="error" role="alert">{error}</p>}
    <section className="panel"><h2>Projects ({projects.length})</h2>{projects.length===0?<p className="muted">No projects yet.</p>:projects.map(p=><button className="project" key={p.id} disabled={busy} onClick={()=>run(()=>open(p))}><b>{p.topic}</b><span>{p.language} · {p.status}</span></button>)}</section>
    {current&&<section className="panel"><p className="eyebrow">{current.status.toUpperCase()}</p><h2>{current.topic}</h2><h3>Outline</h3><ol>{outline.map((s,i)=><li key={i}>{s}</li>)}</ol><label>Script<textarea rows={13} disabled={busy||current.status==='approved'} value={script} onChange={e=>setScript(e.target.value)} placeholder="Write or generate a script; review factual claims before approving."/></label><p className="muted">Provider: {provider||'No saved script'}</p><div className="fields"><button disabled={busy||current.status==='approved'||script.trim().length<20} onClick={()=>run(save)}>Save script</button><button disabled={busy||current.status==='approved'} onClick={()=>run(generate)}>Generate with Ollama</button></div><p>{current.status==='approved'?<button disabled={busy} onClick={()=>run(()=>change('reopen'))}>Reopen project</button>:<button disabled={busy||!provider} onClick={()=>run(()=>change('approve'))}>Approve script</button>}</p><hr/><h3>Video rendering</h3><p className="muted">Generate an MP4 slide video with optional offline narration. Video production uses the backend, not your browser.</p><div className="fields"><button disabled={busy||current.status!=='approved'} onClick={()=>run(renderVideo)}>Render approved script</button><button disabled={busy} onClick={()=>run(refreshRenders)}>Refresh jobs</button></div>{renders.map(r=><div className="panel" key={r.id}><b>Render: {r.status}</b>{r.status==='completed'?<p><a style={{color:'#c4b5fd'}} href={API+r.video_url} target="_blank" rel="noreferrer">Download MP4</a> · <a style={{color:'#c4b5fd'}} href={API+r.thumbnail_url} target="_blank" rel="noreferrer">Thumbnail</a><br/>{r.duration_seconds}s · Narration: {r.narration}</p>:<p className="muted">{r.error||'Processing — refresh to check status.'}</p>}</div>)}</section>}
  </section></main>
}
