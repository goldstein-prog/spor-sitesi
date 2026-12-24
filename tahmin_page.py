"""'Kim kazanır?' tahmin oyunu sayfası (/tr/tahmin/).

Sunucu: Supabase (config.json -> "tahmin": url, key). Giriş Google ile; tahminler, puanlar ve sıralama veritabanında.
Kurallar veritabanında zorlanır (RLS): tahmin sadece maç başlamadan verilir/değiştirilir, puanı sadece sunucu yazar.
Maç listesi sitenin api/v1/maclar.json dosyasından saatlik eşitlenir (Supabase Edge Function "sync-matches").
Puan: doğru tahmin = round(1 / modelin o sonuca verdiği ihtimal), 1-10 arası; yanlış 0.
config "public": false iken sayfa menüde yok ve arama motorlarına kapalı (deneme).
"""
import json

CSS = """<style>
.th-top{display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap}
.th-btn{border:0;border-radius:10px;padding:10px 14px;font-weight:700;cursor:pointer;background:var(--brand);color:#fff;font:inherit;font-weight:700}
.th-btn.g{background:#fff;color:#1f1f1f;border:1px solid var(--line);display:inline-flex;align-items:center;gap:8px}
.th-btn.l{background:transparent;color:var(--muted);border:1px solid var(--line);padding:6px 10px;font-weight:600}
.th-m{padding:10px 0;border-bottom:1px solid var(--line)}
.th-m .tt{display:flex;justify-content:space-between;font-size:13px;color:var(--muted);margin-bottom:6px}
.th-picks{display:grid;grid-template-columns:1fr 1fr 1fr;gap:6px}
.th-picks button{border:1px solid var(--line);background:var(--panel);border-radius:9px;padding:8px 4px;cursor:pointer;font:inherit;color:var(--text);display:flex;flex-direction:column;align-items:center;gap:2px;min-width:0}
.th-picks button b{font-weight:700;font-size:14px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;max-width:100%}
.th-picks button small{font-size:11.5px;color:var(--muted)}
.th-picks button.on{border-color:var(--brand);background:var(--brand);color:#fff}.th-picks button.on small{color:#fff}
.th-picks button:disabled{opacity:.55;cursor:default}
.th-crowd{font-size:11.5px;color:var(--muted);margin-top:4px}
.th-day{font-weight:700;margin:14px 0 2px}
.th-lb{width:100%;border-collapse:collapse}.th-lb td{padding:7px 4px;border-bottom:1px solid var(--line)}.th-lb td.r{text-align:right;font-weight:700}
.th-lb a.rp{font-size:11.5px;color:var(--muted);margin-left:6px;text-decoration:none}.th-lb a.rp:hover{text-decoration:underline}
.th-cons{font-size:13.5px;margin:6px 0 10px}.th-cons label{display:flex;gap:8px;align-items:flex-start;margin:4px 0}.th-cons input{margin-top:3px}.th-cons .h{font-size:11.5px;font-weight:700;text-transform:uppercase;letter-spacing:.03em;color:var(--muted);margin-top:8px}
.th-res{display:flex;justify-content:space-between;padding:7px 0;border-bottom:1px solid var(--line);font-size:14px}
.th-res .p{font-weight:700}.th-res .p.z{color:var(--muted);font-weight:400}
.th-stat{display:flex;gap:10px;flex-wrap:wrap}.th-stat div{flex:1;min-width:90px;background:var(--bg);border-radius:10px;padding:10px;text-align:center}
.th-stat b{display:block;font-size:22px}.th-stat small{color:var(--muted)}
.th-err{color:#b3261e;font-size:14px}
</style>"""

