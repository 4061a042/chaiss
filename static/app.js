const $ = (h) => { const t=document.createElement('template'); t.innerHTML=h.trim(); return t.content.firstChild; };
const accColor = (a) => a>=92?'var(--good)':a>=85?'var(--warn)':'var(--bad)';
const resTag = (r) => r==='勝'?'win':r==='負'?'loss':'draw';

function donut(acc){
  const r=24, c=2*Math.PI*r, dash=(acc/100)*c;
  return `<div class="donut"><svg width="60" height="60" viewBox="0 0 60 60">
    <circle cx="30" cy="30" r="${r}" fill="none" stroke="var(--line)" stroke-width="6"/>
    <circle cx="30" cy="30" r="${r}" fill="none" stroke="${accColor(acc)}" stroke-width="6"
      stroke-linecap="round" stroke-dasharray="${dash.toFixed(1)} ${c.toFixed(1)}" transform="rotate(-90 30 30)"/>
    </svg><span class="pct">${Math.round(acc)}%</span></div>`;
}
function qbar(q){
  const map=[['Best','var(--good)'],['Good','#a3c585'],['Inaccuracy','var(--warn)'],['Mistake','#e08a3c'],['Blunder','var(--bad)']];
  return `<div class="qbar" title="棋步品質">`+map.map(([k,c])=>`<i style="flex:${q[k]||0};background:${c}"></i>`).join('')+`</div>
    <div class="cnt">最佳${q.Best||0} 好${q.Good||0}<br>失誤${q.Mistake||0} <b style="color:var(--bad)">大失誤${q.Blunder||0}</b></div>`;
}
function boardHTML(fen){
  const G={p:'♟',r:'♜',n:'♞',b:'♝',q:'♛',k:'♚',P:'♙',R:'♖',N:'♘',B:'♗',Q:'♕',K:'♔'};
  const sq=(r,f,pc='',blk=false)=>`<div class="sq ${(r+f)%2?'d':'l'}"><span class="${blk?'pb':'pw'}">${pc}</span></div>`;
  let html='<div class="board">';
  fen.split(' ')[0].split('/').forEach((row,ri)=>{ let f=0;
    for(const ch of row){
      if(/\d/.test(ch)){ for(let k=0;k<+ch;k++){ html+=sq(ri,f); f++; } }
      else { html+=sq(ri,f,G[ch]||'', ch===ch.toLowerCase()); f++; }
    }});
  return html+'</div>';
}
function curveSVG(curve){
  if(curve.length<2) return '';
  const W=940,H=150,pL=36,pR=12,pT=14,pB=22,pw=W-pL-pR,ph=H-pT-pB;
  const es=curve.map(p=>p.elo), mn=Math.min(...es)-12, mx=Math.max(...es)+12;
  const xs=curve.map((_,i)=>pL+pw*(i/(curve.length-1)));
  const yf=e=>pT+ph*(1-(e-mn)/(mx-mn));
  const pts=curve.map((p,i)=>`${xs[i].toFixed(1)},${yf(p.elo).toFixed(1)}`).join(' ');
  let g='';[mn+12,(mn+mx)/2,mx-12].forEach(v=>{const y=yf(v);g+=`<line x1="${pL}" y1="${y}" x2="${W-pR}" y2="${y}" stroke="var(--line)"/><text x="${pL-6}" y="${y+4}" text-anchor="end" font-size="10" fill="var(--soft)">${Math.round(v)}</text>`;});
  let dots=curve.map((p,i)=>`<circle cx="${xs[i].toFixed(1)}" cy="${yf(p.elo).toFixed(1)}" r="2.5" fill="var(--accent)"><title>${p.day}: ${p.elo}</title></circle>`).join('');
  return `<svg viewBox="0 0 ${W} ${H}" width="100%">${g}<polyline points="${pts}" fill="none" stroke="var(--accent)" stroke-width="2.5"/>${dots}</svg>`;
}

