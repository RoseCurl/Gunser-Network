#!/usr/bin/env python3
"""GSR Explorer: data langsung dari node lokal. Jalankan: python3 explorer.py"""
import re, pathlib, urllib.request, http.server

cfg = pathlib.Path(__file__).parent / "gunsernetwork/gsrchain/config.yml"
m = re.search(r"name: community\s+address: (gsr1\w+)", cfg.read_text())
POOL = m.group(1) if m else ""

# hanya jalur baca yang diteruskan
ROUTES = [
    (r"/rpc/status$", "http://127.0.0.1:26657/status"),
    (r"/rpc/txs$", "http://127.0.0.1:26657/tx_search?query=%22tx.height%3E0%22&order_by=%22desc%22&per_page=8"),
    (r"/api/supply$", "http://127.0.0.1:1317/cosmos/bank/v1beta1/supply/by_denom?denom=ugsr"),
    (r"/api/bal/(gsr1[0-9a-z]{38,60})$", "http://127.0.0.1:1317/cosmos/bank/v1beta1/balances/{}"),
]

PAGE = """<!doctype html><html lang="id"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>GSR Explorer</title>
<style>
body{margin:0;background:#070d1c;color:#f4f1ea;font:15px system-ui;padding:16px;max-width:480px;margin:auto}
h1,b{color:#e2bf73}div.c{background:#111b31;border:1px solid #d4af6255;border-radius:16px;padding:14px;margin:12px 0;overflow-wrap:anywhere}
b{display:block;font-size:24px}small{color:#9aa3b5}
input,button{box-sizing:border-box;width:100%;padding:12px;border-radius:12px;border:1px solid #d4af6255;background:#070d1c;color:#f4f1ea;margin-top:8px}
button{background:#d4af62;color:#111;font-weight:700}
</style>
<h1>GSR Explorer</h1><small>TESTNET • GunserNetwork</small>
<div class="c">Status jaringan<b id="h">...</b><small id="ch"></small></div>
<div class="c">Total supply<b id="s">...</b></div>
<div class="c">Sisa community pool<b id="p">...</b></div>
<div class="c">Cek saldo<input id="a" placeholder="gsr1..."><button id="go">Cari</button><b id="r"></b></div>
<div class="c">Transaksi terbaru<div id="t"></div></div>
<script>
const $=i=>document.getElementById(i), get=u=>fetch(u).then(r=>{if(!r.ok)throw 0;return r.json()});
const gsr=n=>(Number(n)/1e6).toLocaleString('id-ID',{maximumFractionDigits:6})+' GSR';
const bal=a=>get('/api/bal/'+a).then(d=>gsr((d.balances.find(c=>c.denom=='ugsr')||{amount:0}).amount));
async function load(){
 try{
  const st=(await get('/rpc/status')).result;
  $('h').textContent='Blok #'+st.sync_info.latest_block_height;
  $('ch').textContent=st.node_info.network+' • '+new Date(st.sync_info.latest_block_time).toLocaleTimeString('id-ID');
  $('s').textContent=gsr((await get('/api/supply')).amount.amount);
  $('p').textContent=await bal('POOL_ADDR');
  const txs=(await get('/rpc/txs')).result.txs;
  $('t').replaceChildren(...txs.map(x=>{
   const e=x.tx_result.events.flatMap(v=>v.attributes).find(v=>v.key=='action');
   const d=document.createElement('p');
   d.textContent='#'+x.height+' • '+(e?e.value.split('.').pop():'tx')+' • '+(x.tx_result.code?'GAGAL':'sukses')+' • '+x.hash.slice(0,10);
   return d}));
  if(!txs.length)$('t').textContent='Belum ada transaksi';
 }catch(e){$('h').textContent='Node tidak terjangkau';$('ch').textContent='Pastikan chain menyala';
  $('s').textContent=$('p').textContent='-'}
}
$('go').onclick=()=>bal($('a').value.trim()).then(v=>$('r').textContent=v,()=>$('r').textContent='Alamat tidak valid');
load();setInterval(load,5000);
</script></html>""".replace("POOL_ADDR", POOL)

class H(http.server.BaseHTTPRequestHandler):
    def send(self, code, kind, body):
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/":
            return self.send(200, "text/html; charset=utf-8", PAGE.encode())
        for pat, url in ROUTES:
            m = re.match(pat, self.path)
            if m:
                try:
                    with urllib.request.urlopen(url.format(*m.groups()), timeout=5) as r:
                        return self.send(200, "application/json", r.read())
                except OSError:
                    return self.send(502, "text/plain", b"node error")
        self.send(404, "text/plain", b"not found")

    def log_message(self, *a):
        pass

print("GSR Explorer di port 8080 (Ctrl+C untuk berhenti)")
http.server.ThreadingHTTPServer(("127.0.0.1", 8080), H).serve_forever()