GLOGO = ('<svg width="18" height="18" viewBox="0 0 48 48" aria-hidden="true"><path fill="#FFC107" d="M43.6 20.5H42V20H24v8h11.3C33.7 32.7 29.3 36 24 36c-6.6 0-12-5.4-12-12s5.4-12 12-12c3.1 0 5.9 1.2 8 3.1l5.7-5.7C34 6.1 29.3 4 24 4 12.9 4 4 12.9 4 24s8.9 20 20 20 20-8.9 20-20c0-1.3-.1-2.4-.4-3.5z"/>'
         '<path fill="#FF3D00" d="M6.3 14.7l6.6 4.8C14.7 15.1 19 12 24 12c3.1 0 5.9 1.2 8 3.1l5.7-5.7C34 6.1 29.3 4 24 4 16.3 4 9.7 8.3 6.3 14.7z"/>'
         '<path fill="#4CAF50" d="M24 44c5.2 0 9.9-2 13.4-5.2l-6.2-5.2C29.2 35.1 26.7 36 24 36c-5.3 0-9.7-3.3-11.3-8l-6.5 5C9.5 39.6 16.2 44 24 44z"/>'
         '<path fill="#1976D2" d="M43.6 20.5H42V20H24v8h11.3c-.8 2.2-2.2 4.2-4.1 5.6l6.2 5.2C37 39.2 44 34 44 24c0-1.3-.1-2.4-.4-3.5z"/></svg>')

