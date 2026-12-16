/* ══════════════════════════════════════════════════════════════
   14-mailbox.js — 우편함 (v217)
   [사용자 지시] "상단 구석의 미션과 보상 버튼을 카드뽑기와 우편함, 리더보드로 대체 …
                 우편함은 운영진이 유저에게 메시지나 알림, 아이템 선물을 보낼 때 사용.
                 그에 맞는 데이터 구조를 만들어 둘 것."
   ──────────────────────────────────────────────────────────────
   데이터 모델 — MailItem (docs/MAILBOX.md 에 JSON 예시와 '운영진이 보내는 방법')
     { ver:1, id, type:'notice'|'message'|'gift', from, title, body,
       sentAt(ISO 8601 +09:00), expiresAt(ISO|null),
       attachments:[{kind:'points'|'tickets'|'card'|'stadium'|'adcard', id?, qty?}],
       audience:{all:true}|{users:[…]}|{segment:'…'}, pinned }
   상태 — G.mail = { read:[id], claimed:[id], deleted:[id], seenAt }  (세이브는 02-state.js 가 연결)
   흐름 — 피드(MAIL_FEED 시드 + Api.fetchMail / ingest 로 들어온 원격 피드) 는 메모리에,
          읽음/수령/삭제는 G.mail 에. 선물 지급은 Api.claimMail(LocalBackend) 만 한다.
   ※ 클래식 스크립트다. 전역 Mailbox / openMailbox 를 노출한다.
   ══════════════════════════════════════════════════════════════ */

/* ── 정적 피드(시드). 운영 서버가 생기면 GET /mail 응답이 ingest() 로 합쳐진다. ── */
const MAIL_FEED = [
  {
    ver:1, id:'m-2026-10-open-gift', type:'gift', from:'운영진',
    title:'콜업나인 오픈 기념 선물',
    body:'콜업나인을 찾아 주셔서 감사합니다!\n오픈을 기념해 포인트 1,000과 대전권 3장을 보내 드립니다.\n'
       + '아래 [받기] 버튼을 누르면 바로 지급됩니다.',
    sentAt:'2026-10-01T10:00:00+09:00', expiresAt:null,
    attachments:[ {kind:'points', qty:1000}, {kind:'tickets', qty:3} ],
    audience:{all:true}, pinned:true,
  },
  {
    ver:1, id:'m-2026-10-season-notice', type:'notice', from:'운영진',
    title:'베타 시즌 안내',
    body:'베타 시즌 1 이 열렸습니다.\n'
       + '· 기간: 2026.10.01 ~ 2026.12.31 (3개월, 매일 04:00 기준)\n'
       + '· 미션 > 시즌 탭에서 시즌 업적 19개를 확인할 수 있습니다.\n'
       + '· 시즌 완주 보상: 10,000P + 선출 카드 1장\n'
       + '· 받지 않은 보상은 다음 시즌 시작 전까지 수령할 수 있습니다.',
    sentAt:'2026-10-01T09:30:00+09:00', expiresAt:null,
    attachments:[], audience:{all:true}, pinned:false,
  },
  {
    ver:1, id:'m-2026-10-hello', type:'message', from:'운영진',
    title:'운영진 인사',
    body:'안녕하세요, 콜업나인 운영진입니다.\n'
       + '엠팍 여러분의 야구 이야기가 카드가 되는 게임을 만들고 있습니다.\n'
       + '불편한 점이나 바라는 점은 언제든 게시판으로 알려 주세요. 즐거운 시즌 되세요!',
    sentAt:'2026-10-01T09:00:00+09:00', expiresAt:null,
    attachments:[], audience:{all:true}, pinned:false,
  },
];
const MAIL_TYPES = ['notice','message','gift'];
const MAIL_ATTACH_KINDS = ['points','tickets','card','stadium','adcard'];

