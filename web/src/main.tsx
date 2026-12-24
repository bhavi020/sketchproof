import React, {useEffect,useRef,useState} from 'react';
import {createRoot} from 'react-dom/client';
import {Activity,ArrowDownToLine,ArrowLeftRight,ArrowRight,BoxSelect,ChartNoAxesColumnIncreasing,Check,ChevronDown,ChevronRight,CircleAlert,Code2,Columns2,FileImage,Focus,Grid2X2,History,Layers3,LayoutDashboard,LayoutPanelLeft,LoaderCircle,Minus,Monitor,PanelTop,Plus,ScanLine,Smartphone,Sparkles,SquarePen,Upload,X} from 'lucide-react';
import './studio.css';

type Kind='navigation'|'header'|'metric'|'chart'|'activity'|'table'|'hero'|'feature'|'form'|'panel'|'footer';
type Device='desktop'|'mobile';
type Box={x:number;y:number;w:number;h:number};
type Region={id:string;kind:Kind;label:string;row:number;col:number;span:number;box:Box};
type Blueprint={title:string;mode:string;regions:Region[]};
type Draft={regions:Region[];mobile_fixed_width:boolean};
type CheckRow={id:string;title:string;passed:boolean;detail:string;viewport:Device;region_id:string|null};
type Measurement={regions:Record<string,Box>;viewport:number;scroll:number};
type Report={checks:CheckRow[];passed:number;failed:number;elapsed_ms:number;measurements:Record<Device,Measurement>};
type Version={draft:Draft;report:Report;html:string;code:string;name:string;accepted?:boolean;changes?:string[];engine?:string};
type Project={blueprint:Blueprint;image:string;source:string};
type Sample={id:string;title:string;category:string;count:string;description:string;image:string};
type SampleRun=Project & Version;
type Repair=Version & {accepted:boolean;regressions:string[]};
const kinds:Kind[]=['navigation','header','metric','chart','activity','table','hero','feature','form','panel','footer'];
const deviceWidth={desktop:1080,mobile:390};
const deviceHeight={desktop:740,mobile:844};
const iconMap={navigation:LayoutPanelLeft,header:PanelTop,metric:Grid2X2,chart:ChartNoAxesColumnIncreasing,activity:Activity,table:Layers3,hero:PanelTop,feature:Grid2X2,form:SquarePen,panel:BoxSelect,footer:PanelTop};
const number=(index:number)=>String(index+1).padStart(2,'0');

async function api<T>(path:string, body?:unknown):Promise<T>{
  const options:RequestInit={};
  if(body!==undefined){
    options.method='POST';
    if(body instanceof FormData) options.body=body;
    else {options.headers={'Content-Type':'application/json'};options.body=JSON.stringify(body);}
  }
  const response=await fetch(path,options);
  if(!response.ok) {
    const result=await response.json().catch(()=>null);
    const detail=result?.detail;
    throw new Error(typeof detail==='string'?detail:Array.isArray(detail)?detail.map((item:{msg:string})=>item.msg).join(' '):'The request did not complete.');
  }
  return await response.json() as T;
}

function IconButton({label,children,onClick,active=false,disabled=false}:{label:string;children:React.ReactNode;onClick:()=>void;active?:boolean;disabled?:boolean}){
  return <button className={'icon-button'+(active?' active':'')} type="button" title={label} aria-label={label} onClick={onClick} disabled={disabled}>{children}</button>;
}

function Dialog({title,children,close,wide=false}:{title:string;children:React.ReactNode;close:()=>void;wide?:boolean}){
  const ref=useRef<HTMLDialogElement>(null);
  useEffect(()=>{ref.current?.showModal();},[]);
  return <dialog ref={ref} className={wide?'dialog wide':'dialog'} aria-label={title} onCancel={event=>{event.preventDefault();close();}}>
    <header className="dialog-head"><h2>{title}</h2><IconButton label="Close" onClick={close}><X size={18}/></IconButton></header>
    {children}
  </dialog>;
}

