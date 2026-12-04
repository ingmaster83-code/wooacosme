(function () {
  var inp = document.getElementById('qq'), out = document.getElementById('res'); if (!inp) return;
  var idx = null, loading = false;
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function norm(s) { return String(s).replace(/\s+/g, '').toLowerCase(); }
  function run() {
    var q = norm(inp.value);
    if (q.length < 2) { out.textContent = '성분 이름을 2글자 이상 입력하세요.'; return; }
    if (!idx) { if (!loading) { loading = true; out.textContent = '불러오는 중…'; fetch('/assets/idx.json').then(function (r) { return r.json(); }).then(function (d) { idx = d; run(); }); } return; }
    var exact = [], part = [];
    for (var i = 0; i < idx.length; i++) {
      var n = norm(idx[i][0]), e = norm(idx[i][2]);
      if (n === q || e === q) exact.push(idx[i]); else if (n.indexOf(q) >= 0 || e.indexOf(q) >= 0) part.push(idx[i]);
      if (exact.length + part.length >= 60) break;
    }
    var hits = exact.concat(part).slice(0, 30);
    out.innerHTML = hits.length ? hits.map(function (h) { return '<div><a href="/' + (h[3] ? 'restricted' : 'ingredient') + '/' + encodeURIComponent(h[1]) + '/">' + esc(h[0]) + '</a> <small>' + esc(h[2]) + (h[3] ? ' · 사용 제한 성분' : '') + '</small></div>'; }).join('') : '검색 결과가 없습니다. 성분 사전에서 가나다순으로 찾아보세요.';
  }
  var t; inp.addEventListener('input', function () { clearTimeout(t); t = setTimeout(run, 200); });
})();