// ---------- 逐手復盤面板（chess.com 式 Game Review）----------
const START_FEN='rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w';
const PIECE_IMG=c=>`https://chessboardjs.com/img/chesspieces/wikipedia/${c}.png`;
const QMETA={Best:['最佳','var(--good)','◎'],Good:['好','#7fae5b','○'],
  Inaccuracy:['不準','var(--warn)','?!'],Mistake:['失誤','#e08a3c','?'],Blunder:['大失誤','var(--bad)','??']};
const CAT_INFO={
  'G殘局':{name:'殘局收尾',cc:'https://www.chess.com/practice/endgames',li:'https://lichess.org/practice'},
  'B戰術':{name:'鋪路打技巧／戰術',cc:'https://www.chess.com/puzzles',li:'https://lichess.org/training'},
  'C王安全':{name:'王的安全',cc:'https://www.chess.com/lessons',li:'https://lichess.org/practice'},
  'D開局':{name:'開局原則',cc:'https://www.chess.com/lessons',li:'https://lichess.org/practice'},
  'E中局計畫':{name:'中局計畫',cc:'https://www.chess.com/lessons',li:'https://lichess.org/study'},
};
const estElo=acpl=>Math.max(350,Math.min(2400,Math.round(1420*Math.exp(-0.0112*(acpl||0)))));

function imgBoard(fen, flip, lastUci){
  const map={p:'bP',r:'bR',n:'bN',b:'bB',q:'bQ',k:'bK',P:'wP',R:'wR',N:'wN',B:'wB',Q:'wQ',K:'wK'};
  const cells=[];
  fen.split(' ')[0].split('/').forEach((row,ri)=>{ const rank=8-ri; let f=0;
    for(const ch of row){ if(/\d/.test(ch)){ for(let k=0;k<+ch;k++){cells.push({rank,file:f,p:null});f++;} }
      else { cells.push({rank,file:f,p:map[ch]}); f++; } }});
  cells.sort(flip ? (a,b)=>(a.rank-b.rank)||(b.file-a.file) : (a,b)=>(b.rank-a.rank)||(a.file-b.file));
  const lm = lastUci ? [lastUci.slice(0,2),lastUci.slice(2,4)] : [];
  const nm=(file,rank)=>'abcdefgh'[file]+rank;
  let h='<div class="rboard">';
  cells.forEach(c=>{ const dark=(c.file+c.rank)%2===1, hl=lm.includes(nm(c.file,c.rank))?' hl':'';
    h+=`<div class="rsq ${dark?'d':'l'}${hl}">${c.p?`<img src="${PIECE_IMG(c.p)}" alt="">`:''}</div>`; });
  return h+'</div>';
}
function winPct(evw){ const cp=Math.max(-1500,Math.min(1500,evw*100));
  return 50+50*(2/(1+Math.exp(-0.00368208*cp))-1); }   // 白方勝率%
function evalBar(evw, flip){
  const wp=winPct(evw), top=flip?`<div class="eb-w" style="height:${wp.toFixed(1)}%"></div><div class="eb-b" style="height:${(100-wp).toFixed(1)}%"></div>`
                                : `<div class="eb-b" style="height:${(100-wp).toFixed(1)}%"></div><div class="eb-w" style="height:${wp.toFixed(1)}%"></div>`;
  return `<div class="ebar">${top}</div>`;
}
function evalText(evw){
  const a=Math.abs(evw), side=evw>=0?'白':'黑';
  if(a>=12) return `${side}方即將將死`;
  const tag=a<0.3?'均勢':a<1?'稍優':a<3?'明顯優勢':'大優';
  return a<0.3?'雙方均勢' : `${side}方${tag}（${side}${evw>0?'+':''}${evw.toFixed(1)}）`;
}