function Preview({version,device,zoom=100,active=null,overlays=false}:{version:Version;device:Device;zoom?:number;active?:string|null;overlays?:boolean}){
  const host=useRef<HTMLDivElement>(null);
  const [width,setWidth]=useState(420);
  useEffect(()=>{
    const element=host.current;
    if(!element)return;
    const observer=new ResizeObserver(entries=>setWidth(entries[0].contentRect.width));
    observer.observe(element);
    return ()=>observer.disconnect();
  },[]);
  const full=deviceWidth[device];
  const height=deviceHeight[device];
  const scale=Math.max(.1,Math.min(1,(width-2)/full))*zoom/100;
  const item=active ? version.report.measurements[device].regions[active] : null;
  return <div className="fit-preview" ref={host}>
    <div className={'preview-shell '+device} style={{width:full*scale,height:height*scale}}>
      <div className="preview-inner" style={{width:full,height,transform:`scale(${scale})`}}>
        <iframe title={`${version.name} ${device} React preview`} sandbox="" srcDoc={version.html} width={full} height={height} />
        {overlays&&item&&<div className="render-highlight" style={{left:item.x,top:item.y,width:item.w,height:item.h}}/>}
      </div>
    </div>
  </div>;
}

function Sketch({project,zoom,overlays,active,setActive,beginEdit,draw,onDraw}:{project:Project;zoom:number;overlays:boolean;active:string|null;setActive:(id:string|null)=>void;beginEdit:(id:string)=>void;draw:boolean;onDraw:(box:Box)=>void}){
  const [start,setStart]=useState<{x:number;y:number}|null>(null);
  const [pending,setPending]=useState<Box|null>(null);
  const point=(event:React.PointerEvent<HTMLDivElement>)=>{
    const rect=event.currentTarget.getBoundingClientRect();
    return {x:Math.max(0,Math.min(1,(event.clientX-rect.left)/rect.width)),y:Math.max(0,Math.min(1,(event.clientY-rect.top)/rect.height))};
  };
  return <div className={'sketch-paper'+(draw?' drawing':'')} style={{width:`${zoom}%`}}
    onPointerDown={event=>{if(draw){event.currentTarget.setPointerCapture(event.pointerId);setStart(point(event));}}}
    onPointerMove={event=>{if(draw&&start){const p=point(event);setPending({x:Math.min(p.x,start.x),y:Math.min(p.y,start.y),w:Math.abs(p.x-start.x),h:Math.abs(p.y-start.y)});}}}
    onPointerUp={()=>{if(draw&&pending&&pending.w>.025&&pending.h>.025)onDraw(pending);setStart(null);setPending(null);}}
    onPointerCancel={()=>{setStart(null);setPending(null);}}>
    <img draggable={false} src={project.image} alt={`Wireframe for ${project.blueprint.title}`}/>
    {overlays&&project.blueprint.regions.map(region=><button key={region.id} type="button" aria-label={`Select ${region.label}`}
      title={region.label} onClick={()=>setActive(region.id)} onDoubleClick={()=>beginEdit(region.id)} disabled={draw}
      className={'sketch-region'+(region.id===active?' selected':'')} style={boxStyle(region.box)}>
      <span>{region.label}</span>
    </button>)}
    {pending&&<div className="draw-region" style={boxStyle(pending)}/>}
  </div>;
}
function boxStyle(box:Box){return {left:`${box.x*100}%`,top:`${box.y*100}%`,width:`${box.w*100}%`,height:`${box.h*100}%`};}