/* ── 검증 — 깨진 항목은 콘솔 경고와 함께 버린다(화면이 죽는 것보다 한 통 안 보이는 쪽이 낫다) ── */
function mailValidate(it){
  const bad = (why)=>{ console.warn('[mailbox] 우편 항목을 버립니다 —', why, it && it.id); return null; };
  if(!it || typeof it!=='object') return bad('객체가 아님');
  if(typeof it.id!=='string' || !it.id) return bad('id 없음');
  if(!/^[A-Za-z0-9_.:-]{1,64}$/.test(it.id)) return bad('id 문자 불량(영문·숫자·_ . : - 만)');   // v217c [검토] 인라인 onclick·querySelector 에 그대로 들어간다
  if(MAIL_TYPES.indexOf(it.type) < 0) return bad('type 불명');
  if(typeof it.title!=='string' || !it.title) return bad('title 없음');
  if(typeof it.body!=='string') return bad('body 없음');
  if(!isFinite(Date.parse(it.sentAt))) return bad('sentAt 파싱 실패');
  if(it.expiresAt && !isFinite(Date.parse(it.expiresAt))) return bad('expiresAt 파싱 실패');
  const atts = Array.isArray(it.attachments) ? it.attachments : [];
  for(const a of atts){
    if(!a || MAIL_ATTACH_KINDS.indexOf(a.kind) < 0) return bad('attachment kind 불명');
    if(a.kind==='points' || a.kind==='tickets'){ if(!(typeof a.qty==='number' && a.qty > 0)) return bad(a.kind+' qty 불량'); }
    else if(a.kind==='card'){ if(!(typeof knownCardId==='function' && knownCardId(a.id))) return bad('존재하지 않는 카드 '+a.id); }
    else if(a.kind==='stadium'){ if(!(typeof STADIUMS!=='undefined' && STADIUMS[a.id])) return bad('존재하지 않는 구장 '+a.id); }
    else if(a.kind==='adcard'){ if(!(typeof teamById==='function' && teamById(a.id))) return bad('존재하지 않는 구단 '+a.id); }
  }
  return {
    ver: it.ver || 1, id: it.id, type: it.type,
    from: (typeof it.from==='string' && it.from) ? it.from : '운영진',
    title: it.title, body: it.body,
    sentAt: it.sentAt, expiresAt: it.expiresAt || null,
    attachments: atts.map(a=>({kind:a.kind, id:a.id, qty:a.qty})),
    audience: (it.audience && typeof it.audience==='object') ? it.audience : {all:true},
    pinned: !!it.pinned,
  };
}

const _mailItems = new Map();      // id → MailItem (검증 통과분)
let _mailSeeded = false;
let _mailOpenId = null;            // 펼쳐 둔 우편

