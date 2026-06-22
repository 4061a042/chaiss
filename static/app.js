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
    const top=g.mistakes[0];
    const m2=g.mistakes.slice(0,3).map(m=>`第${m.movenum}手 ${m.actual}(${m.cat==='Blunder'?'🔴':'🟠'}${m.before}→${m.after}，正解 ${m.best})`).join('；') || '無明顯失誤 ✅';
    const gid=g.id.replace(/^li_|^cc_/,'');
    const replay = g.source==='lichess'
      ? `<button class="btn liemb" data-id="${gid}">▸ 站內回放</button>`
      : `<a class="btn" href="${g.url}" target="_blank">▸ chess.com 回放</a>`;
    const el = $(`<div class="card game">
      ${donut(g.accuracy)}
      <div>
        <div class="gtitle">${g.day} vs ${g.opp} <span class="tag b">${g.color}</span><span class="tag ${resTag(g.result)}">${g.result}</span>
          <span class="cnt" style="margin:0">精確度 ${g.accuracy}% · ${g.source}</span></div>
        <div class="mv">🔍 ${m2}</div>
        <div class="actions">${top?'<button class="btn boardbtn">♟ 看關鍵失誤局面</button>':''}${replay}</div>
        <div class="embed" style="display:none"></div>
      </div>
      <div>${qbar(g.quality)}</div>
    </div>`);
    const embed=el.querySelector('.embed'), bb=el.querySelector('.boardbtn'), le=el.querySelector('.liemb');
    if(bb) bb.onclick=()=>{
      if(embed.dataset.shown==='b'){embed.style.display='none';embed.dataset.shown='';return;}
      embed.innerHTML=boardHTML(top.fen)+`<div class="cnt">第${top.movenum}手前的局面 · 你走了 <b>${top.actual}</b>，引擎建議 <b>${top.best}</b></div>`;
      embed.style.display='block'; embed.dataset.shown='b';
    };
    if(le) le.onclick=()=>{
      if(embed.dataset.shown==='l'){embed.style.display='none';embed.dataset.shown='';return;}
      embed.innerHTML=`<iframe src="https://lichess.org/embed/${le.dataset.id}?theme=brown&bg=light" width="100%" height="380" frameborder="0" style="border-radius:10px"></iframe>`;
      embed.style.display='block'; embed.dataset.shown='l';
    };
    app.append(el);
  });

  app.append($(`<div class="foot">資料：chess.com / Lichess API + 本機 Stockfish 18 · 不二過學習迴路</div>`));
}

document.getElementById('syncBtn').onclick = sync;
render();