function App(){
  const [project,setProject]=useState<Project|null>(null);
  const [samples,setSamples]=useState<Sample[]>([]);
  const [versions,setVersions]=useState<Version[]>([]);
  const [selectedVersion,setSelectedVersion]=useState(0);
  const [reference,setReference]=useState<Blueprint|null>(null);
  const [active,setActive]=useState<string|null>('chart');
  const [device,setDevice]=useState<Device>('desktop');
  const [zoom,setZoom]=useState(100);
  const [overlay,setOverlay]=useState(true);
  const [drawing,setDrawing]=useState(false);
  const [busy,setBusy]=useState('');
  const [notification,setNotification]=useState('');
  const [error,setError]=useState('');
  const [dialog,setDialog]=useState<'samples'|'upload'|'compare'|'history'|'code'|null>(null);
  const [copyStatus,setCopyStatus]=useState('');
  const [editing,setEditing]=useState<Region|null>(null);
  const [newRegion,setNewRegion]=useState(false);
  const [vision,setVision]=useState(false);
  const [engine,setEngine]=useState<'local'|'vision'>('local');
  const [upload,setUpload]=useState<File|null>(null);
  const [instruction,setInstruction]=useState('');
  const [checkFilter,setCheckFilter]=useState<'all'|'issues'>('all');
  const version=versions[selectedVersion];
  const comparison=selectedVersion===0?versions.at(-1):version;
  const sampleMode=project?.source==='Demo fixture';
  const dirty=Boolean(project&&reference&&JSON.stringify(project.blueprint)!==JSON.stringify(reference));
  const row=project?.blueprint.regions.find(region=>region.id===active);

  function openSample(id:string){
    return action('Rendering sample',async()=>{
      const data=await api<SampleRun>(`/api/samples/${id}`);
      setProject({blueprint:data.blueprint,image:data.image,source:data.source});
      setReference(data.blueprint);
      setVersions([{...data,name:'Draft 1'}]);setSelectedVersion(0);
      setActive(data.blueprint.regions.some(area=>area.id==='chart')?'chart':data.blueprint.regions[0]?.id??null);
      setDevice('desktop');setZoom(100);setDrawing(false);setOverlay(true);setCheckFilter('all');setDialog(null);
      setNotification('');
    });
  }

  useEffect(()=>{
    api<Sample[]>('/api/samples').then(setSamples).catch(()=>{});
    api<{vision:boolean}>('/api/health').then(result=>setVision(result.vision)).catch(()=>{});
    void openSample('dashboard');
  },[]);

  useEffect(()=>{
    function shortcut(event:KeyboardEvent){
      if((event.target as HTMLElement)?.closest('input, textarea, select')||dialog||editing)return;
      if(event.key==='+'||event.key==='=')setZoom(value=>Math.min(175,value+15));
      if(event.key==='-')setZoom(value=>Math.max(55,value-15));
      if(event.key==='0')setZoom(100);
    }
    window.addEventListener('keydown',shortcut);
    return ()=>window.removeEventListener('keydown',shortcut);
  },[dialog,editing]);

  async function action(label:string,worker:()=>Promise<void>){
    setBusy(label);setError('');setNotification('');
    try{await worker();}catch(caught){setError(caught instanceof Error?caught.message:'The request failed.');}
    finally{setBusy('');}
  }

  function uploadSketch(event:React.FormEvent){
    event.preventDefault();
    if(!upload)return;
    void action(engine==='vision'?'Analyzing with vision':'Finding sketch regions',async()=>{
      const body=new FormData();
      body.append('file',upload);body.append('mode',engine);body.append('instruction',instruction);
      const data=await api<Project>('/api/analyze',body);
      setProject(data);setReference(null);setVersions([]);setSelectedVersion(0);
      setActive(data.blueprint.regions[0]?.id??null);
      setDevice('desktop');setZoom(100);setOverlay(true);setDialog(null);setDrawing(false);setCheckFilter('all');
      setUpload(null);setInstruction('');
      setNotification('Review the detected regions, then generate a draft.');
    });
  }

  function generate(){
    if(!project)return;
    const confirmed=project.blueprint;
    void action('Rendering desktop and mobile',async()=>{
      const data=await api<Version>('/api/verify',{blueprint:confirmed,draft:{regions:confirmed.regions,mobile_fixed_width:false}});
      setReference(confirmed);
      setVersions([{...data,name:'Draft 1'}]);setSelectedVersion(0);
      setNotification('Draft generated and verified at both viewport widths.');
    });
  }

  function runRepair(){
    if(!reference||!version||dirty)return;
    void action('Proposing and verifying a revision',async()=>{
      const result=await api<Repair>('/api/repair',{blueprint:reference,draft:version.draft,engine:vision&&engine==='vision'?'vision':'local'});
      const next={...result,name:`Draft ${versions.length+1}`};
      setVersions(previous=>[...previous,next]);
      if(result.accepted){
        setSelectedVersion(versions.length);
        setNotification(`Revision kept · ${version.report.failed-result.report.failed} checks fixed`);
      }else{
        const reason=result.regressions.length?` Regression: ${result.regressions.join(', ')}.`:' No verified improvement.';
        setNotification('Previous draft kept.'+reason);
      }
    });
  }

  function exportZip(){
    if(!reference||!version||dirty)return;
    void action('Packaging React source',async()=>{
      const response=await fetch('/api/export',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({blueprint:reference,draft:version.draft})});
      if(!response.ok)throw new Error('The export could not be generated.');
      const zip=await response.blob(),url=URL.createObjectURL(zip);
      const link=document.createElement('a');
      const name=response.headers.get('content-disposition')?.match(/filename="([^"]+)"/)?.[1]??'sketchproof-export.zip';
      link.href=url;link.download=name;link.click();
      window.setTimeout(()=>URL.revokeObjectURL(url),2000);
      setNotification('React source and verification report exported.');
    });
  }

  function startEdit(id:string){
    const found=project?.blueprint.regions.find(region=>region.id===id);
    if(!found||busy)return;
    setNewRegion(false);setActive(id);setEditing({...found});
  }
  function createRegion(box:Box){
    if(!project||project.blueprint.regions.length>=24){
      setError('A blueprint supports up to 24 regions.');setDrawing(false);return;
    }
    const region:Region={id:`region-${Date.now().toString(36)}`,kind:'panel',label:'New region',
      row:Math.min(16,Math.max(1,...project.blueprint.regions.map(area=>area.row+1))),col:1,span:12,box};
    setNewRegion(true);setDrawing(false);setEditing(region);
  }
  function saveEdit(event:React.FormEvent){
    event.preventDefault();
    if(!project||!editing)return;
    if(!editing.label.trim())return;
    if(editing.kind==='navigation'&&project.blueprint.regions.some(region=>region.id!==editing.id&&region.kind==='navigation')){
      setError('A blueprint can contain only one navigation region.');return;
    }
    const safe={...editing,label:editing.label.trim(),span:Math.min(13-editing.col,editing.span)};
    const regions=newRegion?[...project.blueprint.regions,safe]:project.blueprint.regions.map(region=>region.id===safe.id?safe:region);
    setProject({...project,blueprint:{...project.blueprint,regions}});setActive(safe.id);setEditing(null);setError('');
  }
  function removeRegion(){
    if(!project||!editing||project.blueprint.regions.length<=1)return;
    const regions=project.blueprint.regions.filter(region=>region.id!==editing.id);
    setProject({...project,blueprint:{...project.blueprint,regions}});setActive(null);setEditing(null);
  }

  const visibleChecks=version?.report.checks.filter(check=>checkFilter==='all'||!check.passed)??[];
  const health=version ? version.report.failed===0 ? 'checked' : 'issues' : '';
  const isReady=Boolean(version&&!busy&&!dirty);
  return <div className="studio">
    <header className="topbar">
      <div className="identity"><span className="product-mark"><ScanLine size={19} strokeWidth={2.3}/></span><span>SketchProof</span></div>
      <div className="top-divider"/><span className="top-mode"><LayoutDashboard size={15}/> Workspace</span>
      <div className="top-actions">
        <button type="button" className="button ghost top-history" disabled={!version||Boolean(busy)} onClick={()=>setDialog('history')}><History size={16}/> History</button>
        <button type="button" className="button neutral" disabled={Boolean(busy)} onClick={()=>{setDialog('upload');setError('');}}><Upload size={15}/> Upload sketch</button>
        <button type="button" className="button primary" disabled={!isReady} onClick={exportZip}><ArrowDownToLine size={16}/> Export React</button>
      </div>
    </header>

    <main className="project-main">
      <div className="project-header">
        <div className="project-identity">
          <button className="sample-trigger" type="button" onClick={()=>setDialog('samples')} disabled={Boolean(busy)}><Layers3 size={15}/> Projects <ChevronRight size={13}/> <span>{sampleMode?'Sample library':'Current project'}</span><ChevronDown size={13}/></button>
          <h1>{project?.blueprint.title??'Layout studio'}</h1>
          <p>{sampleMode?'Compare an original wireframe against a measured browser render.':'Review and verify the layout against your sketch.'}</p>
        </div>
        <div className="project-actions">
          {busy&&<span className="work-status" role="status"><LoaderCircle className="spin" size={15}/>{busy}</span>}
          <span className="source-tag"><span/>{sampleMode?'Sample project':project?.source.startsWith('Local')?'Local analysis':'Vision analysis'}</span>
          {(!version||dirty)&&project&&<button className="button primary" type="button" disabled={Boolean(busy)} onClick={generate}><Sparkles size={15}/> Generate draft</button>}
          {version&&!dirty&&<button className="button neutral" type="button" disabled={versions.length<2||Boolean(busy)} onClick={()=>setDialog('compare')}><ArrowLeftRight size={15}/> Compare drafts</button>}
        </div>
      </div>
      {(error||notification||dirty)&&<div className={'banner '+(error?'error':'')} role="status">
        {error?<CircleAlert size={16}/>:<Check size={16}/>}<span>{error||notification||'Reference changed. Generate a draft to verify the updated requirements.'}</span>
        {(error||notification)&&<IconButton label="Dismiss notification" onClick={()=>{setError('');setNotification('');}}><X size={15}/></IconButton>}
      </div>}

      <div className="workbench">
        <aside className="layers panel" aria-label="Sketch layers">
          <div className="panel-head"><span><Layers3 size={16}/> Regions</span><span className="dim count">{project?.blueprint.regions.length??0}</span></div>
          <div className="layer-list">
            {project?.blueprint.regions.map(region=>{
              const Icon=iconMap[region.kind];
              return <div className={'layer-row'+(active===region.id?' selected':'')} key={region.id}>
                <button className="select-layer" type="button" onClick={()=>setActive(region.id)} title={region.label}><Icon size={15}/><span>{region.label}</span></button>
                <IconButton label={`Edit ${region.label}`} disabled={Boolean(busy)} onClick={()=>startEdit(region.id)}><SquarePen size={13}/></IconButton>
              </div>;
            })}
            {!project&&<p className="empty-small">Loading regions…</p>}
          </div>
          <div className="layer-actions">
            <button type="button" className={'button ghost'+(drawing?' selected-tool':'')} disabled={!project||Boolean(busy)} onClick={()=>{setOverlay(true);setDrawing(value=>!value);}}><Plus size={15}/> {drawing?'Cancel drawing':'Draw region'}</button>
          </div>
          <div className="layer-footer"><span className="little-dot"/><div>{sampleMode?'Reference sketch':'Sketch analysis'}<small>{sampleMode?'Original fixture':project?.source??'Preparing workspace'}</small></div></div>
        </aside>

        <section className="canvas panel" aria-label="Layout comparison">
          <div className="canvas-toolbar">
            <div className="tool-group devices" aria-label="Preview viewport">
              <button type="button" className={device==='desktop'?'current':''} aria-pressed={device==='desktop'} onClick={()=>setDevice('desktop')}><Monitor size={15}/><span>Desktop</span></button>
              <button type="button" className={device==='mobile'?'current':''} aria-pressed={device==='mobile'} onClick={()=>setDevice('mobile')}><Smartphone size={15}/><span>Mobile</span></button>
            </div>
            <div className="canvas-tools">
              <IconButton label="Toggle region outlines" active={overlay} onClick={()=>setOverlay(value=>!value)}><BoxSelect size={16}/></IconButton>
              <div className="tool-divider"/>
              <IconButton label="Zoom out" onClick={()=>setZoom(value=>Math.max(55,value-15))}><Minus size={15}/></IconButton>
              <button className="zoom-label" title="Reset zoom to fit" type="button" onClick={()=>setZoom(100)}>{zoom===100?'Fit':`${zoom}%`}</button>
              <IconButton label="Zoom in" onClick={()=>setZoom(value=>Math.min(175,value+15))}><Plus size={15}/></IconButton>
            </div>
          </div>
          <div className="canvas-columns">
            <div className="canvas-pane">
              <div className="pane-title"><span><FileImage size={15}/> Original sketch</span><span className="pane-meta">{drawing?'Drag a rectangle':'REFERENCE'}</span></div>
              <div className="pane-body paper-stage">
                {project?<Sketch project={project} zoom={zoom} overlays={overlay} active={active} setActive={setActive} beginEdit={startEdit} draw={drawing} onDraw={createRegion}/>:<div className="loading-frame"><LoaderCircle className="spin" size={24}/> Loading the example</div>}
              </div>
            </div>
            <div className="canvas-pane">
              <div className="pane-title"><span><Code2 size={16}/> React preview</span>
                <span className="pane-meta">{deviceWidth[device]} px{version?` · ${version.name}`:''}</span>
              </div>
              <div className="pane-body render-stage">
                {version?<Preview version={version} device={device} zoom={zoom} overlays={overlay} active={active}/>:<div className="loading-frame"><Focus size={24}/> {project?'Generate a draft after reviewing the regions.':'Waiting for the browser verifier'}</div>}
              </div>
            </div>
          </div>
          <div className="canvas-footer"><span><Columns2 size={14}/> Side by side</span><span>Measured in Chromium</span>
            <button type="button" className="view-source" disabled={!version} onClick={()=>{setCopyStatus('');setDialog('code');}}><Code2 size={14}/> View source</button>
          </div>
        </section>

        <aside className="inspector panel" aria-label="Visual verification">
          <div className="panel-head"><span><ScanLine size={17}/> Verification</span>{version&&<span className="dim">{version.name}</span>}</div>
          {version?<><div className="verification-summary">
            <div className={'status-icon '+health}>{health==='checked'?<Check size={21}/>:<CircleAlert size={21}/>}</div>
            <div><strong>{version.report.failed?`${version.report.failed} checks need review`:'All checks passed'}</strong><p>{version.report.passed} of {version.report.checks.length} checks passed</p></div>
          </div>
          <div className="summary-track" aria-hidden="true"><div style={{width:`${version.report.passed/version.report.checks.length*100}%`}}/></div>
          <div className="check-filters" aria-label="Filter verification checks">
            <button type="button" className={checkFilter==='all'?'active':''} aria-pressed={checkFilter==='all'} onClick={()=>setCheckFilter('all')}>All checks</button>
            <button type="button" className={checkFilter==='issues'?'active':''} aria-pressed={checkFilter==='issues'} onClick={()=>setCheckFilter('issues')}>Issues <span>{version.report.failed}</span></button>
          </div>
          <div className="check-list">
            {[...visibleChecks].sort((a,b)=>Number(a.passed)-Number(b.passed)).map(check=><button key={check.id} type="button"
              className={'check-row'+(check.region_id&&active===check.region_id?' focused':'')}
              onClick={()=>{setDevice(check.viewport);setActive(check.region_id);setOverlay(true);}}>
              <span className={'check-icon '+(check.passed?'pass':'fail')}>{check.passed?<Check size={13}/>:<CircleAlert size={13}/>}</span>
              <span><strong>{check.title}</strong><small>{check.detail}</small></span>
              {check.viewport==='mobile'?<Smartphone className="device-mini" size={13}/>:<Monitor className="device-mini" size={13}/>}
            </button>)}
            {!visibleChecks.length&&<p className="empty-small">No issues in this draft.</p>}
          </div>
          <div className="repair-area">
            <button className="button repair-button" type="button" disabled={!isReady||!version.report.failed} onClick={runRepair}><Sparkles size={16}/> {version.report.failed?'Run verified repair':'Draft verified'}<ArrowRight size={14}/></button>
            <small>{version.engine??(vision&&engine==='vision'?'Vision-assisted patch':'Verification rules')} · keeps an improvement only</small>
          </div></>:<p className="empty-small">Generate a draft to check layout and mobile fit.</p>}
        </aside>
      </div>
      <footer className="studio-footer"><span><span className="little-dot"/> {busy?'Working':project?'Workspace ready':'Starting studio'}</span>
        <span>{row?`${row.label} · row ${row.row} · ${row.span} columns`:'Select a region to inspect it'}</span>
        <span>{version?`${version.report.elapsed_ms} ms browser run`:'Desktop 1080 · Mobile 390'}</span></footer>
    </main>

    {dialog==='samples'&&<Dialog title="Sample projects" close={()=>setDialog(null)} wide><div className="sample-grid">{samples.map(sample=><button type="button" className="sample-card" key={sample.id}
      disabled={Boolean(busy)} onClick={()=>void openSample(sample.id)}><img src={sample.image} alt=""/><span><strong>{sample.title}</strong><small>{sample.category} · {sample.count}</small></span></button>)}</div></Dialog>}
    {dialog==='upload'&&<Dialog title="Upload a sketch" close={()=>{if(!busy)setDialog(null);}}>
      <form className="dialog-form" onSubmit={uploadSketch}>
        <label className="dropzone" onDragOver={event=>event.preventDefault()} onDrop={event=>{event.preventDefault();if(!busy)setUpload(event.dataTransfer.files[0]??null);}}>
          <FileImage size={25}/><strong>{upload?upload.name:'Choose or drop an image'}</strong><span>PNG, JPEG, or WebP · up to 8 MiB</span>
          <input type="file" accept="image/png,image/jpeg,image/webp" disabled={Boolean(busy)} aria-label="Sketch image" onChange={event=>setUpload(event.target.files?.[0]??null)}/>
        </label>
        <label>Analysis mode<select value={engine} disabled={Boolean(busy)} onChange={event=>setEngine(event.target.value as 'local'|'vision')}><option value="local">Local region detection</option><option value="vision" disabled={!vision}>Vision model{!vision?' · not configured':''}</option></select></label>
        {engine==='vision'&&<label>Design instructions<textarea value={instruction} onChange={event=>setInstruction(event.target.value)} disabled={Boolean(busy)} maxLength={500} placeholder="Keep navigation on the left."/><small>The image is sent to the configured vision provider.</small></label>}
        {error&&<p className="inline-error" role="alert">{error}</p>}
        <div className="dialog-actions"><button className="button primary" type="submit" disabled={!upload||Boolean(busy)}>{busy?<LoaderCircle size={15} className="spin"/>:<ScanLine size={15}/>} {busy||'Analyze sketch'}</button></div>
      </form>
    </Dialog>}
    {dialog==='history'&&<Dialog title="Draft history" close={()=>setDialog(null)}>
      <div className="history-list">{versions.map((item,index)=><button type="button" className={index===selectedVersion?'active':''} key={index}
        onClick={()=>{setSelectedVersion(index);setCheckFilter('all');setDialog(null);}}><span className="version-index">{number(index)}</span><span><strong>{item.name}</strong><small>{item.report.passed} checks passed · {item.report.failed} issues{item.accepted===false?' · Rejected':''}</small></span>{index===selectedVersion&&<Check size={16}/>}</button>)}</div>
    </Dialog>}
    {dialog==='compare'&&comparison&&<Dialog title="Compare drafts" wide close={()=>setDialog(null)}>
      <div className="compare-grid">{[versions[0],comparison].map((item,index)=><div key={index}><div className="compare-heading"><strong>{index===0?'Baseline · Draft 1':`Selected · ${item.name}`}</strong><span>{item.report.passed} checks passed</span></div><Preview version={item} device={device}/></div>)}</div>
      {comparison.changes?.length?<ul className="change-list">{comparison.changes.map(change=><li key={change}><Check size={15}/>{change}</li>)}</ul>:null}
    </Dialog>}
    {dialog==='code'&&version&&<Dialog title="React source" wide close={()=>setDialog(null)}>
      <div className="code-toolbar"><span>src/App.jsx · {version.name}</span><span role="status">{copyStatus}</span>
        <button className="button neutral" type="button" onClick={()=>void navigator.clipboard?.writeText(version.code).then(()=>setCopyStatus('Copied'),()=>setCopyStatus('Select the code to copy.'))}>Copy React</button>
      </div>
      <pre className="code-preview" tabIndex={0}><code>{version.code}</code></pre>
    </Dialog>}
    {editing&&<Dialog title={newRegion?'Add region':'Edit region'} close={()=>{setEditing(null);setError('');}}>
      <form className="dialog-form" onSubmit={saveEdit}>
        <label>Label<input value={editing.label} maxLength={80} required onChange={event=>setEditing({...editing,label:event.target.value})}/></label>
        <label>Component<select value={editing.kind} onChange={event=>setEditing({...editing,kind:event.target.value as Kind})}>{kinds.map(kind=><option key={kind}>{kind}</option>)}</select></label>
        <div className="form-grid">{(['row','col','span'] as const).map(field=><label key={field}>{({row:'Row',col:'Column',span:'Column span'})[field]}
          <input type="number" min="1" max={field==='row'?16:field==='span'?13-editing.col:12} required value={editing[field]} onChange={event=>{const raw=Number(event.target.value);const value=Math.max(1,Math.min(field==='row'?16:12,raw||1));setEditing({...editing,[field]:value,...(field==='col'?{span:Math.min(editing.span,13-value)}:{})});}}/>
        </label>)}</div>
        {error&&<p className="inline-error" role="alert">{error}</p>}
        <div className="dialog-actions">{!newRegion&&project&&project.blueprint.regions.length>1&&<button className="button danger-text" type="button" onClick={removeRegion}>Remove region</button>}<button className="button primary" type="submit">Save region</button></div>
      </form>
    </Dialog>}
  </div>;
}

createRoot(document.getElementById('root')!).render(<App/>);

