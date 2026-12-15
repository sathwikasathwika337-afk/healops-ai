(() => {
"use strict";
const $ = id => document.getElementById(id);
const state = {incidentId:null, listening:false, recognition:null, language:"en", theme:"aurora"};
const dict = {
 en:{heading:"Reliability Command Center",overview:"System overview",services:"Service health",simulator:"Failure simulator",incidents:"Incident center",policies:"Recovery policies",timeline:"Event timeline",voiceTitle:"Meet your HEALOPS voice assistant",voiceHelp:"Say “check health”, “simulate API timeout”, or “recover incident”. Voice support depends on your browser.",ready:"VOICE ASSISTANT · READY",listening:"VOICE ASSISTANT · LISTENING",start:"Start listening",stop:"Stop listening",healthy:"All systems operational",check:"Health check completed",detected:"Failure detected — diagnosis ready",recovered:"Recovery verified and saved"},
 hi:{heading:"विश्वसनीयता कमांड सेंटर",overview:"सिस्टम अवलोकन",services:"सेवा स्वास्थ्य",simulator:"विफलता सिम्युलेटर",incidents:"इंसिडेंट सेंटर",policies:"रिकवरी नीतियाँ",timeline:"इवेंट टाइमलाइन",voiceTitle:"HEALOPS वॉइस असिस्टेंट",voiceHelp:"कहें: हेल्थ चेक, API टाइमआउट, या रिकवरी करो। वॉइस सपोर्ट ब्राउज़र पर निर्भर है।",ready:"वॉइस असिस्टेंट · तैयार",listening:"वॉइस असिस्टेंट · सुन रहा है",start:"सुनना शुरू करें",stop:"सुनना बंद करें",healthy:"सभी सिस्टम ठीक हैं",check:"हेल्थ चेक पूरा हुआ",detected:"समस्या मिली — कारण तैयार",recovered:"रिकवरी सत्यापित और सेव हुई"},
 kn:{heading:"ವಿಶ್ವಾಸಾರ್ಹತಾ ಕಮಾಂಡ್ ಸೆಂಟರ್",overview:"ಸಿಸ್ಟಮ್ ಅವಲೋಕನ",services:"ಸೇವೆಯ ಆರೋಗ್ಯ",simulator:"ವಿಫಲತೆ ಸಿಮ್ಯುಲೇಟರ್",incidents:"ಘಟನೆ ಕೇಂದ್ರ",policies:"ಮರುಪಡೆಯುವ ನೀತಿಗಳು",timeline:"ಘಟನೆಗಳ ಕಾಲರೇಖೆ",voiceTitle:"HEALOPS ಧ್ವನಿ ಸಹಾಯಕ",voiceHelp:"“check health”, “API timeout”, ಅಥವಾ “recover incident” ಎಂದು ಹೇಳಿ.",ready:"ಧ್ವನಿ ಸಹಾಯಕ · ಸಿದ್ಧ",listening:"ಧ್ವನಿ ಸಹಾಯಕ · ಕೇಳುತ್ತಿದೆ",start:"ಕೇಳಲು ಪ್ರಾರಂಭಿಸಿ",stop:"ಕೇಳುವುದನ್ನು ನಿಲ್ಲಿಸಿ",healthy:"ಎಲ್ಲಾ ವ್ಯವಸ್ಥೆಗಳು ಸರಿಯಾಗಿವೆ",check:"ಆರೋಗ್ಯ ಪರಿಶೀಲನೆ ಪೂರ್ಣಗೊಂಡಿದೆ",detected:"ವಿಫಲತೆ ಪತ್ತೆಯಾಗಿದೆ",recovered:"ಮರುಪಡೆಯುವಿಕೆ ಪರಿಶೀಲಿಸಲಾಗಿದೆ"},
 te:{heading:"విశ్వసనీయత కమాండ్ సెంటర్",overview:"సిస్టమ్ అవలోకనం",services:"సర్వీస్ ఆరోగ్యం",simulator:"విఫలత సిమ్యులేటర్",incidents:"ఇన్సిడెంట్ కేంద్రం",policies:"రికవరీ విధానాలు",timeline:"ఈవెంట్ టైమ్‌లైన్",voiceTitle:"HEALOPS వాయిస్ అసిస్టెంట్",voiceHelp:"“check health”, “API timeout”, లేదా “recover incident” అని చెప్పండి.",ready:"వాయిస్ అసిస్టెంట్ · సిద్ధం",listening:"వాయిస్ అసిస్టెంట్ · వింటోంది",start:"వినడం ప్రారంభించు",stop:"వినడం ఆపు",healthy:"అన్ని సిస్టమ్‌లు సక్రమంగా ఉన్నాయి",check:"హెల్త్ చెక్ పూర్తయింది",detected:"విఫలత గుర్తించబడింది",recovered:"రికవరీ ధృవీకరించబడింది"},
 ja:{heading:"信頼性コマンドセンター",overview:"システム概要",services:"サービス状態",simulator:"障害シミュレーター",incidents:"インシデントセンター",policies:"復旧ポリシー",timeline:"イベント履歴",voiceTitle:"HEALOPS 音声アシスタント",voiceHelp:"「check health」「API timeout」「recover incident」と話してください。",ready:"音声アシスタント · 準備完了",listening:"音声アシスタント · 聞き取り中",start:"聞き取り開始",stop:"聞き取り停止",healthy:"すべてのシステムは正常です",check:"ヘルスチェック完了",detected:"障害を検出しました",recovered:"復旧を確認して保存しました"}
};
function t(k){return (dict[state.language]||dict.en)[k]||dict.en[k]||k}
function toast(message){const el=$("toast");if(!el)return;el.textContent=message;el.classList.add("show");clearTimeout(toast._timer);toast._timer=setTimeout(()=>el.classList.remove("show"),3000)}
async function api(url,opts={}){const response=await fetch(url,{...opts,headers:{"Content-Type":"application/json",...(opts.headers||{})}});let data={};try{data=await response.json()}catch{}if(!response.ok)throw new Error(data.error||`Request failed (${response.status})`);return data}
function fmtDate(v){try{return new Date(v).toLocaleTimeString([],{hour:"2-digit",minute:"2-digit",second:"2-digit"})}catch{return v}}
const serviceMeta={api:["API Gateway","api.acme.local · Port 8000","⌘","p"],database:["Database","primary-db · PostgreSQL","▤","b"],auth:["Authentication","auth.acme.local · OAuth","◎","o"],storage:["Asset Storage","cdn.acme.local · Object store","▧","t"]};
async function refresh(){
 try{
  const [health,summary,incidents,events]=await Promise.all([api("/api/health"),api("/api/summary"),api("/api/incidents"),api("/api/events")]);
  renderHealth(health);renderSummary(summary);renderIncidents(incidents);renderEvents(events);renderPolicies(summary.policies);await loadSites();
  $("lastUpdated").textContent="Updated "+fmtDate(health.checked_at);
 }catch(err){$("globalState").textContent="Backend error: "+err.message;toast("Backend error: "+err.message)}
}
function renderHealth(data){
 $("healthyMetric").innerHTML=`—<small> / —</small>`;
 $("healthyCaption").textContent="Add websites to begin monitoring";
 $("healthyMeter").style.width="0%";
 $("serviceCount").textContent="NO URLS ADDED";
 $("globalState").textContent="● Waiting for websites";
 $("serviceList").innerHTML='<div class="empty"><b>No monitored websites</b>Add a public URL in Website Error Scanner to see live results here.</div>';
}
function renderSummary(s){
 $("activeMetric").textContent=s.active_incidents;$("recoveredMetric").textContent=s.recovered_incidents;$("rateMetric").innerHTML=`${s.recovery_rate}<small>%</small>`;
 $("incidentCaption").textContent=s.active_incidents?"Unresolved — review incident center":"No unresolved incidents";
 $("incidentMeter").style.width=s.active_incidents?"75%":"0%";$("recoveredMeter").style.width=Math.min(100,s.recovered_incidents*20)+"%";$("rateMeter").style.width=s.recovery_rate+"%";$("navCount").textContent=s.active_incidents;
}
function renderIncidents(items){
 if(!items.length){$("incidentList").innerHTML='<div class="empty"><b>No incidents recorded</b>Trigger a failure scenario to create your first incident.</div>';return}
 $("incidentList").innerHTML=items.slice(0,7).map(i=>`<div class="incident"><span class="incident-dot ${i.status==="Recovered"?"done":""}"></span><div class="incident-copy"><b>${i.title}</b><small>${i.service} · ${fmtDate(i.created_at)} · #${i.id}</small></div><span class="incident-state">${i.status==="Recovered"?"✓ RECOVERED":"● ACTIVE"}</span></div>`).join("");
}
function renderEvents(items){
 $("events").innerHTML=items.length?items.slice(0,12).map(e=>`<div class="event"><i class="event-dot ${e.level}"></i><time>${fmtDate(e.created_at)}</time><div><b>${e.message}</b><small>Recorded by HEALOPS backend</small></div><em>${e.category}</em></div>`).join(""):'<div class="empty">No events yet.</div>';
}
function renderPolicies(p){["retry","fallback","rollback"].forEach(k=>{if($(k))$(k).checked=!!p[k]})}
async function updatePolicy(key,value){try{await api("/api/policies",{method:"PUT",body:JSON.stringify({[key]:value})});toast("Recovery policy saved");refresh()}catch(e){toast(e.message);refresh()}}
function openModal(data){
 state.incidentId=data.incident_id;
 $("modalTitle").textContent=data.title+" detected";
 $("modalText").textContent=`HEAL Engine detected an abnormal signal in ${data.service_name}. A persistent incident record has been created by the backend.`;
 $("cause").textContent=data.cause;$("confidence").textContent=data.confidence+"% CONFIDENCE";
 const lines=["Fault detected by service health probe","Probable cause evaluated using diagnostic rules",`Recovery policy selected: ${data.action}`,"Post-recovery health verification will be required"];
 $("steps").innerHTML=lines.map((x,i)=>`<div class="step"><i>${i+1}</i>${x}</div>`).join("");
 $("recoverBtn").disabled=false;$("recoverBtn").textContent="✧ Execute safe recovery";$("modal").classList.add("show");
}
async function simulate(scenario){
 try{const data=await api("/api/simulate",{method:"POST",body:JSON.stringify({scenario})});openModal(data);await refresh();toast(t("detected"));speak(t("detected"))}
 catch(e){toast(e.message)}
}
async function recover(){
 if(!state.incidentId){toast("No active incident selected");return}
 $("recoverBtn").disabled=true;$("recoverBtn").textContent="⟳ Recovering…";
 try{
  const result=await api(`/api/recover/${state.incidentId}`,{method:"POST",body:"{}"});
  $("modalTitle").textContent="Recovery successful";$("modalText").textContent=`${result.service} returned to Operational. Backend verification: ${result.verification}.`;
  $("cause").textContent=`Action: ${result.recovery_action}. Recovery record saved to SQLite.`;$("confidence").textContent="HEALTH CHECK PASSED";
  $("steps").innerHTML=["Incident identified and recovery policy checked","Safe recovery applied to isolated demo service","Backend health endpoint re-checked successfully","Incident marked Recovered and audit event stored"].map(x=>`<div class="step done"><i>✓</i>${x}</div>`).join("");
  $("recoverBtn").textContent="✓ Recovered";await refresh();toast(t("recovered"));speak(t("recovered"));
 }catch(e){toast(e.message);$("recoverBtn").disabled=false;$("recoverBtn").textContent="✧ Retry recovery"}
}
function speak(message){
 if(!("speechSynthesis" in window))return;
 const utter=new SpeechSynthesisUtterance(message);
 utter.lang={en:"en-IN",hi:"hi-IN",kn:"kn-IN",te:"te-IN",ja:"ja-JP"}[state.language]||"en-IN";
 window.speechSynthesis.cancel();window.speechSynthesis.speak(utter);
}
function setVoiceUI(listening){
 state.listening=listening;$("voiceStart").classList.toggle("listening",listening);$("voiceToggle").classList.toggle("listening",listening);
 $("voiceStart").textContent=listening?t("stop"):t("start");$("voiceStatus").textContent=listening?t("listening"):t("ready");
}
function voiceCommand(text){
 const q=text.toLowerCase();
 if(q.includes("health")||q.includes("स्वास्थ्य")||q.includes("ಹೆಲ್ತ್")||q.includes("ఆరోగ్య")||q.includes("ヘルス")){
  refresh();toast(t("check"));speak(t("check"));return;
 }
 if(q.includes("api")&&(q.includes("timeout")||q.includes("fail")||q.includes("failure")||q.includes("समस्या")||q.includes("ಸಮಸ್ಯೆ")||q.includes("障害"))){simulate("api");return}
 if(q.includes("database")||q.includes("ಡೇಟಾಬೇಸ್")||q.includes("डेटाबेस")||q.includes("データベース")){simulate("database");return}
 if(q.includes("resource")||q.includes("404")||q.includes("missing")||q.includes("फाइल")||q.includes("リソース")){simulate("resource");return}
 if(q.includes("recover")||q.includes("रिकवरी")||q.includes("ಮರುಪಡೆಯ")||q.includes("రికవరీ")||q.includes("復旧")){if(state.incidentId)recover();else{toast("No active incident to recover");speak("No active incident")};return}
 toast("Command not recognized. Try: check health, API timeout, database failure, or recover incident.");
}
function startVoice(){
 const SR=window.SpeechRecognition||window.webkitSpeechRecognition;
 if(!SR){toast("Voice recognition is not supported in this browser. Try the latest Chrome.");speak("Voice recognition is not supported in this browser.");return}
 if(state.recognition){try{state.recognition.stop()}catch{}}
 const r=new SR();state.recognition=r;r.lang={en:"en-IN",hi:"hi-IN",kn:"kn-IN",te:"te-IN",ja:"ja-JP"}[state.language]||"en-IN";r.interimResults=false;r.maxAlternatives=1;
 r.onstart=()=>setVoiceUI(true);r.onend=()=>setVoiceUI(false);
 r.onerror=e=>{setVoiceUI(false);toast("Voice input: "+e.error)};
 r.onresult=e=>{const heard=e.results[0][0].transcript;toast("Heard: "+heard);voiceCommand(heard)};
 try{r.start()}catch(e){setVoiceUI(false);toast("Could not start microphone: "+e.message)}
}
function applyLanguage(lang){
 state.language=lang;const d=dict[lang]||dict.en;
 $("mainHeading").textContent=d.heading;$("overviewHeading").textContent=d.overview;$("serviceHeading").textContent=d.services;$("simHeading").textContent=d.simulator;$("incidentHeading").textContent=d.incidents;$("policyHeading").textContent=d.policies;$("timelineHeading").textContent=d.timeline;$("voiceTitle").textContent=d.voiceTitle;$("voiceHelp").textContent=d.voiceHelp;
 $("voiceStatus").textContent=state.listening?d.listening:d.ready;$("voiceStart").textContent=state.listening?d.stop:d.start;
}
function applyTheme(theme){state.theme=theme;document.body.classList.remove("theme-light","theme-midnight","theme-vibrant");if(theme!=="aurora")document.body.classList.add("theme-"+theme);localStorage.setItem("healops-theme",theme)}
async function loadSites(){
 const list=$("siteList");if(!list)return;
 try{const sites=await api("/api/sites");if(!sites.length){list.innerHTML='<div class="empty"><b>No websites added yet</b>Add a URL above, then select Scan All.</div>';$("healthyMetric").innerHTML='—<small> / —</small>';$("healthyCaption").textContent="No scan data yet";return;}
 const healthy=sites.filter(x=>x.severity==="Healthy").length;$("healthyMetric").innerHTML=`${healthy}<small> / ${sites.length}</small>`;$("healthyCaption").textContent="Websites responding successfully";$("healthyMeter").style.width=(healthy/sites.length*100)+"%";$("serviceCount").textContent=`${healthy} / ${sites.length} HEALTHY`;
 list.innerHTML=sites.map(x=>`<div class="site-row"><div class="site-copy"><b>${escapeHtml(x.url)}</b><small>${x.checked_at?`HTTP ${x.status??"—"} · ${x.response_ms??"—"} ms · ${fmtDate(x.checked_at)}`:"Not scanned yet"}</small></div><span class="status ${x.severity==="Healthy"?"":x.severity==="Warning"?"warn":"bad"}">${x.severity||"Pending"}</span><button class="site-remove" data-remove="${x.id}" title="Remove website">×</button></div>`).join("");
 list.querySelectorAll("[data-remove]").forEach(b=>b.addEventListener("click",async()=>{try{await api(`/api/sites/${b.dataset.remove}`,{method:"DELETE"});await loadSites();toast("Website removed")}catch(e){toast(e.message)}}));
 }catch(e){list.innerHTML=`<div class="empty">${escapeHtml(e.message)}</div>`}
}
function escapeHtml(v){return String(v??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]))}
async function addWebsite(){const input=$("scanUrl"),btn=$("scanBtn"),url=input.value.trim();if(!url){toast("Enter a website URL");return}btn.disabled=true;btn.textContent="Adding…";try{await api("/api/sites",{method:"POST",body:JSON.stringify({url})});input.value="";await loadSites();toast("Website added. Press Scan All to check it.")}catch(e){toast(e.message)}finally{btn.disabled=false;btn.textContent="＋ Add website"}}
async function scanAll(){const btn=$("scanAllBtn"),out=$("scanResult");btn.disabled=true;btn.textContent="Scanning…";out.hidden=false;out.className="scan-result loading";out.textContent="Checking all added public websites…";try{const data=await api("/api/sites/scan-all",{method:"POST",body:"{}"});await loadSites();out.className="scan-result";out.textContent=data.count?`Scan complete: ${data.results.filter(x=>x.severity==="Healthy").length} healthy of ${data.count} websites. Results saved in SQLite.`:"No websites to scan. Add a URL first.";await refresh()}catch(e){out.className="scan-result problem";out.textContent=e.message}finally{btn.disabled=false;btn.textContent="↻ Scan All"}}
function init(){
 // Bind each simulator control directly after the page has loaded.
 document.querySelectorAll(".scenarios button[data-scenario]").forEach(button=>{
  button.type="button";
  button.addEventListener("click",event=>{
   event.preventDefault();
   event.stopPropagation();
   const scenario=button.getAttribute("data-scenario");
   button.disabled=true;
   simulate(scenario).finally(()=>{button.disabled=false});
  });
 });
 $("scanBtn").addEventListener("click",addWebsite);
 $("scanAllBtn").addEventListener("click",scanAll);
 $("scanUrl").addEventListener("keydown",e=>{if(e.key==="Enter")addWebsite()});
 $("recoverBtn").addEventListener("click",recover);
 $("closeModal").addEventListener("click",()=>{$("modal").classList.remove("show");state.incidentId=null});
 $("closeReport").addEventListener("click",()=>{$("modal").classList.remove("show");state.incidentId=null});
 $("modal").addEventListener("click",e=>{if(e.target===$("modal")){$("modal").classList.remove("show");state.incidentId=null}});
 $("checkBtn").addEventListener("click",async()=>{await refresh();toast(t("check"));speak(t("check"))});
 $("resetBtn").addEventListener("click",async()=>{if(!confirm("Reset all simulated services and clear demo incidents/events?"))return;try{await api("/api/reset",{method:"POST",body:"{}"});$("modal").classList.remove("show");state.incidentId=null;await refresh();toast("Demo reset — all services healthy")}catch(e){toast(e.message)}});
 ["retry","fallback","rollback"].forEach(k=>$(k).addEventListener("change",e=>updatePolicy(k,e.target.checked)));
 $("voiceStart").addEventListener("click",()=>state.listening?state.recognition?.stop():startVoice());
 $("voiceToggle").addEventListener("click",()=>state.listening?state.recognition?.stop():startVoice());
 $("languageSelect").addEventListener("change",e=>{applyLanguage(e.target.value);toast("Language changed to "+e.target.options[e.target.selectedIndex].text)});
 $("themeSelect").addEventListener("change",e=>{applyTheme(e.target.value);toast("Dashboard theme updated")});
 const saved=localStorage.getItem("healops-theme")||"aurora";$("themeSelect").value=saved;applyTheme(saved);
 applyLanguage("en");
 // Show a useful diagnostic if JS is running and controls are wired.
 document.documentElement.dataset.healopsJs="ready";
 refresh();setInterval(()=>{api("/api/sites").then(loadSites).catch(()=>{});},30000);
}
window.addEventListener("error",e=>{console.error("HEALOPS UI error:",e.message);toast("UI error: "+e.message)});
if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",init);else init();
})();