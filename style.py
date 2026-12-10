"""Look and feel."""
CSS = """<style>
@import url('https://fonts.googleapis.com/css2?family=Kalam:wght@400;700&family=Nunito:wght@400;600;700&display=swap');
.stApp {background:#F7F9FC; color:#33405C; font-family:'Nunito',sans-serif;}
h1,h2,h3,[data-testid="stMetricValue"] {font-family:'Kalam',cursive !important; color:#33405C;}
[data-testid="stMetric"] {background:#fff; border:2px solid #DCE6F2; border-radius:18px 6px 18px 6px;
  padding:14px 18px; transition:transform .2s;}
[data-testid="stMetric"]:hover {transform:translateY(-3px) rotate(-.4deg);}
.hero {background:#E6F2EE; border-radius:28px 10px 28px 10px; padding:24px 32px; margin-bottom:18px;
  animation:rise .7s ease-out;}
.hero h1 {font-size:3rem; margin:0; padding:0;}
.hero p {margin:0; font-size:1.05rem;}
.route {width:100%; height:44px;}
.route path {fill:none; stroke:#8E9BD8; stroke-width:3; stroke-linecap:round;
  stroke-dasharray:700; animation:draw 2.2s ease-out;}
@keyframes rise {from {opacity:0; transform:translateY(12px);}}
@keyframes draw {from {stroke-dashoffset:700;} to {stroke-dashoffset:0;}}
@media (prefers-reduced-motion:reduce) {* {animation:none !important; transition:none !important;}}
</style>"""


def hero():
    return ('<div class="hero"><h1>MapSaathi</h1>'
            '<p>Find, check and report map data problems around Hyderabad.</p>'
            '<svg class="route" viewBox="0 0 600 44"><path d="M8 32 C90 -4 160 52 260 22 S440 4 590 24"/>'
            '<circle cx="8" cy="32" r="6" fill="#6FA8A0"/><circle cx="590" cy="24" r="6" fill="#E8837A"/></svg></div>')