function mountReview(host, g){
  const flip = g.color==='黑';                 // 執黑 → 黑在下方
  const plies = g.moves||[];
  const myIdx = plies.map((p,i)=>p.mine?i:-1).filter(i=>i>=0);
  let idx = -1;                                  // -1 = 起始局面
  // 各品質的我方手序（給「點品質→跳那幾步」）
  const byQ={}; Object.keys(QMETA).forEach(q=>byQ[q]=[]);
  plies.forEach((p,i)=>{ if(p.mine&&p.q) byQ[p.q].push(i); });
  const qcycle={};

  host.innerHTML=`
    <div class="rv">
      <div class="rchips"></div>
      <div class="rmain">
        <div class="rleft">
          <div class="rbwrap"><div class="rebar"></div><div class="rboardbox"></div></div>
          <div class="rnav">
            <button class="rbtn" data-j="first">⏮</button>
            <button class="rbtn" data-j="prev">◀</button>
            <span class="rcount"></span>
            <button class="rbtn" data-j="next">▶</button>
            <button class="rbtn" data-j="last">⏭</button>
          </div>
          <div class="rdetail"></div>
        </div>
        <div class="rmoves"></div>
      </div>
    </div>`;
  const elChips=host.querySelector('.rchips'), elBar=host.querySelector('.rebar'),
        elBoard=host.querySelector('.rboardbox'), elCount=host.querySelector('.rcount'),
        elDetail=host.querySelector('.rdetail'), elMoves=host.querySelector('.rmoves');

  // 品質籌碼（可點）
  elChips.innerHTML = Object.entries(QMETA).map(([q,[name,col]])=>{
    const n=byQ[q].length;
    return `<button class="qchip" data-q="${q}" style="--qc:${col}" ${n?'':'disabled'}>${name} <b>${n}</b></button>`;
  }).join('');
  elChips.querySelectorAll('.qchip').forEach(b=>b.onclick=()=>{
    const q=b.dataset.q, list=byQ[q]; if(!list.length) return;
    qcycle[q]=(qcycle[q]==null?0:(qcycle[q]+1)%list.length);
    go(list[qcycle[q]]);
  });

  // 棋譜表（雙方逐手，可點跳）
  let rows='', cur=1;
  for(let i=0;i<plies.length;i++){
    const p=plies[i];
    if(p.side==='w'){ rows+=`<div class="mrow"><span class="mn">${p.n}.</span>`; }
    const badge = (p.mine&&p.q&&QMETA[p.q]) ? `<i class="qb" style="background:${QMETA[p.q][1]}">${QMETA[p.q][2]}</i>` : '';
    rows+=`<button class="mc${p.mine?' mine':''}" data-i="${i}">${p.san}${badge}</button>`;
    if(p.side==='b' || i===plies.length-1){ rows+='</div>'; }
  }
  elMoves.innerHTML=rows || '<div class="cnt" style="padding:10px">沒有逐手資料，按「⟳ 同步最新棋局」重新分析即可取得。</div>';
  elMoves.querySelectorAll('.mc').forEach(b=>b.onclick=()=>go(+b.dataset.i));

  function go(i){ idx=i; render(); }
  function render(){
    const at = idx>=0 ? plies[idx] : null;
    const fen = at ? at.fen : START_FEN;
    const evw = at ? at.evw : 0.2;
    elBoard.innerHTML = imgBoard(fen, flip, at?at.uci:null);
    const evNum=(evw>=0?'+':'')+evw.toFixed(1);
    elBar.innerHTML = `<div class="ebnum">${evNum}</div>` + evalBar(evw, flip);
    elCount.textContent = (idx<0 ? '起始局面' : `第 ${at.n} 手 ${at.side==='w'?'白走':'黑走'}`) + ` · ${evalText(evw)}`;
    elMoves.querySelectorAll('.mc').forEach(b=>b.classList.toggle('active', +b.dataset.i===idx));
    const active = elMoves.querySelector('.mc.active'); if(active) active.scrollIntoView({block:'nearest'});
    // 細節 + 歸因
    if(idx<0){ elDetail.innerHTML='<div class="cnt">開局起始局面。用 ▶ 或點右邊棋譜逐手看，綠到紅代表你那一手的好壞。</div>'; return; }
    if(!at.mine){ elDetail.innerHTML=`<div class="cnt">對手走 <b>${at.san}</b>。引擎評估：${evalText(evw)}。</div>`; return; }
    const [qn,qc]=QMETA[at.q]||['',''];
    let s=`<div class="dq" style="border-color:${qc}"><b style="color:${qc}">${qn}</b> · 第${at.n}手 你走 <b>${at.san}</b>`;
    if(at.q==='Best'||at.q==='Good'){ s+=`，這步不錯 👍`; }
    else { s+=`，引擎建議 <b>${at.best}</b>（這手損失約 ${at.loss}cp）`; }
    s+=`<div class="cnt" style="margin-top:5px">🤖 引擎評估：${evalText(evw)}</div>`;
    if(at.cat&&CAT_INFO[at.cat]){ const ci=CAT_INFO[at.cat];
      s+=`<div class="attr">🎯 歸因：<b>${ci.name}</b>（你的弱點）
        <a class="btn cc" href="${ci.cc}" target="_blank">chess.com 練</a>
        <a class="btn li" href="${ci.li}" target="_blank">Lichess 練</a></div>`; }
    elDetail.innerHTML=s+'</div>';
  }
  host.querySelectorAll('.rnav .rbtn').forEach(b=>b.onclick=()=>{
    const j=b.dataset.j;
    if(j==='first') idx=-1; else if(j==='last') idx=plies.length-1;
    else if(j==='prev') idx=Math.max(-1,idx-1); else idx=Math.min(plies.length-1,idx+1);
    render();
  });
  // 預設跳到第一個失誤/大失誤（最該看的），沒有就停在起始
  const firstBad = (byQ.Blunder[0]!=null?byQ.Blunder[0]:(byQ.Mistake[0]!=null?byQ.Mistake[0]:byQ.Inaccuracy[0]));
  idx = (firstBad!=null?firstBad:-1); render();
}