JS = r"""
(function(){
const C=window.TH, sb=supabase.createClient(C.url,C.key,{auth:{persistSession:true,detectSessionInUrl:true,flowType:'pkce'}});
const $=s=>document.querySelector(s), esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const club=s=>C.clubs[s]||s, lg=s=>C.leagues[s]||['',s];
const DAYS=['Pazar','Pazartesi','Salı','Çarşamba','Perşembe','Cuma','Cumartesi'], MON=['Ocak','Şubat','Mart','Nisan','Mayıs','Haziran','Temmuz','Ağustos','Eylül','Ekim','Kasım','Aralık'];
const dlab=d=>d.getDate()+' '+MON[d.getMonth()]+' '+DAYS[d.getDay()], hm=d=>d.toLocaleTimeString('tr-TR',{hour:'2-digit',minute:'2-digit'});
const pts=p=>Math.max(1,Math.min(10,Math.round(1/Math.max(p||0.33,0.1))));
let user=null, picks={};
// Uygunsuz takma ad süzgeci (kaba ilk eleme; bildirilen adlar ayrıca elle incelenir).
const BAD=['siktir','sikerim','sikik','amina','amına','aminı','amını','amcik','amcık','orospu','oruspu','yarrak','yarak','pezevenk','kahpe','ibne','gavat','yavşak','yavsak','şerefsiz','serefsiz','fuck','shit','bitch'];
const BADW=['amk','aq','sik','göt','got','piç','pic','oç','oc','mk'];
function badNick(n){const t=n.toLocaleLowerCase('tr').replace(/0/g,'o').replace(/1/g,'i').replace(/3/g,'e').replace(/4/g,'a').replace(/\$/g,'s');
  const flat=t.replace(/[^a-zçğıöşü]/g,''); return BAD.some(w=>flat.includes(w))||t.split(/[^a-zçğıöşü]+/).some(w=>BADW.includes(w));}
function err(m){$('#th-msg').innerHTML='<p class="th-err">'+esc(m)+'</p>';}
async function login(){const rd=$('#th-read'), ok=$('#th-ok');
  if(!rd||!rd.checked){err('Giriş için önce aydınlatma metnini okuduğunu işaretle.'); if(rd) rd.scrollIntoView({block:'center'}); return;}
  if(!ok||!ok.checked){err('Tahmin oyunu verileri Almanya\'daki sunucuda tutulduğu için giriş yapmak bu aktarıma açık rızanı gerektiriyor.'); ok&&ok.scrollIntoView({block:'center'}); return;}
  const {error}=await sb.auth.signInWithOAuth({provider:'google',options:{redirectTo:location.origin+location.pathname}}); if(error) err('Giriş açılamadı: '+error.message);}
async function logout(){await sb.auth.signOut(); location.reload();}
async function delAcc(){ if(!confirm('Hesabın ve tüm tahminlerin kalıcı olarak silinecek. Emin misin?')) return;
  const {error}=await sb.rpc('delete_my_account'); if(error) return err('Silinemedi: '+error.message); await sb.auth.signOut(); location.reload();}
async function saveNick(ev){ev.preventDefault(); const n=$('#th-nick').value.trim();
  if(badNick(n)) return err('Bu takma ad uygun değil, başka bir tane seç.');
  const {error}=await sb.from('profiles').upsert({id:user.id,nickname:n});
  if(error) return err(/duplicate|unique/i.test(error.message)?'Bu takma ad alınmış, başka bir tane dene.':'Takma ad 3-20 karakter olmalı; harf, rakam, boşluk, nokta, tire ve alt çizgi kullanılabilir.');
  render();}
async function pick(mid,p,btn){ if(!user) return login();
  const prev=picks[mid]; picks[mid]=p; paintRow(mid);
  const {error}=await sb.from('predictions').upsert({user_id:user.id,match_id:mid,pick:p,updated_at:new Date().toISOString()});
  if(error){picks[mid]=prev; paintRow(mid); err('Kaydedilemedi: maç başlamış olabilir.');}}
function paintRow(mid){document.querySelectorAll('[data-m="'+mid+'"] button').forEach(b=>b.classList.toggle('on',picks[mid]===b.dataset.p));}
async function loadMatches(){
  const now=new Date(), until=new Date(now.getTime()+3*864e5);
  const {data,error}=await sb.from('matches').select('id,league,home,away,kickoff,p_home,p_draw,p_away').gt('kickoff',now.toISOString()).lt('kickoff',until.toISOString()).eq('completed',false).order('kickoff').limit(200);
  if(error) return '<p class="th-err">Maçlar yüklenemedi.</p>';
  if(!data.length) return '<p class="muted">Önümüzdeki 3 günde maç yok.</p>';
  const ids=data.map(m=>m.id), crowd={};
  const cr=await sb.rpc('pick_counts',{mids:ids}); (cr.data||[]).forEach(r=>{(crowd[r.match_id]=crowd[r.match_id]||{})[r.pick]=r.n;});
  if(user){const {data:mine}=await sb.from('predictions').select('match_id,pick').in('match_id',ids); (mine||[]).forEach(r=>picks[r.match_id]=r.pick);}
  const dk=m=>{const d=new Date(m.kickoff);return d.getFullYear()*1e4+d.getMonth()*100+d.getDate();};
  data.sort((a,b)=>dk(a)-dk(b)||(C.order[a.league]??99)-(C.order[b.league]??99)||a.kickoff.localeCompare(b.kickoff));
  let h='',cur='';
  for(const m of data){const d=new Date(m.kickoff); if(d.toDateString()!==cur){cur=d.toDateString(); h+='<div class="th-day">'+dlab(d)+'</div>';}
    const c=crowd[m.id]||{}, tot=(c['1']||0)+(c['X']||0)+(c['2']||0), L=lg(m.league);
    const b=(p,name,pr)=>'<button type="button" data-p="'+p+'"'+(picks[m.id]===p?' class="on"':'')+'><b>'+esc(name)+'</b><small>+'+pts(pr)+' puan</small></button>';
    h+='<div class="th-m" data-m="'+esc(m.id)+'"><div class="tt"><span>'+L[0]+' '+esc(L[1])+'</span><span>'+hm(d)+'</span></div><div class="th-picks">'
      +b('1',club(m.home),m.p_home)+b('X','Beraberlik',m.p_draw)+b('2',club(m.away),m.p_away)+'</div>'
      +(tot?'<div class="th-crowd">'+tot+' tahmin: %'+Math.round(100*(c['1']||0)/tot)+' · %'+Math.round(100*(c['X']||0)/tot)+' · %'+Math.round(100*(c['2']||0)/tot)+'</div>':'')+'</div>';}
  return h;}
async function loadMine(){
  const {data}=await sb.from('predictions').select('pick,points,matches(home,away,hs,aws,kickoff)').not('points','is',null).order('updated_at',{ascending:false}).limit(20);
  const {data:all}=await sb.from('predictions').select('points').not('points','is',null);
  const tot=(all||[]).reduce((s,r)=>s+r.points,0), ok=(all||[]).filter(r=>r.points>0).length, n=(all||[]).length;
  let h='<div class="th-stat"><div><b>'+tot+'</b><small>puan</small></div><div><b>'+ok+'/'+n+'</b><small>doğru</small></div><div><b>'+(n?Math.round(100*ok/n):0)+'%</b><small>isabet</small></div></div>';
  for(const r of (data||[])){const m=r.matches; if(!m) continue; const pl={'1':club(m.home),'X':'Beraberlik','2':club(m.away)}[r.pick];
    h+='<div class="th-res"><span>'+esc(club(m.home))+' '+m.hs+'-'+m.aws+' '+esc(club(m.away))+'<br><small class="muted">Tahminin: '+esc(pl)+'</small></span><span class="p'+(r.points?'':' z')+'">'+(r.points?'+'+r.points:'0')+'</span></div>';}
  return h;}
async function loadBoard(){
  const {data,error}=await sb.rpc('leaderboard',{lim:50});
  if(error) return '<p class="th-err">Sıralama yüklenemedi.</p>';
  if(!data.length) return '<p class="muted">Henüz puanlanan tahmin yok. İlk maçlar bitince sıralama burada görünecek.</p>';
  return '<table class="th-lb">'+data.map(r=>'<tr><td>'+r.rank+'.</td><td>'+esc(r.nickname)+(C.report?'<a class="rp" href="'+esc(C.report+encodeURIComponent(r.nickname))+'" target="_blank" rel="noopener" title="Bu takma adı uygunsuz bulursan bize bildir">Bildir</a>':'')+'</td><td class="muted">'+r.correct+'/'+r.total+'</td><td class="r">'+r.points+'</td></tr>').join('')+'</table>';}
async function render(){
  const {data:{session}}=await sb.auth.getSession(); user=session?session.user:null;
  let prof=null;
  if(user){const {data}=await sb.from('profiles').select('nickname').eq('id',user.id).maybeSingle(); prof=data;}
  $('#th-acct').innerHTML=user?(prof?'<span>'+esc(prof.nickname)+'</span> <button class="th-btn l" id="th-out">Çıkış</button>':'<button class="th-btn l" id="th-out">Çıkış</button>')
    :'<button class="th-btn g" id="th-in">'+C.glogo+'Google ile giriş</button>';
  if(user&&!prof){$('#th-main').innerHTML='<section class="card"><h2>Takma adını seç</h2><p class="muted">Sıralamada sadece takma adın görünür; adın ve e-postan gösterilmez.</p><form id="th-nf"><input id="th-nick" maxlength="20" minlength="3" required placeholder="ör. Krampon10" style="width:100%;padding:10px;border:1px solid var(--line);border-radius:9px;font:inherit;margin:6px 0 10px"><button class="th-btn">Kaydet</button></form></section>';
    $('#th-nf').onsubmit=saveNick;}
  else{
    $('#th-main').innerHTML='<section class="card"><h2>Önümüzdeki maçlar</h2>'+(user?'':'<p class="muted">Tahmin yapmak için Google ile giriş yap.</p><div class="th-cons"><div class="h">Aydınlatma</div><label><input type="checkbox" id="th-read"><span><a href="'+C.priv+'">Aydınlatma metnini (gizlilik politikası)</a> okudum ve anladım.</span></label><div class="h">Açık rıza</div><label><input type="checkbox" id="th-ok"><span>Tahmin oyunu için Google hesap bilgilerimin (kimlik, e-posta, ad) ve tahminlerimin yurt dışında, Supabase\'in Almanya\'daki sunucularında saklanmasına açık rıza veriyorum. Rızamı istediğim an hesabımı silerek geri alabilirim.</span></label></div><button class="th-btn g" id="th-in2">'+C.glogo+'Google ile giriş</button>')+'<div id="th-ms"><p class="muted">Yükleniyor…</p></div></section>'
      +(user?'<section class="card"><h2>Sonuçlarım</h2><div id="th-mine"><p class="muted">Yükleniyor…</p></div></section>':'')
      +'<section class="card"><h2>Sıralama</h2><div id="th-lb"><p class="muted">Yükleniyor…</p></div></section>'
      +(user?'<p class="muted" style="text-align:center"><button class="th-btn l" id="th-del">Hesabımı ve tahminlerimi sil</button></p>':'');
    $('#th-ms').innerHTML=await loadMatches();
    document.querySelectorAll('.th-m').forEach(r=>r.querySelectorAll('button').forEach(b=>b.onclick=()=>pick(r.dataset.m,b.dataset.p,b)));
    if(user) $('#th-mine').innerHTML=await loadMine();
    $('#th-lb').innerHTML=await loadBoard();
    if(user) $('#th-del').onclick=delAcc;}
  const i=$('#th-in'),i2=$('#th-in2'),o=$('#th-out'); if(i2) i2.onclick=login; if(i) i.onclick=login; if(o) o.onclick=logout;}
sb.auth.onAuthStateChange((ev)=>{if(ev==='SIGNED_IN'&&location.search.includes('code=')) history.replaceState(null,'',location.pathname);});
render().catch(e=>err('Bir hata oluştu: '+e.message));
})();
"""