function mailEsc(s){ return String(s==null?'':s).replace(/[&<>"']/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
function mailNow(){ return (typeof Api!=='undefined' && Api.now) ? Api.now() : Date.now(); }
function mailRelDate(iso){
  const t = Date.parse(iso); if(!isFinite(t)) return '';
  const diff = mailNow() - t;
  if(diff < 60*1000) return '방금';
  if(diff < 3600*1000) return Math.floor(diff/60000)+'분 전';
  if(diff < 24*3600*1000) return Math.floor(diff/3600000)+'시간 전';
  if(diff < 7*24*3600*1000) return Math.floor(diff/86400000)+'일 전';
  const d = new Date(t);
  return d.getFullYear()+'.'+String(d.getMonth()+1).padStart(2,'0')+'.'+String(d.getDate()).padStart(2,'0');
}
/* 만료 문구 — 남은 기간. mailRelDate 는 과거 전용(now - t)이라 미래 시각을 주면 '방금' 이 나온다. */
function mailExpireText(iso){
  const t = Date.parse(iso); if(!isFinite(t)) return '';
  const left = t - mailNow();
  if(left <= 0) return '만료';
  if(left < 3600*1000) return Math.max(1, Math.floor(left/60000))+'분 뒤 만료';
  if(left < 24*3600*1000) return Math.floor(left/3600000)+'시간 뒤 만료';
  const d = new Date(t);
  return d.getFullYear()+'.'+String(d.getMonth()+1).padStart(2,'0')+'.'+String(d.getDate()).padStart(2,'0')+' 까지';
}
/* 첨부 요약 — "포인트 1,000 · 대전권 3 · 카드 …" */
function mailAttachText(it){
  return (it.attachments||[]).map(a=>{
    if(a.kind==='points')  return '포인트 '+(a.qty|0).toLocaleString();
    if(a.kind==='tickets') return '대전권 '+(a.qty|0);
    if(a.kind==='card'){ const c = (typeof findCard==='function') ? findCard(a.id) : null; return '카드 '+(c ? c.name : a.id); }
    if(a.kind==='stadium'){ const s = (typeof STADIUMS!=='undefined') ? STADIUMS[a.id] : null; return '구장 '+(s ? s.name : a.id); }
    if(a.kind==='adcard'){ const t = (typeof teamById==='function') ? teamById(a.id) : null; return 'AD카드 '+(t ? t.name : a.id); }
    return a.kind;
  }).join(' · ');
}

const Mailbox = {
  /* G.mail 을 늦게 만든다(구 세이브에는 없다). */
  state(){
    let m = G.mail;
    if(!m || typeof m!=='object') m = G.mail = { read:[], claimed:[], deleted:[], seenAt:null };
    ['read','claimed','deleted'].forEach(k=>{ if(!Array.isArray(m[k])) m[k] = []; });
    if(!('seenAt' in m)) m.seenAt = null;
    return m;
  },
  _seed(){
    if(_mailSeeded) return;
    _mailSeeded = true;
    MAIL_FEED.forEach(it=>{ const v = mailValidate(it); if(v) _mailItems.set(v.id, v); });
  },
  /* 원격 피드 병합 — id 기준. 같은 id 는 새 내용으로 덮어쓴다(운영진 수정 반영). 유효 항목 수를 돌려준다. */
  ingest(items){
    Mailbox._seed();
    let n = 0;
    (Array.isArray(items) ? items : []).forEach(it=>{ const v = mailValidate(it); if(v){ _mailItems.set(v.id, v); n++; } });
    return n;
  },
  get(id){ Mailbox._seed(); return _mailItems.get(id) || null; },
  isExpired(it){ return !!(it && it.expiresAt && Date.parse(it.expiresAt) <= mailNow()); },
  /* 보이는 목록 — 삭제·만료 제외, 고정 먼저, 그다음 최신순 */
  list(){
    Mailbox._seed();
    const st = Mailbox.state();
    return [..._mailItems.values()]
      .filter(it=>st.deleted.indexOf(it.id) < 0 && !Mailbox.isExpired(it))
      .sort((a,b)=>(b.pinned?1:0)-(a.pinned?1:0) || (Date.parse(b.sentAt)-Date.parse(a.sentAt)) || String(a.id).localeCompare(String(b.id)));
  },
  isRead(id){ return Mailbox.state().read.indexOf(id) >= 0; },
  isClaimed(id){ return Mailbox.state().claimed.indexOf(id) >= 0; },
  hasGift(it){ return !!(it && it.attachments && it.attachments.length); },   // v217c [검토] 첨부가 있으면 type 과 무관하게 받을 수 있다(조용한 유실 방지)
  /* 배지 = 안 읽은 우편 + 안 받은 선물(한 통은 한 번만 센다) */
  badgeCount(){
    return Mailbox.list().filter(it=>!Mailbox.isRead(it.id) || (Mailbox.hasGift(it) && !Mailbox.isClaimed(it.id))).length;
  },
  unreadCount(){ return Mailbox.list().filter(it=>!Mailbox.isRead(it.id)).length; },
  /* 한 통 펼치기(읽음 처리) / 다시 누르면 접기 */
  open(id){
    const it = Mailbox.get(id); if(!it) return;
    const st = Mailbox.state();
    if(st.read.indexOf(id) < 0){ st.read.push(id); if(typeof markSave==='function') markSave(); }
    _mailOpenId = (_mailOpenId === id) ? null : id;
    Mailbox.render();
    if(typeof LB!=='undefined' && LB.render && document.getElementById('s-lobby')) { try{ LB.render(); }catch(e){ /* 로비가 없으면 배지는 다음 진입에 맞는다 */ } }
  },
  /* 선물 수령 — 판정·지급은 Api.claimMail(LocalBackend) 가 한다. Promise<응답> */
  claim(id){
    const it = Mailbox.get(id);
    if(!it){ gameToast('우편함', '우편을 찾을 수 없습니다.', '#ff6b6b'); return Promise.resolve(null); }
    const row = document.querySelector('#ml-wrap .ml-row[data-mail="'+id+'"]');
    const btn = row ? row.querySelector('.ml-claim') : null;
    if(btn) btn.disabled = true;
    return Api.claimMail(id).then(r=>{
      if(!r.ok){
        if(r.code==='ALREADY_CLAIMED'){
          // 이미 받은 선물 — 버튼을 되살리지 않는다(v217 QA M3). 로컬 claimed 에 없으면(원격 거절) 받아 적고 상태대로 다시 그린다.
          const st = Mailbox.state();
          if(st.claimed.indexOf(id) < 0){ st.claimed.push(id); if(typeof markSave==='function') markSave(); }
          Mailbox.render();
          gameToast('우편함', r.message, '#7a90b0');
          return r;
        }
        if(btn) btn.disabled = false;
        if(r.code!=='IN_FLIGHT') gameToast('우편함', r.message, '#ff6b6b');
        return r;
      }
      const st = Mailbox.state();
      if(st.read.indexOf(id) < 0) st.read.push(id);
      saveGame();
      const got = r.data || {};
      return playClaimFx(row).then(()=>{   // v220: 롤백(v218 연출)
        const rows = [];
        if(got.points)  rows.push({label:'포인트', value:'+ '+(got.points|0).toLocaleString()+' P'});
        if(got.tickets) rows.push({label:'대전권', value:'+ '+got.tickets});
        (got.granted||[]).forEach(g=>{
          if(g.kind==='card')    rows.push({label:'카드',   value:mailEsc(g.name || g.id)});
          if(g.kind==='stadium') rows.push({label:'구장',   value:mailEsc(g.name || g.id)});
          if(g.kind==='adcard')  rows.push({label:'AD카드', value:mailEsc(g.name || g.id)});
        });
        openRewardModal('우편 선물', 'assets/icon-reward.png', rows, mailEsc(it.title));   // v217c [검토] 모달은 innerHTML — 피드 문자열은 이스케이프
        Mailbox.render();
        if(typeof updateLobby==='function') updateLobby();
        return r;
      });
    }).catch(e=>{ if(btn) btn.disabled = false; console.warn('[mailbox] claim 실패', e); return null; });
  },
  /* 삭제 — 읽은 우편만, 선물은 받은 뒤에만. 성공하면 true */
  remove(id){
    const it = Mailbox.get(id); if(!it) return false;
    if(!Mailbox.isRead(id)) return false;
    if(Mailbox.hasGift(it) && !Mailbox.isClaimed(id)){ gameToast('우편함', '선물을 먼저 받은 뒤 삭제할 수 있습니다.', '#7a90b0'); return false; }
    const st = Mailbox.state();
    if(st.deleted.indexOf(id) < 0) st.deleted.push(id);
    if(_mailOpenId === id) _mailOpenId = null;
    saveGame();
    Mailbox.render();
    if(typeof updateLobby==='function') updateLobby();
    return true;
  },
  rowHTML(it){
    const read = Mailbox.isRead(it.id), gift = Mailbox.hasGift(it), claimed = Mailbox.isClaimed(it.id);
    const open = (_mailOpenId === it.id);
    const canDelete = read && (!gift || claimed);
    const icon = it.type==='gift'    ? '<img class="ml-ico" src="assets/icon-reward.png" alt="">'
               : it.type==='message' ? '<img class="ml-ico" src="assets/icon-mailbox.webp" alt="">'
               :                       '<span class="ml-ico ml-pill">공지</span>';
    const att = gift ? mailAttachText(it) : '';
    return '<li class="ml-row '+it.type+(read?'':' unread')+(open?' open':'')+(gift&&!claimed?' giftwait':'')+'" data-mail="'+mailEsc(it.id)+'">'
      +   '<button type="button" class="ml-main" onclick="Mailbox.open(\''+mailEsc(it.id)+'\')" aria-expanded="'+(open?'true':'false')+'">'
      +     icon
      +     '<span class="ml-tx">'
      +       '<strong class="ml-title">'+(it.pinned?'<i class="ml-pin" title="고정">📌</i>':'')+mailEsc(it.title)+'</strong>'
      +       '<small class="ml-meta">'+mailEsc(it.from)+' · '+mailRelDate(it.sentAt)
      +         (it.expiresAt ? ' · '+mailExpireText(it.expiresAt) : '')+'</small>'
      +       (att ? '<small class="ml-att">'+mailEsc(att)+(claimed?' <b>수령 완료</b>':'')+'</small>' : '')
      +     '</span>'
      +     '<i class="ml-dot" '+(read?'hidden':'')+'></i>'
      +     '<span class="ml-chev" aria-hidden="true">'+(open?'▲':'▼')+'</span>'
      +   '</button>'
      +   '<div class="ml-body" '+(open?'':'hidden')+'>'
      +     '<p class="ml-text">'+mailEsc(it.body).replace(/\n/g,'<br>')+'</p>'
      +     '<div class="ml-acts">'
      +       (gift ? '<button type="button" class="ml-btn ml-claim" '+(claimed?'disabled':'')+' onclick="Mailbox.claim(\''+mailEsc(it.id)+'\')">'+(claimed?'수령 완료':'받기')+'</button>' : '')
      +       '<button type="button" class="ml-btn ml-del" '+(canDelete?'':'disabled')+' onclick="Mailbox.remove(\''+mailEsc(it.id)+'\')">삭제</button>'
      +     '</div>'
      +   '</div>'
      + '</li>';
  },
  render(){
    const host = document.getElementById('ml-wrap'); if(!host) return;
    const items = Mailbox.list();
    const unread = Mailbox.unreadCount();
    if(_mailOpenId && !items.some(it=>it.id===_mailOpenId)) _mailOpenId = null;
    host.innerHTML = ''
      + '<div class="ml-head"><h4>받은 우편</h4><span id="ml-count">전체 '+items.length+' · 안 읽음 '+unread+'</span></div>'
      + (items.length
          ? '<ul class="ml-list">'+items.map(it=>Mailbox.rowHTML(it)).join('')+'</ul>'
          : '<div class="ml-empty">'+emptyState('📭','받은 우편이 없습니다','운영진의 공지·메시지·선물이 여기에 도착합니다.')+'</div>')
      + '<p class="ml-note">선물은 받은 뒤에, 읽은 우편은 언제든 삭제할 수 있습니다. 만료 기한이 있는 우편은 기한이 지나면 사라집니다.</p>';
  },
};
window.Mailbox = Mailbox;

/* goScreen('mail') 이 부른다. 화면을 먼저 그리고, 원격 피드가 있으면 합쳐 다시 그린다. */
function openMailbox(){
  const st = Mailbox.state();
  st.seenAt = mailNow();
  Mailbox.render();
  try{
    Api.fetchMail().then(r=>{
      if(!r || !r.ok || !r.data) return;
      const n = Mailbox.ingest(r.data.items || []);
      if(n && document.getElementById('s-mail') && document.getElementById('s-mail').classList.contains('on')) Mailbox.render();
    }).catch(e=>{ console.warn('[mailbox] 피드 조회 실패', e); });
  }catch(e){ console.warn('[mailbox] 피드 조회 실패', e); }
}