async function ack(rid, btn){
  btn.textContent='✓ 已記住'; btn.classList.add('busy');
  await fetch(`/api/rules/${rid}/ack`,{method:'POST'}); render();
}
async function sync(){
  const b=document.getElementById('syncBtn'); b.classList.add('busy'); b.textContent='分析中…(跑 Stockfish)';
  const r=await fetch('/api/sync?limit=3',{method:'POST'}).then(x=>x.json());
  b.classList.remove('busy'); b.textContent='⟳ 同步最新棋局';
  await render();
  alert(`同步完成：新增 ${r.added} 盤，分析 ${r.analyzed} 盤`);
}

async function render(){
  const d = await fetch('/api/overview').then(r=>r.json());
  document.getElementById('substat').textContent =
    `chess.com hsepherd · Elo ${d.stats.elo} · ${d.stats.w}勝${d.stats.l}負${d.stats.d}和 · 已分析 ${d.strengths.analyzed} 盤`;
  const app = document.getElementById('app'); app.innerHTML='';

  // HERO 今日最該補
  if(d.top){
    app.append($(`<div class="card hero">
      <div class="lab">🎯 今天最該補的一件事</div>
      <h1>${d.top.title}</h1>
      <p>狀態 <b>${d.top.status}</b> · 累計出現 <b>${d.top.times_seen}</b> 次 · 你的解法：${d.top.solution}</p>
      <div class="actions">
        <a class="btn cc" href="${d.top.lesson_cc}" target="_blank">▸ chess.com 練這個</a>
        <a class="btn li" href="${d.top.lesson_li}" target="_blank">▸ Lichess 練這個</a>
      </div></div>`));
  }

  // 待訓練（未掌握 + 鞏固中）
  const openRules = d.rules.filter(r=>r.status!=='✅已掌握');
  if(openRules.length){
    app.append($(`<h2>🎓 待訓練（你的學習系統 = chess.com / Lichess）</h2>`));
    const card=$(`<div class="card"></div>`);
    openRules.forEach(r=>{
      const bcls=r.status.includes('🔴')?'b-red':'b-yel';
      const recur=r.events.find(e=>e.kind==='recurred');
      const el=$(`<div class="rule">
        <div class="rdot" style="background:${r.status.includes('🔴')?'#fee2e2':'#fef3c7'}">${r.status.includes('🔴')?'🔴':'🟡'}</div>
        <div class="rmeta">
          <b>${r.title}</b> <span class="badge ${bcls}">${r.status}</span>
          <div class="sol">💡 ${r.solution}</div>
          ${recur?`<div class="recur">⚠️ 又犯了（共 ${r.times_seen} 次）。上次你說的解法就是上面這條，這次還是沒做到 → ${recur.note}</div>`:''}
          <div class="cnt">鞏固進度 ${r.clean_streak}/3 乾淨盤就畢業</div>
          <div class="actions">
            ${r.status.includes('🔴')?`<button class="btn ack" data-r="${r.id}">✔ 我懂了，下次注意</button>`:''}
            <a class="btn cc" href="${r.lesson_cc}" target="_blank">chess.com</a>
            <a class="btn li" href="${r.lesson_li}" target="_blank">Lichess</a>
          </div>
        </div></div>`);
      const ab=el.querySelector('.ack'); if(ab) ab.onclick=()=>ack(r.id,ab);
      card.append(el);
    });
    app.append(card);
  }

  // ⚡ Lichess 站內練習 / 下棋
  app.append($(`<h2>⚡ 站內練習 / 下棋（Lichess）</h2>`));
  const liCard = $(`<div class="card">
    <div style="display:flex;gap:12px;align-items:center;flex-wrap:wrap">
      <b style="font-size:15px">♟ 戰術練習（直接嵌在站內）</b>
      <button class="btn ack lipuz">▶ 載入戰術題</button>
    </div>
    <div class="cnt" style="margin-top:6px">針對你最常犯的「鋪路打技巧 / 看漏送子」（×135）直接練：</div>
    <div class="actions">
      <a class="btn" href="https://lichess.org/training/fork" target="_blank">雙攻 Fork</a>
      <a class="btn" href="https://lichess.org/training/pin" target="_blank">牽制 Pin</a>
      <a class="btn" href="https://lichess.org/training/hangingPiece" target="_blank">抓送子</a>
      <a class="btn" href="https://lichess.org/training/discoveredAttack" target="_blank">閃擊</a>
    </div>
    <div class="lipuzbox" style="display:none;margin-top:12px"></div>
    <hr style="border:0;border-top:1px solid var(--line);margin:15px 0">
    <div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap">
      <b style="font-size:15px">⚔️ 下棋</b>
      <a class="btn ack" href="/play">🤖 站內跟 AI 對弈</a>
      <a class="btn li" href="https://lichess.org/" target="_blank">▸ 在 Lichess 下真人</a>
      <span class="cnt" style="margin:0">站內 AI 對弈走 Board API；真人對局開新分頁，下完按「同步」匯入</span>
    </div>
  </div>`);
  const pb=liCard.querySelector('.lipuzbox'), pbtn=liCard.querySelector('.lipuz');
  pbtn.onclick=()=>{
    if(pb.dataset.on){pb.style.display='none';pb.dataset.on='';pbtn.textContent='▶ 載入戰術題';return;}
    pb.innerHTML=`<iframe src="https://lichess.org/training/frame?theme=blue&bg=light" width="100%" height="500" frameborder="0" style="border-radius:10px"></iframe>`;
    pb.style.display='block'; pb.dataset.on='1'; pbtn.textContent='▾ 收起';
  };
  app.append(liCard);

  // 棋風 強項 + 弱項
  app.append($(`<h2>🧭 我的棋風（優點 + 缺點）</h2>`));
  const weak = openRules.map(r=>`<li><span>${r.status.includes('🔴')?'🔴':'🟡'}</span>${r.title}</li>`).join('') || '<li>目前沒有未解決的弱點 🎉</li>';
  app.append($(`<div class="two">
    <div class="card"><div style="font-weight:800;color:var(--good)">💪 強項（保持）</div><ul>
      <li><span>⭐</span>平均精確度 ${d.strengths.avg_accuracy}%</li>
      <li><span>⭐</span>最佳手佔比 ${d.strengths.best_share}%</li>
      <li><span>⭐</span>零大失誤的乾淨盤 ${d.strengths.clean_games}/${d.strengths.analyzed}</li>
    </ul></div>
    <div class="card"><div style="font-weight:800;color:var(--bad)">🎯 弱項（要解決）</div><ul>${weak}</ul></div>
  </div>`));

  // 成長曲線
  app.append($(`<h2>📈 學習曲線（Elo）</h2>`));
  app.append($(`<div class="card">${curveSVG(d.curve)||'<div class="cnt">資料不足</div>'}</div>`));

  // 最近對局詳細（底層資料）
  app.append($(`<h2>📋 對局詳細記錄（最近已分析）</h2>`));
  d.recent.forEach(g=>{
    const ge = g.game_elo || estElo(g.avg_cpl);
    const isAI = /AI Lv/i.test(g.opp);
    const vs = g.opp && g.opp!=='?' ? (isAI ? `🤖 ${g.opp}${g.opp_elo?` (≈${g.opp_elo})`:''}` : `vs ${g.opp}${g.opp_elo?` (${g.opp_elo})`:''}`) : 'vs ?';
    const gid=g.id.replace(/^li_|^cc_/,'');
    const extra = g.source==='lichess'
      ? `<button class="btn liemb" data-id="${gid}">▸ 原版回放(Lichess)</button>`
      : `<a class="btn" href="${g.url}" target="_blank">▸ chess.com 回放</a>`;
    const el = $(`<div class="card game">
      ${donut(g.accuracy)}
      <div class="gbody">
        <div class="gtitle">${g.day} ${vs} <span class="tag b">${g.color}在下</span><span class="tag ${resTag(g.result)}">${g.result}</span></div>
        <div class="gmeta">
          <span class="pill">精確度 <b>${g.accuracy}%</b></span>
          <span class="pill">本局估分 <b>≈${ge}</b></span>
          <span class="pill src">${g.source}</span>
        </div>
        <div class="actions">
          <button class="btn ack rvbtn">📖 完整復盤（含引擎評估條）</button>
          ${extra}
        </div>
        <div class="reviewbox" style="display:none"></div>
      </div>
      <div class="qcol">${qbar(g.quality)}</div>
    </div>`);
    const rbox=el.querySelector('.reviewbox'), rbtn=el.querySelector('.rvbtn'), le=el.querySelector('.liemb');
    rbtn.onclick=()=>{
      if(rbox.dataset.on){ rbox.style.display='none'; rbox.dataset.on=''; rbtn.textContent='📖 完整復盤（含引擎評估條）'; return; }
      if(!rbox.dataset.built){ mountReview(rbox, g); rbox.dataset.built='1'; }
      rbox.style.display='block'; rbox.dataset.on='1'; rbtn.textContent='▾ 收起復盤';
    };
    // 品質籌碼點一下也直接開復盤
    const qc=el.querySelector('.qcol'); if(qc) qc.style.cursor='pointer';
    if(qc) qc.onclick=()=>{ if(!rbox.dataset.on) rbtn.click(); rbox.scrollIntoView({behavior:'smooth',block:'nearest'}); };
    if(le) le.onclick=()=>{
      if(rbox.dataset.on==='l'){rbox.style.display='none';rbox.dataset.on='';return;}
      rbox.innerHTML=`<iframe src="https://lichess.org/embed/${le.dataset.id}?theme=brown&bg=light" width="100%" height="380" frameborder="0" style="border-radius:10px"></iframe>`;
      rbox.style.display='block'; rbox.dataset.on='l'; rbox.dataset.built='';
    };
    app.append(el);
  });

  app.append($(`<div class="foot">資料：chess.com / Lichess API + 本機 Stockfish 18 · 不二過學習迴路</div>`));
}

document.getElementById('syncBtn').onclick = sync;
render();