def render(ctx):
    cfg = ctx["config"].get("tahmin")
    if not cfg:
        return False
    leagues, write, link = ctx["leagues"], ctx["write"], ctx["link"]
    clubs = {c["slug"]: c["name"] for lg in leagues for c in lg["clubs"]}
    lgs = {lg["id"]: [lg["flag"], lg["short"]] for lg in leagues}
    order = {lg["id"]: i for i, lg in enumerate(leagues)}
    fb = ctx.get("fb_link")
    report = fb("Diğer", "Takma ad şikayeti: ") if fb else None  # takma ad sonuna JS'te eklenir (ilgili alanı son parametre)
    th = {"url": cfg["url"], "key": cfg["key"], "clubs": clubs, "leagues": lgs, "order": order, "glogo": GLOGO, "priv": link("gizlilik"),
          "report": report}
    body = (CSS + "<div class='th-top'><h1>Kim kazanır?</h1><div id='th-acct'></div></div>"
            "<p class='muted'>Maçların sonucunu tahmin et, doğru bildikçe puan topla. Sürprizi bilen daha çok kazanır: "
            "puan, Kramponomi modelinin o sonuca verdiği ihtimale göre 1 ile 10 arasında. Tahmin maç başlayana kadar değiştirilebilir. "
            "Para ya da bahis yok; oyun ücretsiz. "
            f"<a href='{link('nasil-hesapliyoruz')}#mac'>Kazanma ihtimali nasıl hesaplanıyor?</a></p>"
            "<div id='th-msg'></div><div id='th-main'><p class='muted'>Yükleniyor…</p></div>"
            f"<script src='{ctx['BASE']}/assets/vendor/supabase-2.45.4.min.js'></script>"
            "<script>window.TH=" + json.dumps(th, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + ";</script>"
            "<script>" + JS + "</script>")
    write(["tahmin"], "Kim Kazanır? Maç Tahmin Oyunu",
          "Maç sonuçlarını tahmin et, puan topla, sıralamada yerini al. Ücretsiz, bahis yok.",
          body, [("Kim kazanır?", None)], noindex=not cfg.get("public"))
    return bool(cfg.get("public"))
