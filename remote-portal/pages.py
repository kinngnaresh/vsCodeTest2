"""HTML pages for the portal (Jinja templates, escaped automatically)."""

PAGES = {}

PAGES["base"] = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>NexGen Remote Support</title><link rel="icon" href="/favicon.ico"><script>try{var d=document.documentElement,o=localStorage.getItem("nav");if(o===null)o=matchMedia("(min-width:820px)").matches?"1":"0";if(o==="1")d.classList.add("nav-open");(localStorage.getItem("navclosed")||"").split(",").forEach(function(g){if(g)d.classList.add("grp-"+g+"-closed");});}catch(e){}</script>
<style>
:root{--ink:#17212b;--mute:#5c6b7a;--line:#d9e0e7;--bg:#f3f5f7;--card:#fff;--accent:#0b5cad;--ok:#16803c;--bad:#b42318}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,Segoe UI,sans-serif}
header{background:#fff;color:var(--ink);padding:8px 14px;display:flex;gap:12px;align-items:center;border-bottom:1px solid var(--line);position:sticky;top:0;z-index:30}
header .logo{height:28px;display:block}
header .hlogout{margin-left:auto}header .hlogout button{padding:7px 14px;font-size:14px}
#navtoggle{background:transparent;border:0;padding:0;cursor:pointer;display:flex;flex-direction:column;justify-content:center;gap:5px;width:40px;height:36px}
#navtoggle span{display:block;height:2px;width:22px;margin:0 auto;background:var(--ink);border-radius:2px;transition:.25s}
html.nav-open #navtoggle span:nth-child(1){transform:translateY(7px) rotate(45deg)}
html.nav-open #navtoggle span:nth-child(2){opacity:0}
html.nav-open #navtoggle span:nth-child(3){transform:translateY(-7px) rotate(-45deg)}
aside#side{position:fixed;top:52px;left:0;bottom:0;width:240px;background:#fff;border-right:1px solid var(--line);transform:translateX(-100%);transition:transform .25s;z-index:25;display:flex;flex-direction:column;overflow-y:auto;padding:10px}
html.nav-open aside#side{transform:none}
aside#side nav{display:flex;flex-direction:column;gap:2px}
aside#side a,aside#side .navgroup{display:flex;align-items:center;gap:10px;width:100%;text-align:left;padding:10px 12px;border-radius:8px;color:var(--ink);text-decoration:none;font:inherit;font-weight:600;background:transparent;border:0;cursor:pointer}
aside#side a:hover,aside#side .navgroup:hover{background:var(--bg)}
aside#side a.active{background:#eaf2fb;color:var(--accent)}
aside#side .ic{width:18px;height:18px;flex:0 0 18px}
aside#side .chev{margin-left:auto;transition:transform .2s;font-size:12px;color:var(--mute)}
.sub{display:flex;flex-direction:column;margin:0 0 6px 20px;border-left:1px solid var(--line);padding-left:6px}
.sub a{font-weight:500;padding:8px 12px}
.navspacer{flex:1 1 auto}
aside#side .logout{border-top:1px solid var(--line);margin-top:8px;padding-top:10px}
html.grp-reports-closed .chev-reports,html.grp-manuals-closed .chev-manuals,html.grp-data-closed .chev-data{transform:rotate(-90deg)}
html.grp-reports-closed .sub-reports,html.grp-manuals-closed .sub-manuals,html.grp-data-closed .sub-data{display:none}
#backdrop{position:fixed;inset:52px 0 0 0;background:rgba(10,20,30,.35);z-index:20;display:none}
main{transition:margin .2s}
@media(min-width:820px){html.nav-open aside#side ~ main{margin-left:260px}}
@media(max-width:819px){html.nav-open #backdrop{display:block}}
ol.steps>li{margin-bottom:14px}ol.steps ul{margin:4px 0}
main{max-width:1150px;margin:0 auto;padding:20px 16px 60px}h1{font-size:22px;margin:8px 0 16px}h2{font-size:17px;margin:0}h3{font-size:15px;margin:14px 0 6px}
.card{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:16px;margin-bottom:18px}
.row{display:flex;gap:12px;align-items:center;flex-wrap:wrap;margin-bottom:10px}.row .end{margin-left:auto}
.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%}th,td{text-align:left;padding:8px 10px;border-top:1px solid var(--line);vertical-align:top}
th{color:var(--mute);font-weight:600;font-size:13px;border:0}a{color:var(--accent)}
.on{color:var(--ok);font-weight:600;white-space:nowrap}.off{color:var(--bad);font-weight:600;white-space:nowrap}.mute{color:var(--mute)}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:12px}
label{display:block;font-weight:600;font-size:13px}label small{font-weight:400;color:var(--mute);display:block}
input:not([type=checkbox]):not([type=radio]),select,textarea{width:100%;padding:8px;border:1px solid #b5c0cb;border-radius:6px;font:inherit;background:#fff}
button,.btn{background:var(--accent);color:#fff;border:0;border-radius:6px;padding:9px 14px;font:inherit;font-weight:600;cursor:pointer;text-decoration:none;display:inline-block}
button.plain{background:transparent;border:1px solid var(--line);color:var(--ink)}button.plain:hover{background:var(--bg)}button.danger{background:var(--bad)}
.flash{background:#fff6dc;border:1px solid #e5c765;padding:10px 14px;border-radius:6px;margin-bottom:14px}
pre{background:#eef1f4;padding:10px;border-radius:6px;overflow-x:auto;margin:6px 0}
.filters input,.filters select{width:auto!important;max-width:100%}.filters input[type=search]{flex:1 1 200px}
.star{display:none;color:var(--bad)}label:has(:required) .star{display:inline}
@media print{header,aside#side,#backdrop,.noprint{display:none!important}body{background:#fff}main{margin:0}.card{border:0;padding:0}}
.group td{background:var(--bg);font-weight:600}[hidden]{display:none!important}
</style></head><body>
<header>{% if session.admin %}<button id="navtoggle" aria-label="Toggle menu" title="Menu"><span></span><span></span><span></span></button>{% endif %}<a href="/" class="brand"><img class="logo" src="/logo.png" alt="NexGen"></a>{% if session.admin %}<form method="post" action="/logout" class="hlogout noprint"><input type="hidden" name="csrf" value="{{ session.csrf }}"><button class="plain">Log out</button></form>{% endif %}</header>
{% if session.admin %}<aside id="side"><nav>
<a href="/" class="{% if request.path == '/' %}active{% endif %}"><svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 11l9-7 9 7"/><path d="M5 10v10h14V10"/></svg>Remote modules</a>
<button class="navgroup" data-group="reports"><svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 4v16h16"/><rect x="7" y="11" width="3" height="6"/><rect x="13" y="7" width="3" height="10"/></svg>Reports<span class="chev chev-reports">&#9662;</span></button>
<div class="sub sub-reports">
<a href="/log" class="{% if request.path == '/log' %}active{% endif %}">Connection log</a>
<a href="/activity" class="{% if request.path == '/activity' %}active{% endif %}">Activity log</a></div>
<button class="navgroup" data-group="manuals"><svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 4h11a2 2 0 0 1 2 2v14H7a2 2 0 0 1-2-2z"/><path d="M9 4v14"/></svg>Manuals<span class="chev chev-manuals">&#9662;</span></button>
<div class="sub sub-manuals">
<a href="/manual" class="{% if request.path == '/manual' %}active{% endif %}">New RUT200 manual</a>
<a href="/engineer-manual" class="{% if request.path == '/engineer-manual' %}active{% endif %}">Engineer PC manual</a>
<a href="/reset-manual" class="{% if request.path == '/reset-manual' %}active{% endif %}">RUT200 factory reset</a>
<a href="/data-manual" class="{% if request.path == '/data-manual' %}active{% endif %}">Collect data (OPC UA)</a></div>
<button class="navgroup" data-group="data"><svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v14c0 1.7 3.6 3 8 3s8-1.3 8-3V5"/><path d="M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3"/></svg>Data<span class="chev chev-data">&#9662;</span></button>
<div class="sub sub-data">
<a href="/machines" class="{% if request.path == '/machines' or request.path.startswith('/machine/') %}active{% endif %}">Machines</a>
<a href="/data" class="{% if request.path == '/data' %}active{% endif %}">Data reports</a>
<a href="/opc-test" class="{% if request.path == '/opc-test' %}active{% endif %}">Test OPC UA</a></div>
</nav><div class="navspacer"></div>
<form method="post" action="/logout" class="logout"><input type="hidden" name="csrf" value="{{ session.csrf }}"><button class="plain" style="width:100%">Log out</button></form>
</aside><div id="backdrop"></div>{% endif %}
<main>{% for m in get_flashed_messages() %}<div class="flash">{{ m }}</div>{% endfor %}{{BODY}}</main>
<script>
const bars = [...document.querySelectorAll('[data-list]')];
function filter(bar) {
  const box = document.getElementById(bar.dataset.list), v = {};
  bar.querySelectorAll('[data-f]').forEach(i => { v[i.dataset.f] = i.value; });
  if (bar.dataset.keep) sessionStorage.setItem(bar.dataset.list, JSON.stringify(v));
  box.querySelectorAll('.group').forEach(r => r.remove());
  const rows = [...box.querySelectorAll('tr[data-q]')], by = v.by, key = r => r.dataset[by] || 'Other';
  const words = (v.q || '').toLowerCase().split(' ').filter(Boolean);
  rows.forEach((r, i) => {
    r.dataset.i = r.dataset.i || i;
    const text = r.dataset.q.toLowerCase();
    r.hidden = !words.every(w => text.includes(w)) || ['status', 'kind', 'grp'].some(k => v[k] && r.dataset[k] !== v[k]);
  });
  rows.sort((a, b) => (by ? key(a).localeCompare(key(b)) : 0) || a.dataset.i - b.dataset.i);
  const shown = rows.filter(r => !r.hidden);
  let last = null;
  rows.forEach(r => {
    if (by && !r.hidden && key(r) !== last) {
      last = key(r);
      const same = shown.filter(x => key(x) === last), head = document.createElement('tr'), cell = document.createElement('td');
      head.className = 'group'; cell.colSpan = 20;
      cell.textContent = last + ' (' + same.filter(x => x.dataset.status === 'Online').length + ' of ' + same.length + ' online)';
      head.append(cell); r.parentNode.append(head);
    }
    r.parentNode.append(r);
  });
  bar.querySelector('[data-shown]').textContent = shown.length === rows.length ? '' : 'Showing ' + shown.length + ' of ' + rows.length;
}
bars.forEach(bar => {
  const saved = bar.dataset.keep && JSON.parse(sessionStorage.getItem(bar.dataset.list) || 'null');
  bar.querySelectorAll('[data-f]').forEach(i => {
    if (saved && saved[i.dataset.f]) { i.value = saved[i.dataset.f]; if (i.selectedIndex === -1) i.value = ''; }
    i.addEventListener('input', () => filter(bar));
    i.addEventListener('keydown', e => { if (e.key === 'Enter') e.preventDefault(); });
  });
  filter(bar);
});
if (document.querySelector('.live')) setInterval(async () => {
  try {
    const r = await fetch(location.href, {signal: AbortSignal.timeout(15000)});
    if (r.redirected) return location.reload();
    if (!r.ok) throw 0;
    const page = new DOMParser().parseFromString(await r.text(), 'text/html');
    document.querySelectorAll('.live').forEach(x => { x.innerHTML = page.getElementById(x.id).innerHTML; });
    bars.forEach(filter);
  } catch (e) {
    document.getElementById('error').innerHTML = '<div class="flash"><b>Cannot reach the server.</b> The status below may be out of date.</div>';
  }
}, 30000);
(function(){
  var d=document.documentElement, tg=document.getElementById('navtoggle'), bd=document.getElementById('backdrop');
  function save(k,v){try{localStorage.setItem(k,v);}catch(e){}}
  if(tg)tg.onclick=function(){d.classList.toggle('nav-open');save('nav',d.classList.contains('nav-open')?'1':'0');};
  if(bd)bd.onclick=function(){d.classList.remove('nav-open');save('nav','0');};
  document.querySelectorAll('.navgroup').forEach(function(b){
    b.onclick=function(){
      var g=b.dataset.group; d.classList.toggle('grp-'+g+'-closed');
      var set=(localStorage.getItem('navclosed')||'').split(',').filter(Boolean), i=set.indexOf(g);
      if(d.classList.contains('grp-'+g+'-closed')){if(i<0)set.push(g);}else if(i>=0)set.splice(i,1);
      save('navclosed',set.join(','));
    };
  });
})();
</script></body></html>"""

PAGES["login"] = """<h1>Admin login</h1><form method="post" class="card" style="max-width:360px;margin:30px auto">
<input type="hidden" name="csrf" value="{{ session.csrf }}"><label>Password<input type="password" name="password" autofocus required></label>
{% if two_step %}<p><label>6-digit code from your phone<input name="code" inputmode="numeric" autocomplete="one-time-code" required></label></p>{% endif %}
<p><button>Log in</button></p></form>"""

PAGES["home"] = """<div id="error" class="live">{% if error %}<div class="flash"><b>Status may be out of date.</b> Server error: {{ error }}</div>{% endif %}</div>
<div id="waiting" class="live">{% for w in waiting %}<div class="flash"><b>PC waiting for approval:</b> {{ pc_number(w) }} for <a href="/{{ 'engineer' if w.owner == 'engineers' else 'site' }}/{{ w.owner_id }}">{{ w.who }}</a></div>{% endfor %}</div>
<div class="card"><div class="row"><h2>Remote modules</h2><span class="mute live" id="count">{{ sites|selectattr('online')|list|length }} of {{ sites|length }} online</span>
<span class="end"></span><a href="/export.csv">Export to Excel (CSV)</a><a class="btn" href="/site/new">Add remote module</a></div>
<div class="row filters" data-list="sites" data-keep="1"><input type="search" data-f="q" placeholder="Search name, client, location, PLC, IP..." aria-label="Search remote modules">
<select data-f="status" aria-label="Status"><option value="">All statuses</option><option>Online</option><option>Offline</option><option>Not set up</option><option>Disabled</option></select>
<select data-f="kind" aria-label="Type"><option value="">All types</option><option>RUT200</option><option>Customer PC</option></select>
<select data-f="grp" aria-label="Group"><option value="">All groups</option>{% for x in sites|map(attribute='grp')|select|unique|sort %}<option>{{ x }}</option>{% endfor %}</select>
<select data-f="by" aria-label="Arrange by"><option value="">Arrange by...</option><option value="kind">Type</option><option value="grp">Group</option><option value="client">Client</option><option value="location">Location</option><option value="status">Status</option></select>
<span class="mute" data-shown></span></div>
<div class="scroll live" id="sites">{% if sites %}<table><tr><th>Status<th>Remote module<th>Client<th>Location<th>Type<th>Devices<th>Last seen<th>Setup file</tr>
{% for s in sites %}{% set kind = 'Customer PC' if s.kind == 'pc' else 'RUT200' %}<tr data-status="{{ 'Disabled' if not s.enabled else 'Not set up' if not s.pubkey else 'Online' if s.online else 'Offline' }}" data-kind="{{ kind }}" data-grp="{{ s.grp }}" data-client="{{ s.client }}" data-location="{{ s.location }}"
data-q="{{ [s.name, s.grp, s.client, s.location, s.contact, s.phone, s.plc, s.serial, s.sim, s.lan_ip, s.devices, kind]|select|join(' ') }}"><td>{% if not s.enabled %}<span class="mute">Disabled</span>{% elif not s.pubkey %}<span class="mute">Not set up</span>
{% elif s.online %}<span class="on">● Online</span>{% else %}<span class="off">● Offline</span>{% endif %}
<td><a href="/site/{{ s.id }}">{{ s.name }}</a>{% if s.grp %}<div class="mute">{{ s.grp }}</div>{% endif %}<td>{{ s.client }}<td>{{ s.location }}<td>{{ kind }}
<td>{% for d in devices.get(s.id, []) %}<div class="{{ 'mute' if d.up is none or not s.online else 'on' if d.up else 'off' }}">{{ d.ip }}: {{ 'unknown' if d.up is none or not s.online else 'online' if d.up else 'no reply' }}</div>{% else %}<span class="mute">None listed</span>{% endfor %}
<td>{{ ago(s.last_seen) }}<td>{% if s.privkey or s.kind == 'pc' %}<a href="/site/{{ s.id }}/file">Download</a>{% else %}<a href="/site/{{ s.id }}">Create</a>{% endif %}</tr>{% endfor %}</table>{% else %}<p>No remote modules yet. Add your first one.</p>{% endif %}</div></div>
<div class="card"><div class="row"><h2>Engineers</h2><span class="end"></span><a class="btn" href="/engineer/new">Add engineer</a></div>
<div class="row filters" data-list="people" data-keep="1"><input type="search" data-f="q" placeholder="Search name, email, phone, remote module..." aria-label="Search engineers">
<select data-f="status" aria-label="Engineer status"><option value="">All statuses</option><option>Online</option><option>Offline</option><option>No PC yet</option><option>Expired</option><option>Blocked</option></select>
<span class="mute" data-shown></span></div>
<div class="scroll live" id="people">{% if people %}<table><tr><th>Status<th>Name<th>Selected remote module<th>Access until<th>Last seen<th>Setup file</tr>
{% for e in people %}<tr data-status="{{ 'Blocked' if not e.enabled else 'Expired' if e.expires < today else 'No PC yet' if not e.pubkey else 'Online' if e.online else 'Offline' }}" data-q="{{ [e.name, e.email, e.phone, e.site]|select|join(' ') }}"><td>{% if not e.enabled %}<span class="off">Blocked</span>{% elif e.expires < today %}<span class="off">Expired</span>
{% elif not e.pubkey %}<span class="mute">No PC yet</span>{% elif e.online %}<span class="on">● Online</span>{% else %}<span class="mute">Offline</span>{% endif %}
<td><a href="/engineer/{{ e.id }}">{{ e.name }}</a><td>{{ e.site or '-' }}<td>{{ e.expires }}<td>{{ ago(e.last_seen) }}<td><a href="/engineer/{{ e.id }}/setup">Download</a>{% if e.id in outdated %} <span class="off">Changed, send again</span>{% endif %}</tr>{% endfor %}</table>
{% else %}<p>No engineers yet.</p>{% endif %}</div></div>
<div class="card"><div class="row"><h2>Recent activity</h2><span class="end"></span><a href="/activity">See all activity</a></div><div class="scroll live" id="activity"><table>{% for v in events %}<tr><td class="mute" style="white-space:nowrap">{{ when(v.ts) }}<td>{{ v.text }}</tr>{% endfor %}</table></div></div>"""

PC_CARD = """<div id="error"></div><div class="card"><h2>Registered PC</h2>
<p class="mute">Only the approved PC can connect. Check that the number matches the one shown on the PC, then approve it once. It stays approved until you remove it{{ ' or access ends' if owner.expires }}.</p>
<div class="live scroll" id="pcs">{% if pcs %}<table><tr><th>Status<th>PC number<th>PC name<th>Registered<th>From address<th></tr>
{% for p in pcs %}{% set on = p.pubkey == owner.pubkey %}<tr><td>{% if on %}<span class="on">Approved</span>{% else %}<span class="off">Waiting</span>{% endif %}
<td>{{ pc_number(p) }}<td>{{ p.name }}<td>{{ when(p.created) }}<td>{{ p.ip }}<td><div class="row">
{% if not on %}<form method="post" action="/pc/{{ p.id }}/approve" {% if owner.pubkey %}onsubmit="return confirm('This replaces the PC or setup file in use now. Continue?')"{% endif %}><input type="hidden" name="csrf" value="{{ session.csrf }}"><button>Approve</button></form>{% endif %}
<form method="post" action="/pc/{{ p.id }}/remove" onsubmit="return confirm('Remove this PC?{{ ' It will be disconnected.' if on }}')"><input type="hidden" name="csrf" value="{{ session.csrf }}"><button class="danger">Remove</button></form></div></tr>{% endfor %}</table>
{% else %}<p>No PC has registered yet. Run the setup file on the PC.</p>{% endif %}
{% if owner.pubkey and owner.pubkey not in pcs|map(attribute='pubkey') %}<p><b>An older setup file is still in use.</b> It keeps working until you approve a PC here.</p>{% endif %}</div></div>"""

PAGES["site"] = """<h1>{{ s.name if s else 'Add remote module' }}</h1>
{% if s %}<div class="card"><h2>Setup file</h2>
{% if s.privkey or s.kind == 'pc' %}<p><a class="btn" href="/site/{{ s.id }}/file">Download setup file</a></p>{% endif %}
{% if s.kind == 'rut' %}<p>First time? Follow the <a href="/manual">step-by-step manual</a>.</p><p>Connect your PC to the RUT200's LAN port, download the file, then run these in PowerShell:</p>
<pre>ssh-keygen -R 192.168.1.1</pre><pre>cmd /c 'ssh -o StrictHostKeyChecking=accept-new root@192.168.1.1 sh -s &lt; "%USERPROFILE%\\Downloads\\setup-{{ s.name }}.sh"'</pre>
{% else %}<p>For the customer's PC next to the PLC, not an engineer's PC. Copy the file there, then:</p>
<ol><li>Double-click <b>nexgenSupportSetup-{{ s.name }}.bat</b>.</li><li>If Windows shows a warning, choose <b>Run</b>, or <b>More info</b> and then <b>Run anyway</b>.</li>
<li>Click <b>Yes</b> when Windows asks for permission, then wait for the <b>PC number</b>.</li><li>Approve that number below.</li></ol>
<p>It installs WireGuard by itself. If that fails, install it first: <a href="https://download.wireguard.com/windows-client/wireguard-installer.exe" rel="noreferrer">Download WireGuard (official)</a></p>
<p>It also removes old NexGen connections from the PC. To remove NexGen from a PC completely, use the <a href="/cleanup">cleanup file</a>.</p>{% endif %}
{% if s.kind == 'rut' %}<form method="post" action="/site/{{ s.id }}/setup" {% if s.pubkey %}onsubmit="return confirm('This remote module will go OFFLINE until the new file is run on it. Continue?')"{% endif %}>
<input type="hidden" name="csrf" value="{{ session.csrf }}"><button {{ 'class=danger' if s.pubkey }}>{{ 'Replace with a new key' if s.pubkey else 'Create setup file' }}</button></form>{% endif %}</div>
{% if s.kind == 'pc' %}""" + PC_CARD + """{% endif %}
<div class="card"><h2>Addresses &amp; live test</h2>{% if webui %}<p><a class="btn" href="{{ webui }}" target="_blank" rel="noreferrer">Open RUT200 admin page</a> <span class="mute">opens {{ webui }} in a new tab &mdash; log in with the RUT200's own password. Works when the module is online and you can reach it over the VPN.</span></p>{% endif %}<p class="mute">The VPN address always leads to this remote module. <b>Ping</b> a device to check it is powered on and reachable right now, without waiting for the status poll.</p>
{% if rows %}<div class="scroll"><table><tr><th>Real address<th>VPN address<th>Last poll<th>Test now</tr>{% for a, b, up in rows %}<tr><td>{{ a }}{{ ' (RUT200)' if a == s.lan_ip }}<td>{% if webui and a == s.lan_ip %}<a href="{{ webui }}" target="_blank" rel="noreferrer">{{ b }}</a>{% else %}{{ b }}{% endif %}<td>{% if not s.online or up is none %}<span class="mute">Unknown</span>{% elif up %}<span class="on">● Online</span>{% else %}<span class="off">● No reply</span>{% endif %}
<td><button type="button" class="plain pingbtn" data-ip="{{ a }}">Ping</button> <span class="pingres mute"></span></tr>{% endfor %}</table></div>{% endif %}
<div class="row" style="margin-top:12px"><input id="pingip" placeholder="Any device IP, e.g. 192.168.0.5" style="max-width:230px"><input id="pingport" placeholder="Port (optional), e.g. 4840" style="max-width:190px"><button type="button" class="plain" id="pinggo">Ping</button> <span id="pingout" class="mute"></span></div>
<p class="mute">Tip: if a device pings but its OPC UA port (4840) shows closed, the device is there but OPC UA is not switched on yet.</p>
<script>
(function(){
var SID="{{ s.id }}", CSRF="{{ session.csrf }}";
function ping(ip,port,el){
  if(!ip){el.className='pingres off';el.textContent='enter an IP';return;}
  el.className='pingres mute';el.textContent='pinging…';
  var b=new URLSearchParams();b.set('csrf',CSRF);b.set('ip',ip);if(port)b.set('port',port);
  fetch('/site/'+SID+'/ping',{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded'},body:b})
   .then(function(r){return r.json();}).then(function(d){
     if(d.error){el.className='pingres off';el.textContent=d.error;return;}
     var t=d.ok?('reachable'+(d.ms?(' ('+d.ms+' ms)'):'')):'no reply';
     if('port_open' in d)t+=' · port '+d.port+(d.port_open?' open':' closed');
     else if(d.port_error)t+=' · '+d.port_error;
     el.className='pingres '+(d.ok?'on':'off');el.textContent=t;
   }).catch(function(e){el.className='pingres off';el.textContent='failed: '+e;});
}
document.querySelectorAll('.pingbtn').forEach(function(btn){btn.onclick=function(){ping(btn.dataset.ip,'',btn.parentNode.querySelector('.pingres'));};});
var g=document.getElementById('pinggo');if(g)g.onclick=function(){ping(document.getElementById('pingip').value.trim(),document.getElementById('pingport').value.trim(),document.getElementById('pingout'));};
})();
</script>
</div>{% endif %}
<form method="post" class="card"><input type="hidden" name="csrf" value="{{ session.csrf }}">
<p class="mute"><b style="color:var(--bad)">*</b> Required</p>
{% macro f(n, t, hint='', d='', only='', need='') %}<label{% if only %} data-only="{{ only }}"{% endif %}>{{ t }} <b class="star">*</b><small>{{ hint }}</small><input name="{{ n }}" value="{{ v[n] if v else d }}"{% if need %} data-need="{{ need }}"{% endif %}></label>{% endmacro %}
<div class="grid">{{ f('name','Remote module name','Letters, numbers, dashes',need='all') }}
<label>Connection type<small>What connects the remote module</small><select name="kind"><option value="rut">RUT200</option><option value="pc" {{ 'selected' if v and v.kind == 'pc' }}>Customer PC</option></select></label>
<label>Group<small>Optional. Any name, such as North or Project A</small><input name="grp" list="groups" value="{{ v.grp if v }}"></label><datalist id="groups">{% for x in groups %}<option value="{{ x }}">{% endfor %}</datalist>
{{ f('client','Client') }}{{ f('location','Location') }}{{ f('contact','Contact person') }}{{ f('phone','Phone') }}
{{ f('plc','PLC model') }}{{ f('serial','RUT200 serial number','10 digits next to SERIAL on its label',only='rut',need='rut') }}{{ f('sim','SIM number',only='rut') }}
{{ f('lan','PLC network','Example: 192.168.0.0/24','192.168.0.0/24',need='all') }}
{{ f('lan_ip','RUT200 address in that network','Must be free','192.168.0.97','rut','all') }}
{{ f('devices','PLC and device addresses','Separate with commas',need='pc') }}
{{ f('ports','Ports','102 = Siemens TIA','102','pc') }}</div>
<script>
const kind = document.querySelector('[name=kind]');
const fit = () => {
  document.querySelectorAll('[data-only]').forEach(x => { x.hidden = x.dataset.only !== kind.value; });
  document.querySelectorAll('[data-need]').forEach(x => { x.required = !x.closest('[hidden]') && ['all', kind.value].includes(x.dataset.need); });
};
kind.addEventListener('change', fit); addEventListener('pageshow', fit); fit();
</script>
<p><label>Notes<textarea name="notes" rows="3">{{ v.notes if v }}</textarea></label></p>
{% if s %}<p><label><input type="checkbox" name="enabled" value="1" {{ 'checked' if v.enabled }}> Remote module enabled</label></p>{% endif %}
<button>Save</button></form>
{% if s %}<form method="post" action="/site/{{ s.id }}/delete" onsubmit="return confirm('Delete this remote module and everyone\\'s access to it?')">
<input type="hidden" name="csrf" value="{{ session.csrf }}"><button class="danger">Delete remote module</button></form>{% endif %}"""

PAGES["engineer"] = """<h1>{{ e.name if e else 'Add engineer' }}</h1>
{% if e %}<div class="card"><h2>Setup file</h2><p>Send it with the <a href="/engineer-manual">engineer PC manual</a>. It installs everything, including WireGuard. A PC that runs it can connect only after you approve it below.</p>
{% if outdated %}<div class="flash">This engineer's remote modules or devices have changed. Download the setup file again and ask them to run it. A PC already approved below stays approved.</div>{% endif %}
<div class="row"><a class="btn" href="/engineer/{{ e.id }}/setup">Download setup file</a><a href="https://download.wireguard.com/windows-client/wireguard-installer.exe" rel="noreferrer">Download WireGuard (official), only if the setup file cannot install it</a></div>
<p>It also removes old NexGen connections from the PC. To remove NexGen from a PC completely, use the <a href="/cleanup">cleanup file</a>.</p></div>
""" + PC_CARD + """{% endif %}
<form method="post" class="card"><input type="hidden" name="csrf" value="{{ session.csrf }}"><p class="mute"><b style="color:var(--bad)">*</b> Required</p><div class="grid">
<label>Name <b class="star">*</b><input name="name" value="{{ v.name if v }}" required></label><label>Email<input name="email" value="{{ v.email if v }}"></label>
<label>Phone<input name="phone" value="{{ v.phone if v }}"></label>
<label>Access until (last day) <b class="star">*</b><input type="date" name="expires" value="{{ v.expires if v else default }}" required></label></div>
<h2 style="margin-top:18px">Remote modules this engineer may use</h2>
<div class="row filters" data-list="allowed"><input type="search" data-f="q" placeholder="Search remote modules..." aria-label="Search remote modules"><span class="mute" data-shown></span></div>
<div class="scroll" id="allowed"><table><tr><th>Allowed<th>Selected<th>Remote module<th>Client</tr>
{% for s in sites %}<tr data-q="{{ [s.name, s.grp, s.client, s.location]|select|join(' ') }}"><td><input type="checkbox" name="sites" value="{{ s.id }}" aria-label="Allow {{ s.name }}" {{ 'checked' if s.id in allowed }}>
<td><input type="radio" onclick="this.closest('tr').querySelector('[type=checkbox]').checked=true" name="active_site" value="{{ s.id }}" aria-label="Select {{ s.name }}" {{ 'checked' if v and v.active_site == s.id }}><td>{{ s.name }}<td>{{ s.client }}</tr>{% endfor %}</table></div>
{% if e %}<p><label><input type="checkbox" name="enabled" value="1" {{ 'checked' if v.enabled }}> Access enabled (untick to block immediately)</label></p>{% endif %}
<p><button>Save</button></p></form>
{% if e %}<form method="post" action="/engineer/{{ e.id }}/delete" onsubmit="return confirm('Delete this engineer?')">
<input type="hidden" name="csrf" value="{{ session.csrf }}"><button class="danger">Delete engineer</button></form>{% endif %}"""

PAGES["log"] = """<h1>Connection log</h1><div class="card"><form class="row filters">
{% for c, t in (('engineer', 'Engineer'), ('site', 'Remote module')) %}<label>{{ t }}<br><select name="{{ c }}"><option value="">All</option>{% for x in names[c] %}<option {{ 'selected' if request.args.get(c) == x }}>{{ x }}</option>{% endfor %}</select></label>{% endfor %}
<label>From<br><input type="date" name="from" value="{{ request.args.get('from', '') }}"></label>
<label>To<br><input type="date" name="to" value="{{ request.args.get('to', '') }}"></label><span class="end"></span><button>Filter</button><a href="{{ request.path }}">Clear</a></form>
<div class="row"><span class="mute">{{ total }} found{{ ', showing the latest 500' if total > 500 }}</span><span class="end"></span>
<a class="btn" href="{{ request.path }}.csv?{{ request.query_string.decode() }}">Export these to Excel (CSV)</a></div>
{% if rows %}<div class="scroll"><table><tr><th>Engineer<th>Remote module<th>From address<th>Connected<th>Disconnected<th>Duration</tr>
{% for r in rows %}<tr><td>{{ r.engineer }}<td>{{ r.site or '-' }}<td>{{ r.address }}<td>{{ when(r.started) }}
<td>{% if r.ended %}{{ when(r.ended) }}<td>{{ (r.ended - r.started) // 60 }} min{% else %}<span class="on">● Connected now</span><td>{% endif %}</tr>{% endfor %}</table></div>
{% else %}<p>No connections found.</p>{% endif %}</div>"""

PAGES["my"] = """<h1>Hello {{ e.name }}</h1><div class="card"><h2>Choose the remote module to work on</h2>
<p>Go offline in TIA Portal before you switch. Access until {{ e.expires }}.</p>
{% if sites %}<div class="row filters" data-list="mine"><input type="search" data-f="q" placeholder="Search remote modules..." aria-label="Search remote modules"><span class="mute" data-shown></span></div>
<div class="scroll" id="mine"><table><tr><th>Status<th>Remote module<th>Client<th>PLC network<th></tr>
{% for s in sites %}<tr data-q="{{ [s.name, s.client, s.location]|select|join(' ') }}"><td>{% if s.online %}<span class="on">● Online</span>{% else %}<span class="off">● Offline</span>{% endif %}
<td>{{ s.name }}<td>{{ s.client }}<td>{{ s.lan }}<td>{% if s.id == e.active_site %}<b class="on">Selected</b>{% else %}<form method="post">
<input type="hidden" name="csrf" value="{{ session.csrf }}"><input type="hidden" name="site" value="{{ s.id }}"><button>Select</button></form>{% endif %}</tr>{% endfor %}</table></div>
{% else %}<p>No remote modules are allocated to you yet. Ask your administrator.</p>{% endif %}</div><p><a href="/engineer-manual">How to connect to the PLC</a> &nbsp; <a href="/login">Admin login</a></p>"""

PAGES["manual"] = """<h1>Set up a new RUT200</h1>
<div class="flash"><b>Do this with the new RUT200 on your desk.</b> Never reset a RUT200 that is already at a client's location. A reset erases its internet settings and you lose contact with it.</div>
<div class="card"><h2>On your desk</h2><ol class="steps">
<li><b>Add the remote module here.</b> Click <a href="/site/new">Add remote module</a>, choose <b>RUT200</b>, fill in the client details and click <b>Save</b>.<ul>
<li><b>RUT200 serial number:</b> the 10 digits next to SERIAL on its label. Each RUT200 can be registered once, and its setup file works only on that RUT200.</li>
<li><b>PLC network:</b> the range the PLC uses, such as <code>192.168.0.0/24</code>.</li>
<li><b>RUT200 address:</b> a free address in that range, such as <code>192.168.0.97</code>. No other device may use it.</li>
<li><b>PLC and device addresses:</b> every device you want to reach. They can be the same as at other remote modules.</li></ul></li>
<li><b>Connect your PC</b> to the RUT200's LAN port with a network cable and switch the RUT200 on.</li>
<li><b>Log in</b> at <a href="http://192.168.1.1" target="_blank" rel="noreferrer">http://192.168.1.1</a>. The first login details are on the RUT200's label. Set a new password and keep it safe.</li>
<li><b>Set up the internet</b> with a SIM card or phone hotspot. It must not use the same range as the PLC network.</li>
<li><b>Update the firmware</b> under <b>System &gt; Firmware</b>, then wait for the RUT200 to restart.</li>
<li><b>Install one package:</b> open <b>System &gt; Package Manager</b> and install <b>IPtables NAT extra</b>.</li>
<li><b>Get the setup file.</b> Open the new remote module's page here and click <b>Create setup file</b>. Keep it in your Downloads folder.</li>
<li><b>Run the two commands</b> shown on the remote module's page, one at a time, in PowerShell on your PC. Type the RUT200's password when asked. Nothing shows as you type.</li>
<li><b>Wait for SUCCESS</b> (up to 2 minutes). "No reply" for the PLCs is normal until they are connected.</li>
<li><b>Check the <a href="/">home page</a>.</b> The remote module should show <span class="on">● Online</span> within a minute or two.</li>
<li><b>Restart the RUT200</b> and check that it comes back online. Then delete the setup file from your PC, because it contains a private key.</li></ol></div>
<div class="card"><h2>At the client's location</h2><ol class="steps">
<li>Connect the PLC, or the PLC's network switch, to the RUT200's LAN port.</li>
<li>Switch the RUT200 on. If the internet is different there, set it up on the RUT200. You don't need to run the setup file again.</li>
<li>Check that the remote module and its devices show as online on the <a href="/">home page</a>.</li>
<li>Open each engineer's page, tick the new remote module under <b>Allowed</b> and save. If <b>Changed, send again</b> appears next to their name, download their setup file and send it to them.</li></ol></div>
<div class="card"><h2>If something goes wrong</h2><div class="scroll"><table><tr><th>What you see<th>What to do</tr>
<tr><td>This file is for the RUT200 with serial...<td>Check the label. Use the setup file of the module that has this serial number. If it says "unreadable", update the firmware.</tr>
<tr><td>WireGuard is missing<td>Update the firmware, or install WireGuard from Package Manager if it is listed. Run the commands again.</tr>
<tr><td>Internet connection also uses the same range<td>Use a SIM or a different hotspot, then run the commands again.</tr>
<tr><td>Permission denied<td>Use the RUT200's own password, not the server's.</tr>
<tr><td>The system cannot find the file<td>Download the setup file again. Check that it is in Downloads and that its name has no <code>(1)</code> in it.</tr>
<tr><td>NOT CONNECTED, or the remote module stays Offline<td>Check that the RUT200 has internet. If it does, try a different SIM or hotspot, because some networks block VPNs.</tr>
<tr><td>Remote module is Online but a PLC shows "no reply"<td>Check the PLC's cable, power and IP address.</tr></table></div></div>"""

PAGES["activity"] = """<h1>Activity log</h1><div class="card"><form class="row filters">
<label>Contains<br><input name="q" value="{{ request.args.get('q', '') }}" placeholder="Remote module, engineer, offline..."></label>
<label>From<br><input type="date" name="from" value="{{ request.args.get('from', '') }}"></label>
<label>To<br><input type="date" name="to" value="{{ request.args.get('to', '') }}"></label><span class="end"></span><button>Filter</button><a href="{{ request.path }}">Clear</a></form>
<div class="row"><span class="mute">{{ total }} found{{ ', showing the latest 500' if total > 500 }}</span><span class="end"></span>
<a class="btn" href="{{ request.path }}.csv?{{ request.query_string.decode() }}">Export these to Excel (CSV)</a></div>
{% if rows %}<div class="scroll"><table>{% for r in rows %}<tr><td class="mute" style="white-space:nowrap">{{ when(r.ts) }}<td>{{ r.text }}</tr>{% endfor %}</table></div>{% else %}<p>Nothing found.</p>{% endif %}</div>"""

PAGES["engineer_manual"] = """<div class="row"><h1>Connect an engineer's PC</h1><span class="end"></span><button class="noprint" onclick="print()">Print or save as PDF</button></div>
<div class="card"><h2>Set up once</h2><ol class="steps">
<li><b>Save your setup file</b> (<code>nexgenSupportSetup-YOUR-NAME.bat</code>) on your Windows PC. It is only for you and works on one PC at a time.</li>
<li><b>Double-click it.</b> If Windows shows a warning, choose <b>Run</b>, or <b>More info</b> and then <b>Run anyway</b>. Click <b>Yes</b> when Windows asks for permission.</li>
<li><b>Send the PC number</b> shown in the window to your administrator. They approve it once. This can take a few minutes to appear.</li>
<li><b>After approval,</b> open <b>NexGen Support</b> on your desktop. The PC stays approved, so you don't need to do this again.</li></ol></div>
<div class="card"><h2>Each time you work</h2><ol class="steps">
<li><b>Connect.</b> Open <b>NexGen Support</b> on your desktop, click <b>Connect</b> and wait for <span class="on">Connected</span>.</li>
<li><b>Choose the remote module.</b> Click <b>Choose remote module</b>, check that the remote module is <span class="on">● Online</span> and click <b>Select</b>. Check the remote module name carefully, because PLCs at different remote modules can have the same address.</li>
<li><b>Open TIA Portal</b> and your project, then select the PLC.</li>
<li><b>Go online.</b> Choose <b>Online &gt; Extended go online</b>:<ul>
<li>Interface type: <b>PN/IE</b></li><li>Interface: your PC's <b>Wi-Fi or Ethernet</b> adapter. The VPN is not in the list.</li>
<li>Address: the PLC's real address, such as <code>192.168.0.1</code></li><li>If TIA Portal offers to add an IP address, choose <b>No</b>.</li></ul></li>
<li><b>Before any download,</b> make sure someone is at the machine and that it is safe.</li>
<li><b>When you finish,</b> go offline in TIA Portal, then click <b>Disconnect</b> in NexGen Support.</li></ol></div>
<div class="card"><h2>If something goes wrong</h2><div class="scroll"><table><tr><th>Problem<th>What to do</tr>
<tr><td>The remote module page does not open<td>Check that NexGen Support says <b>Connected</b>. Try a phone hotspot, because some networks block VPNs. If it still fails, this PC may not be approved, or your access may have ended. Send your administrator the PC number shown in NexGen Support.</tr>
<tr><td>The remote module is not in the list<td>Ask your administrator to give you access to it.</tr>
<tr><td>The remote module is Offline<td>Ask someone there to check the power and internet of the RUT200 or PC.</tr>
<tr><td>The remote module is Online but TIA Portal cannot connect<td>Check that the right remote module is <b>Selected</b> and the PLC is on. If your own network also uses <code>192.168.0.x</code>, try a phone hotspot.</tr>
<tr><td>You received a new setup file<td>Double-click it. It replaces the old connection. The same PC stays approved.</tr>
<tr><td>You have a new PC, or Windows was reinstalled<td>Run the setup file on it and send your administrator the new PC number.</tr>
<tr><td>The VPN connection was not installed<td>Check the internet, then run the setup file again. If it still fails, contact your administrator.</tr>
<tr><td>You want to remove NexGen Support from this PC<td>Ask your administrator for the <a href="/cleanup">cleanup file</a> and double-click it. To use NexGen Support again, run your setup file and send the new PC number.</tr></table></div></div>"""


PAGES["reset_manual"] = """<div class="row"><h1>RUT200 factory reset</h1><span class="end"></span><button class="noprint" onclick="print()">Print or save as PDF</button></div>
<div class="flash"><b>A factory reset erases all router settings except the SIM PIN.</b> Note any APN, VPN or port-forwarding details first. Never factory reset a RUT200 at a client's location unless someone there can set up its internet again.</div>
<div class="card"><h2>Choose a reset option</h2>
<p>If you don't know the admin password, start with the reset button.</p>
<div class="scroll"><table>
<tr><th>Option<th>Admin password needed?<th>Use it when</tr>
<tr><td>Reset button<td>No<td>You can reach the router in person</tr>
<tr><td>Web page<td>Yes<td>You can log in at http://192.168.1.1</tr>
<tr><td>Command (SSH)<td>Yes<td>The web login fails but SSH accepts the password</tr>
<tr><td>SMS<td>Depends on the router's SMS rule<td>The router has a SIM and you can't reach it in person</tr>
<tr><td>Bootloader<td>No<td>Nothing else works; this reinstalls the firmware</tr></table></div></div>
<div class="card"><h2>Before you start</h2>
<p>You need:</p><ul>
<li>A Windows PC connected by cable to the router's LAN port, with the PC's Wi-Fi off.</li>
<li>The router's label, for the LAN MAC and the PASSWORD line (not WIFI PASSWORD).</li>
<li>For the web page and command options, an admin password the router still accepts.</li></ul></div>
<div class="card"><h2>Reset by command</h2>
<p>Open Command Prompt on the PC and run these one at a time.</p><ol class="steps">
<li><b>Check that the PC reaches the router.</b><pre>ping -n 1 192.168.1.1</pre><pre>arp -a 192.168.1.1</pre>The Physical Address must match the LAN MAC on the label. If it doesn't, stop: you are connected to a different device.</li>
<li><b>Remove the old saved key.</b><pre>ssh-keygen -R 192.168.1.1</pre>A "not found" message is fine.</li>
<li><b>Reset the router.</b><pre>ssh root@192.168.1.1 "firstboot -y &amp;&amp; reboot"</pre>Type <code>yes</code> if asked, then enter the admin password and press Enter. Nothing shows while you type. The SSH username is <code>root</code>, not admin.</li>
<li><b>Wait 3 minutes.</b> Keep the power connected while the router restarts.</li></ol></div>
<div class="card"><h2>Reset from the web page</h2><ol class="steps">
<li>Log in at <a href="http://192.168.1.1" target="_blank" rel="noreferrer">http://192.168.1.1</a>.</li>
<li>Go to <b>System &gt; Maintenance &gt; Reset Settings</b>. The menu can vary by firmware.</li>
<li>Choose <b>Factory defaults</b>, not "User's default configuration".</li>
<li>Click <b>Reset</b> and wait a few minutes.</li></ol></div>
<div class="card"><h2>Reset by SMS</h2>
<p>Send this text to the phone number of the SIM in the router:</p>
<pre>&lt;admin password&gt; restore</pre>
<p>This works only if the router's "restore" SMS rule is on and uses the admin password. The command comes from Teltonika's RUT202 guide, so check the rule under <b>Mobile Utilities</b> on your RUT200 before relying on it.</p></div>
<div class="card"><h2>Log in after the reset</h2><ol class="steps">
<li>Open <a href="http://192.168.1.1" target="_blank" rel="noreferrer">http://192.168.1.1</a> in a private browser window.</li>
<li>Log in with username <b>admin</b> and the PASSWORD on the label.</li>
<li>Set a new password when asked, and store it somewhere safe. The label password stops working after this.</li></ol>
<p>Being asked for a new password is the sign that the reset worked.</p></div>
<div class="card"><h2>If something goes wrong</h2><div class="scroll"><table>
<tr><th>What you see<th>What to do</tr>
<tr><td>REMOTE HOST IDENTIFICATION HAS CHANGED<td>Check the MAC address (step 1), remove the old key (step 2), then run the reset again</tr>
<tr><td>Permission denied<td>Try any older admin password; if none work, use the button or bootloader</tr>
<tr><td>Connection refused or a timeout<td>Restart the router and try once more; if it still fails, use the button or bootloader</tr>
<tr><td>Web login still fails after the reset<td>Restart the router in case it blocked the PC, then type the label password by hand in a private window</tr></table></div></div>
<div class="card"><h2>Reset without a password</h2>
<p>Try the button first, then the bootloader. The bootloader steps have not been checked against Teltonika's RUT200 recovery page, so compare them before you start.</p>
<h3>Reset button</h3><ol class="steps">
<li>Power on the router and wait 2 minutes.</li>
<li>Hold <b>RESET</b> with a pin for 12 to 20 seconds, until the signal strength LEDs flash, then release.</li>
<li>Wait 3 minutes, then log in with the label password.</li></ol>
<h3>Bootloader firmware upload</h3><ol class="steps">
<li>Download the RUT200 firmware (the filename starts with RUT2M) from Teltonika's wiki.</li>
<li>Set the PC's Ethernet to IP 192.168.1.2, mask 255.255.255.0.</li>
<li>Unplug the router. Hold <b>RESET</b> while plugging it back in, and release when all the LEDs light or flash together.</li>
<li>Open <a href="http://192.168.1.1/index.html" target="_blank" rel="noreferrer">http://192.168.1.1/index.html</a> and upload the firmware. Turn off any "keep settings" option.</li>
<li>Wait about 5 minutes without cutting the power.</li>
<li>Set the PC's Ethernet back to automatic (DHCP), then log in with the label password.</li></ol></div>
<div class="card"><h2>Sources</h2><p class="mute">Teltonika RUT200 and RUT202 recovery guides, and Jola's factory reset guide. Check the steps marked above against the current Teltonika wiki before relying on them.</p></div>"""


PAGES["machines"] = """<h1>Machines</h1>
<div class="card"><h2>Data collection</h2>
<p class="mute">A machine is a data source on a remote module. The module's RUT200 reads it over OPC UA and sends the values here.</p>
{% if rows %}<div class="scroll"><table><tr><th>Machine<th>Remote module<th>Client<th>Tags<th>Last data</tr>
{% for m in rows %}<tr><td><a href="/machine/{{ m.id }}">{{ m.name }}</a>{% if not m.enabled %} <span class="mute">(off)</span>{% endif %}<td>{{ m.site }}<td>{{ m.client or '' }}<td>{{ m.tags }}<td>{% if m.last %}{{ when(m.last) }}{% else %}<span class="mute">never</span>{% endif %}</tr>{% endfor %}
</table></div>{% else %}<p>No machines yet. Add one below.</p>{% endif %}</div>
{% if sites %}<form method="post" class="card"><input type="hidden" name="csrf" value="{{ session.csrf }}"><h2>Add machine</h2>
<p class="mute"><b style="color:var(--bad)">*</b> Required</p><div class="grid">
<label>Remote module <b class="star">*</b><small>The RUT200 or PC next to the machine</small><select name="site_id" required>{% for s in sites %}<option value="{{ s.id }}">{{ s.name }}{% if s.client %} &mdash; {{ s.client }}{% endif %}</option>{% endfor %}</select></label>
<label>Machine name <b class="star">*</b><small>Any name, such as Press-1</small><input name="name" required></label>
<label>OPC UA address<small>Example: opc.tcp://192.168.0.1:4840</small><input name="endpoint" placeholder="opc.tcp://192.168.0.1:4840"></label>
<label>Read every (seconds)<small>How often to collect</small><input name="interval" type="number" value="60" min="5"></label>
</div><button>Add machine</button></form>
{% else %}<div class="card"><p>Add a <a href="/site/new">remote module</a> first, then attach a machine to it.</p></div>{% endif %}"""

PAGES["machine"] = """<h1>{{ m.name }}</h1>
<p><a href="/machines">&larr; All machines</a> &nbsp;&middot;&nbsp; Remote module: <a href="/site/{{ site.id }}">{{ site.name }}</a> {% if site.online %}<span class="on">&#9679; Online</span>{% else %}<span class="off">&#9679; Offline</span>{% endif %}</p>
<form method="post" class="card"><input type="hidden" name="csrf" value="{{ session.csrf }}"><h2>Settings</h2><div class="grid">
<label>Machine name<input name="name" value="{{ m.name }}" required></label>
<label>OPC UA address<small>Example: opc.tcp://192.168.0.1:4840</small><input name="endpoint" value="{{ m.endpoint or '' }}"></label>
<label>Read every (seconds)<input name="interval" type="number" value="{{ m.interval }}" min="5"></label></div>
<p><label><input type="checkbox" name="enabled" value="1" {{ 'checked' if m.enabled }}> Collection enabled</label></p><button>Save</button></form>
<div class="card"><h2>Tags</h2>
<p class="mute">Each tag is one value to read. The OPC UA node is the address in the PLC, for example <code>ns=3;s=Motor.Speed</code>.</p>
{% if tags %}<div class="scroll"><table><tr><th>Tag<th>OPC UA node<th>Unit<th>Last value<th>When<th></tr>
{% for t in tags %}<tr><td>{{ t.name }}<td class="mute">{{ t.node or '' }}<td>{{ t.unit or '' }}<td>{% if t.last_value is not none %}{{ t.last_value }}{% elif t.last_txt %}{{ t.last_txt }}{% else %}&mdash;{% endif %}<td>{% if t.last_ts %}{{ when(t.last_ts) }}{% else %}&mdash;{% endif %}<td><form method="post" action="/tag/{{ t.id }}/delete" onsubmit="return confirm('Delete this tag?')"><input type="hidden" name="csrf" value="{{ session.csrf }}"><button class="plain">Remove</button></form></tr>{% endfor %}
</table></div>{% else %}<p>No tags yet.</p>{% endif %}
<form method="post" action="/machine/{{ m.id }}/tag" class="row" style="margin-top:10px"><input type="hidden" name="csrf" value="{{ session.csrf }}">
<input name="name" placeholder="Tag name, e.g. Temperature" required>
<input name="node" placeholder="OPC UA node, e.g. ns=3;s=Temp">
<input name="unit" placeholder="Unit" style="max-width:110px"><button>Add tag</button></form></div>
{% if site.kind == 'rut' %}<div class="card"><h2>Set up collection on the RUT200</h2>
<p class="mute">Push this machine's OPC UA and Data to Server settings straight to the RUT200 over the tunnel. The RUT reads the PLC on its own LAN, buffers the values, and sends them here &mdash; no site visit needed.</p>
<div class="flash"><b>First time on this firmware?</b> Click <b>Check the RUT</b> to see what is installed and how its config is named, then compare with <b>Preview</b> before you apply. Applying writes to the live router; <b>Remove</b> undoes it.</div>
<div class="row">
<button type="button" class="btn" id="opcCheck">Check the RUT</button>
<button type="button" class="btn" id="opcPreview">Preview config</button>
<button type="button" class="plain" id="opcApply">Apply to the RUT</button>
<button type="button" class="plain" id="opcRemove">Remove</button>
<span id="opcMsg" class="mute"></span></div>
<pre id="opcOut" class="scroll" style="display:none;max-height:360px;overflow:auto"></pre>
<script>
(function(){
var MID={{ m.id }}, CSRF="{{ session.csrf }}", out=document.getElementById('opcOut'), msg=document.getElementById('opcMsg');
function show(t){out.style.display='block';out.textContent=t;}
function call(path,confirmText,cb){
  if(confirmText && !confirm(confirmText))return;
  msg.textContent='working\u2026';
  var b=new URLSearchParams();b.set('csrf',CSRF);
  fetch('/machine/'+MID+'/opc/'+path,{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded'},body:b})
   .then(function(r){return r.json();}).then(function(d){msg.textContent='';cb(d);})
   .catch(function(e){msg.textContent='';show('failed: '+e);});
}
document.getElementById('opcCheck').onclick=function(){call('check',null,function(d){show(d.error||d.out||'');});};
document.getElementById('opcPreview').onclick=function(){call('preview',null,function(d){if(d.error){show(d.error);return;}show(d.script);msg.textContent=d.tags+' tag(s) \u00b7 '+d.endpoint;});};
document.getElementById('opcApply').onclick=function(){call('apply','This writes OPC UA and Data to Server settings to the live RUT200. Continue?',function(d){show((d.error?'':(d.ok?'Applied. ':'Finished, but did not see the success marker - check the output below. '))+(d.out||d.error||''));});};
document.getElementById('opcRemove').onclick=function(){call('remove','Remove the NexGen OPC config from the RUT200?',function(d){show((d.ok?'Removed. ':'')+(d.out||d.error||''));});};
})();
</script>
</div>{% endif %}
<div class="card"><h2>How the data reaches the server</h2>
<p>Set the RUT200's <b>Data to Server</b> to send to this address (reachable over the tunnel):</p><pre>{{ ingest_url }}</pre>
<p>Use this data token for <b>{{ site.name }}</b>:</p><pre>{{ token }}</pre>
<p>Send JSON in this format:</p><pre>{"token":"{{ token }}","machine":"{{ m.name }}","data":{"Temperature":42.5}}</pre>
<p class="mute">The RUT reads the tags above over OPC UA and posts them here. See the step-by-step <a href="/data-manual">Collect data (OPC UA)</a> guide.</p></div>
<form method="post" action="/machine/{{ m.id }}/delete" onsubmit="return confirm('Delete this machine and all its data?')"><input type="hidden" name="csrf" value="{{ session.csrf }}"><button class="danger">Delete machine</button></form>"""

PAGES["data"] = """<h1>Data reports</h1>
{% if not machines %}<div class="card"><p>No machines yet. <a href="/machines">Add a machine</a> to start collecting data.</p></div>{% else %}
<div class="card"><form class="row"><label>Machine <select name="m" onchange="this.form.submit()">{% for x in machines %}<option value="{{ x.id }}" {{ 'selected' if sel and x.id == sel.id }}>{{ x.site }} &mdash; {{ x.name }}</option>{% endfor %}</select></label>{% if sel %}<span class="end"></span><a class="btn" href="/data/{{ sel.id }}.csv">Export to Excel (CSV)</a>{% endif %}</form></div>
{% if sel %}<div class="card"><h2>Today's summary</h2>
{% if summary %}<div class="scroll"><table><tr><th>Tag<th>Latest<th>Min<th>Max<th>Average<th>Readings today</tr>
{% for t, r, last in summary %}<tr><td>{{ t.name }}{% if t.unit %} ({{ t.unit }}){% endif %}<td>{% if last and last.value is not none %}{{ last.value }}{% elif last and last.txt %}{{ last.txt }}{% else %}&mdash;{% endif %}<td>{{ '%.2f'|format(r.lo) if r.lo is not none else '—' }}<td>{{ '%.2f'|format(r.hi) if r.hi is not none else '—' }}<td>{{ '%.2f'|format(r.avg) if r.avg is not none else '—' }}<td>{{ r.n }}</tr>{% endfor %}
</table></div>{% else %}<p>No tags for this machine yet.</p>{% endif %}</div>
{% if tags %}<div class="card"><h2>Trend</h2><form class="row"><input type="hidden" name="m" value="{{ sel.id }}"><label>Tag <select name="tag" onchange="this.form.submit()">{% for t in tags %}<option value="{{ t.id }}" {{ 'selected' if t.id == tag_id }}>{{ t.name }}</option>{% endfor %}</select></label></form>
{% if spark %}{{ spark|safe }}<p class="mute">Last {{ series|length }} readings.</p>{% else %}<p>Not enough numeric data yet to draw a trend.</p>{% endif %}</div>{% endif %}
{% endif %}{% endif %}"""


PAGES["data_manual"] = """<div class="row"><h1>Collect machine data over OPC UA</h1><span class="end"></span><button class="noprint" onclick="print()">Print or save as PDF</button></div>
<p class="mute">This sets up a RUT200 to read values from a PLC over OPC UA and send them to the NexGen server. Do it once per machine, after the RUT200 is already online in NexGen.</p>
<div class="flash"><b>Menu names vary by RutOS firmware version.</b> The paths below match recent RutOS. If a menu is named slightly differently on your router, look for the closest match and compare before you change anything.</div>
<div class="card"><h2>How the data flows</h2>
<p>PLC &rarr; (OPC UA) &rarr; RUT200 reads the values &rarr; (HTTPS over the NexGen tunnel) &rarr; NexGen server &rarr; <a href="/data">Data reports</a>.</p>
<p>The RUT200 does all the collecting. Nothing is installed on the PLC, and no PC needs to stay running.</p></div>
<div class="card"><h2>Before you start</h2>
<p>You need:</p><ul>
<li>The RUT200 already set up and showing <span class="on">&#9679; Online</span> in NexGen.</li>
<li>A machine added in NexGen (<a href="/machines">Machines &rarr; Add machine</a>), with its tags listed. Open that machine's page to copy its <b>server address</b>, <b>data token</b> and <b>JSON format</b> &mdash; you will paste them in Step 4.</li>
<li><b>OPC UA turned on in the PLC</b>, and its address, usually <code>opc.tcp://PLC-IP:4840</code> (for example <code>opc.tcp://192.168.0.1:4840</code>).</li>
<li>The <b>OPC UA node for each value</b> you want, as a namespace index and identifier, for example namespace <code>3</code>, identifier <code>Motor.Speed</code>. The PLC programmer or the PLC's OPC UA server list has these.</li></ul>
<p class="mute">Log in to the RUT200 at <a href="http://192.168.1.1" target="_blank" rel="noreferrer">http://192.168.1.1</a> (username <b>admin</b>). If you are not on site, you can reach the same pages over the tunnel.</p></div>
<div class="card"><h2>Step 1 &mdash; Add the OPC UA Client package</h2><ol class="steps">
<li>Go to <b>System &gt; Package Manager</b>.</li>
<li>Find <b>OPC UA</b> (or <b>OPC UA Client</b>) in the list and click <b>Install</b>. If it is already installed, skip this step.</li>
<li>Wait for it to finish. An <b>OPC UA</b> entry now appears under <b>Services</b>.</li></ol>
<p class="mute">The RUT200 needs internet (its SIM or WAN) to download the package.</p></div>
<div class="card"><h2>Step 2 &mdash; Point the RUT200 at the PLC</h2><ol class="steps">
<li>Go to <b>Services &gt; OPC UA</b> (the <b>Client</b> section).</li>
<li>Add a server and fill in:<ul>
<li><b>Name:</b> any name, such as <code>plc</code></li>
<li><b>Enabled:</b> on</li>
<li><b>Host / Endpoint:</b> the PLC's OPC UA address, such as <code>opc.tcp://192.168.0.1:4840</code></li>
<li><b>Security policy:</b> <b>None</b> to start with, unless the PLC requires one</li>
<li><b>Authentication:</b> <b>Anonymous</b>, unless the PLC needs a username and password</li></ul></li>
<li><b>Save &amp; Apply.</b></li></ol></div>
<div class="card"><h2>Step 3 &mdash; Add one reading per value, then test</h2><ol class="steps">
<li>Open the server you just added and add a <b>request</b> (also called a value group).</li>
<li>For each value, add a <b>node</b> with:<ul>
<li><b>Namespace index:</b> the number from the PLC, such as <code>3</code></li>
<li><b>Identifier:</b> the node name or number, such as <code>Motor.Speed</code></li>
<li>Give it a <b>label</b> that matches the tag name you used in NexGen, such as <code>Temperature</code>. Matching names keep the reports tidy.</li></ul></li>
<li><b>Save &amp; Apply</b>, then use the <b>Test</b> button. It should show the current values from the PLC. If it shows an error, re-check the endpoint, the namespace and the identifier.</li></ol>
<p class="mute">Add every tag you listed on the machine's page in NexGen. You can add more later.</p></div>
<div class="card"><h2>Step 4 &mdash; Send the readings to NexGen</h2><ol class="steps">
<li>Go to <b>Services &gt; Data to Server</b> and add a new entry.</li>
<li><b>Data source:</b> choose <b>OPC UA</b>, and pick the request / value group from Step 3.</li>
<li><b>Protocol:</b> <b>HTTP(S)</b>. <b>Method:</b> <b>POST</b>.</li>
<li><b>Server address / URL:</b> paste the address from the machine's page. It looks like:<pre>http://10.50.0.1:8080/ingest</pre></li>
<li><b>Content type / header:</b> <code>application/json</code>.</li>
<li><b>JSON format:</b> set it to send the token, the machine name and the readings, matching the example on the machine's page:<pre>{"token":"YOUR-DATA-TOKEN","machine":"Press-1","data":{"Temperature":%value%}}</pre>Use the real <b>data token</b> and <b>machine name</b> from the machine's page. Put each tag inside <code>data</code>, using the same names as your tags. RutOS fills in the live values; the exact placeholder (such as <code>%value%</code> or a segment picker) depends on the firmware.</li>
<li><b>Period:</b> how often to send, for example every <b>60</b> seconds. Keep it the same as, or close to, the machine's read interval in NexGen.</li>
<li><b>Save &amp; Apply.</b></li></ol>
<p class="mute">The address <code>10.50.0.1</code> is the NexGen server inside the tunnel, so this only works while the RUT200 is connected to NexGen. The data token is like a password for this site's data &mdash; keep it private.</p></div>
<div class="card"><h2>Step 5 &mdash; Check it in NexGen</h2><ol class="steps">
<li>Wait one or two periods (a minute or two).</li>
<li>Open <a href="/machines">Machines</a>. The machine's <b>Last data</b> time should update.</li>
<li>Open <a href="/data">Data reports</a>, choose the machine, and you should see values, today's summary and a trend.</li></ol></div>
<div class="card"><h2>If something goes wrong</h2><div class="scroll"><table>
<tr><th>What you see<th>What to do</tr>
<tr><td>Test in Step 3 fails<td>Re-check the endpoint address, the namespace index and the identifier. Confirm OPC UA is enabled in the PLC and that the RUT200 can reach the PLC's address.</tr>
<tr><td>Test works, but no data in NexGen<td>Check the RUT200 is <b>Online</b> in NexGen. Re-check the URL ends in <code>/ingest</code> and the <b>data token</b> is exact. Make sure the method is <b>POST</b> and the content type is <code>application/json</code>.</tr>
<tr><td>Data arrives under a machine name you did not expect<td>The <b>machine</b> value in the JSON does not match. Set it to the exact machine name shown in NexGen, or rename the machine to match.</tr>
<tr><td>Values appear as text, not numbers<td>The trend only draws numeric values. Check the node returns a number, not a string, in the PLC.</tr>
<tr><td>No OPC UA menu under Services<td>Install the package first (Step 1). It needs the router to have internet.</tr></table></div></div>
<div class="card"><h2>Notes</h2><ul>
<li>You do not open any ports on site. The RUT200 sends the data out through the NexGen tunnel.</li>
<li>Readings are kept on the server for about 90 days, then the oldest are removed automatically.</li>
<li>Menu names and the JSON format field differ between RutOS versions. Compare these steps with the pages on your router before relying on them.</li></ul></div>"""


PAGES["opc_test"] = """<h1>Test OPC UA &amp; pick tags</h1>
<p class="mute">Connect to a PLC from the server, browse its OPC UA addresses, and drag the values you want onto a machine &mdash; no typing node IDs by hand.</p>
<div class="card"><h2>1. Connect to a PLC</h2>
{% if sites %}<div class="grid">
<label>Remote module<select id="site"><option value="">Choose&hellip;</option>{% for s in sites %}<option value="{{ s.id }}">{{ s.name }}{% if s.client %} &mdash; {{ s.client }}{% endif %}</option>{% endfor %}</select></label>
<label>PLC / device<select id="dev"><option value="">&mdash;</option></select></label>
<label>OPC UA address<input id="ep" placeholder="opc.tcp://10.60.1.1:4840"></label>
</div>
<p><button id="go">Connect &amp; browse</button> <span id="st" class="mute"></span></p>
<p class="mute">The address is reached over the tunnel. Port 4840 is already open on RUT200 modules; on a customer PC module, add 4840 to its device ports.</p>
{% else %}<p>Add a <a href="/site/new">remote module</a> first.</p>{% endif %}</div>
<div id="work" hidden><div class="opcwrap">
<div class="card opccol"><h2>2. OPC UA addresses</h2><p class="mute">Click or drag a value (&#9679;) onto the machine on the right.</p><div id="tree" class="tree"></div></div>
<div class="card opccol"><h2>3. Add to a machine</h2>
<label>Machine<select id="mach"><option value="">Choose&hellip;</option>{% for m in machines %}<option value="{{ m.id }}">{{ m.site }} &mdash; {{ m.name }}</option>{% endfor %}</select></label>
<div id="drop" class="drop">Drop values here</div>
<ul id="pend" class="pend"></ul>
<button id="save" disabled>Save tags</button> <span id="sst" class="mute"></span>
<p class="mute">No machine yet? <a href="/machines">Add one</a>.</p></div>
</div></div>
<style>
.opcwrap{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-bottom:0}
@media(max-width:760px){.opcwrap{grid-template-columns:1fr}}
.opccol{margin-bottom:0}
.tree{max-height:460px;overflow:auto;border:1px solid var(--line);border-radius:6px;padding:8px;background:#fff;margin-top:8px}
.tree ul{list-style:none;margin:0;padding-left:16px}.tree>ul{padding-left:0}
.tree li{padding:2px 0}
.tree .v{cursor:grab;color:var(--accent);border:1px solid transparent;border-radius:5px;padding:1px 6px;display:inline-block}
.tree .v:hover{background:#eaf2fb;border-color:var(--line)}
.tree .f{font-weight:600}.tree .val{color:var(--mute);font-size:12px}
.drop{border:2px dashed var(--line);border-radius:8px;padding:18px;text-align:center;color:var(--mute);margin:10px 0}
.drop.over{border-color:var(--accent);background:#eaf2fb;color:var(--accent)}
.pend{list-style:none;margin:0 0 10px;padding:0}
.pend li{display:flex;gap:8px;align-items:center;border-top:1px solid var(--line);padding:6px 0}
.pend .x{margin-left:auto;cursor:pointer;color:var(--bad);font-weight:700}
</style>
<script>
(function(){
var SMAP={{ smap|tojson }}, CSRF="{{ session.csrf }}";
var $=function(id){return document.getElementById(id);};
var site=$('site'),dev=$('dev'),ep=$('ep'),go=$('go'),st=$('st'),work=$('work'),tree=$('tree');
var drop=$('drop'),pend=$('pend'),save=$('save'),sst=$('sst'),mach=$('mach'),items=[];
if(site){site.onchange=function(){
  dev.innerHTML='<option value=\"\">&mdash;</option>';var s=SMAP[site.value];
  if(s){s.devices.forEach(function(d){var o=document.createElement('option');o.value=d.addr;o.textContent=d.ip+'  ('+d.addr+')';dev.appendChild(o);});
    if(s.devices[0]){dev.value=s.devices[0].addr;ep.value='opc.tcp://'+s.devices[0].addr+':4840';}}
};}
if(dev){dev.onchange=function(){if(dev.value)ep.value='opc.tcp://'+dev.value+':4840';};}
if(go){go.onclick=function(){
  var a=ep.value.trim();if(!a){st.textContent='Enter an address or pick a device.';return;}
  st.textContent='Connecting…';go.disabled=true;tree.innerHTML='';
  var b=new URLSearchParams();b.set('csrf',CSRF);b.set('endpoint',a);
  fetch('/opc/browse',{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded'},body:b})
   .then(function(r){return r.json();}).then(function(d){go.disabled=false;
     if(d.error){st.textContent=d.error;work.hidden=true;return;}
     st.textContent='Connected. Found '+(d.count||0)+' nodes.';work.hidden=false;
     tree.innerHTML='';tree.appendChild(renderList(d.tree));
   }).catch(function(e){go.disabled=false;st.textContent='Request failed: '+e;});
};}
function renderList(nodes){var ul=document.createElement('ul');nodes.forEach(function(n){ul.appendChild(renderNode(n));});return ul;}
function renderNode(n){var li=document.createElement('li');
  if(n['var']){
    var sp=document.createElement('span');sp.className='v';sp.draggable=true;sp.title=n.node;
    sp.textContent='● '+n.name+((n.value!==undefined&&n.value!=='')?('  = '+n.value):'');
    sp.ondragstart=function(e){e.dataTransfer.setData('text/plain',JSON.stringify({name:n.name,node:n.node}));};
    sp.onclick=function(){add({name:n.name,node:n.node});};
    li.appendChild(sp);
    var nd=document.createElement('span');nd.className='val';nd.textContent='  '+n.node;li.appendChild(nd);
  }else{var f=document.createElement('span');f.className='f';f.textContent=n.name;li.appendChild(f);
    if(n.children&&n.children.length)li.appendChild(renderList(n.children));}
  return li;}
function add(t){if(!t||!t.node)return;if(items.some(function(x){return x.node===t.node;}))return;items.push(t);draw();}
function draw(){pend.innerHTML='';items.forEach(function(t,i){
    var li=document.createElement('li');li.textContent=t.name+' ';
    var c=document.createElement('span');c.className='val';c.textContent=t.node;li.appendChild(c);
    var x=document.createElement('span');x.className='x';x.textContent='✕';x.onclick=function(){items.splice(i,1);draw();};li.appendChild(x);
    pend.appendChild(li);});
  save.disabled=!(items.length&&mach.value);}
if(mach){mach.onchange=draw;}
if(drop){
  drop.ondragover=function(e){e.preventDefault();drop.classList.add('over');};
  drop.ondragleave=function(){drop.classList.remove('over');};
  drop.ondrop=function(e){e.preventDefault();drop.classList.remove('over');try{add(JSON.parse(e.dataTransfer.getData('text/plain')));}catch(x){}};
}
if(save){save.onclick=function(){
  if(!mach.value||!items.length)return;save.disabled=true;sst.textContent='Saving…';
  var b=new URLSearchParams();b.set('csrf',CSRF);b.set('tags',JSON.stringify(items));
  fetch('/machine/'+mach.value+'/tags',{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded'},body:b})
   .then(function(r){return r.json();}).then(function(d){
     if(d.ok){sst.textContent='Added '+d.added+' tag(s). Open the machine to see them.';items=[];draw();}
     else{sst.textContent=d.error||'Failed';save.disabled=false;}
   }).catch(function(e){sst.textContent='Failed: '+e;save.disabled=false;});
};}
})();
</script>"""
