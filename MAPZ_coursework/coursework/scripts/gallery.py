"""Assemble offline SVG gallery from locally rendered models."""
from pathlib import Path
import base64,json,xml.etree.ElementTree as ET
cw=Path(__file__).resolve().parents[1]
items=json.loads((cw/'docs/figures.json').read_text(encoding='utf-8'))
labels=['Варіанти використання','Предметні класи','Стани, події та ролі','Серверні контракти','Знімок об’єктів','Компоненти','Розгортання','Бронювання UC03','Право читача','Транзакція резерву','Стани сповіщення','Обробка черги','Скасування UC07','Спроба доставки','Контекст','Контейнери','Модулі']
notes=[
'Читач успадковує доступ до каталогу. UC03 включає перевірку права та реєстрацію сповіщення.',
'Одне видання має багато примірників. На кожний примірник припадає щонайбільше один активний резерв.',
'Користувач бачить три статуси. Обробник розрізняє шість фаз, щоб зберігати історію пауз і повторів.',
'Два сховища обслуговують операції прототипу. MessageGateway відокремлює початок надсилання від отримання результату.',
'О 10:05 підтвердження не надіслано. О 10:10 можна повторити спробу. Бронювання чинне протягом 48 годин.',
'Черга зберігається у PostgreSQL. Відповідь провайдера не входить до транзакції бронювання.',
'API та обробник використовують один JAR. Компонент шлюзу в локальній конфігурації демонстраційний.',
'D5 дозволяє два повторні вибори за один виклик процесу. Третій конфлікт завершує цей виклик.',
'Читацький квиток чинний і в останній день строку. Три активні резерви вичерпують ліміт.',
'Резерв і сповіщення фіксуються разом. При помилці запису зміни відкочуються.',
'Точна межа T11 включає момент retryAt. T09 і T10 не викликають повторного входу в стан.',
'Виклик process охоплює до трьох спроб. За наступного запуску локальний ліміт оновлюється.',
'Власник і поточний стан перевіряються під блокуванням. Історія повідомлень зберігається.',
'Шлюз одразу повертає future. Результат або тайм-аут у 30 секунд завершує очікування.',
'Чотири ролі людей і один зовнішній сервіс утворюють оточення системи.',
'Сервіси web, app, worker та db відповідають конфігурації Docker Compose.',
'У межах JAR виділено п’ять логічних модулів. Вісім внутрішніх залежностей не утворюють циклу.']
for item,label,note in zip(items,labels,notes,strict=True):
    path=cw/'build/diagrams'/(item['name']+'.svg')
    _,_,w,h=map(float,ET.parse(path).getroot().get('viewBox').split())
    item.update(label=label,note=note,w=w,h=h,img=base64.b64encode(path.read_bytes()).decode())
template="""<!doctype html><html lang="uk"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Бібліотека · Моделі курсової роботи</title><style>
*{box-sizing:border-box}body{margin:0;color:#142e3a;background:#edf2f2;font:15px/1.48 system-ui,sans-serif;height:100dvh;display:grid;grid-template-columns:275px 1fr}aside{background:#102e3b;padding:24px 14px;overflow:auto;color:white}header{padding:0 12px 19px;border-bottom:1px solid #33515b}header strong{display:block;font:normal 29px Georgia,serif;letter-spacing:-.7px}small,.group,#tag{font-size:11px;font-weight:650;letter-spacing:1.55px;text-transform:uppercase}small,.group{color:#9cc8c5}.group{margin:17px 10px 6px}button,select{font:inherit;border:0;border-radius:6px;cursor:pointer}button:focus-visible,select:focus-visible{outline:3px solid #d98440}nav button{display:flex;align-items:center;background:transparent;color:#e2ebef;text-align:left;width:100%;padding:8px 10px;gap:8px;font-size:14px}nav button span{font-size:12px;width:33px;color:#90b3bd;font-variant-numeric:tabular-nums}nav button:hover{background:#214857}nav button.active{background:#c9e8e3;color:#0c313a;font-weight:600}nav button.active span{color:#206259}main{min-width:0;min-height:0;padding:24px 30px 18px;display:grid;grid-template-rows:auto minmax(0,1fr) auto;gap:16px}.top,footer,.tools{display:flex;align-items:center;gap:8px}.top,footer{justify-content:space-between}#tag{color:#226a68}h1{font:500 clamp(20px,2.1vw,30px)/1.2 Georgia,serif;margin:5px 0}.tools{flex-shrink:0}.tools button,footer button{border:1px solid #cfdbdb;background:#fff;color:#1b3c4b;padding:7px 12px}.tools button:hover,footer button:hover{background:#def1ef}#scale{font-size:13px;font-variant-numeric:tabular-nums;min-width:43px;text-align:center}#pane{overflow:auto;background:white;border:1px solid #d6dfdf;border-radius:10px;display:flex;padding:15px}img{margin:auto;flex:none;user-select:none;display:block}footer{min-height:55px}#note{font-size:14px;max-width:760px;margin:0;color:#334e58}.pages{display:flex;gap:7px;align-items:center;white-space:nowrap}#counter{font-size:13px;font-variant-numeric:tabular-nums}select{display:none}button:disabled{opacity:.42;cursor:default}
@media(max-width:930px){body{grid-template-columns:230px 1fr}.top{align-items:flex-start;flex-direction:column}main{padding:16px}nav button{font-size:13px}}@media(max-width:700px){body{grid-template-columns:100%;grid-template-rows:auto minmax(0,1fr)}aside{display:flex;padding:11px;gap:10px;align-items:center}header{padding:0;border:0}header strong{font-size:18px}nav,small{display:none}select{display:block;min-width:0;flex:1;background:#e8f4f3;color:#173b45;padding:8px;font-size:13px}main{gap:10px;padding:12px}.tools button,footer button{padding:6px 11px}footer{flex-direction:column;align-items:start}#note{font-size:13px}#pane{padding:5px}.pages{align-self:flex-end}}
</style></head>
<body><aside><header><small>МАПЗ · ІПЗ-23-3</small><strong>Бібліотека</strong></header><nav id="nav" aria-label="Діаграми"></nav><select id="models" aria-label="Діаграма"></select></aside>
<main><div class="top"><div><div id="tag"></div><h1 id="title"></h1></div><div class="tools">
<button id="minus" aria-label="Зменшити">−</button><span id="scale"></span><button id="plus" aria-label="Збільшити">+</button><button id="fit">Умістити</button><button id="full">100 %</button></div></div>
<div id="pane" tabindex="0"><img id="image" alt="Діаграма"></div>
<footer><p id="note"></p><div class="pages"><button id="prev" aria-label="Попередня">←</button><span id="counter"></span><button id="next" aria-label="Наступна">→</button></div></footer></main>
<script>
const data=__DATA__, el=id=>document.getElementById(id), pane=el('pane'), pic=el('image');
let i=0,zoom=1,autoFit=true;
data.forEach((v,n)=>{
 if([0,1,7,14].includes(n)){let g=document.createElement('div');g.className='group';g.textContent=({0:'Вимоги',1:'Структура',7:'Поведінка',14:'Архітектура C4'})[n];el('nav').append(g)}
 let b=document.createElement('button'),a=document.createElement('span');a.textContent=v.number;b.append(a,v.label);b.onclick=()=>openModel(n);el('nav').append(b);
 el('models').add(new Option(v.number+' · '+v.label,n));
});
const buttons=[...el('nav').querySelectorAll('button')];
function resize(k){let v=data[i];autoFit=k==null;const g=parseFloat(getComputedStyle(pane).paddingLeft)*2+3;
 let x=(pane.scrollLeft+pane.clientWidth/2)/Math.max(pic.clientWidth,pane.clientWidth),y=(pane.scrollTop+pane.clientHeight/2)/Math.max(pic.clientHeight,pane.clientHeight);
 zoom=autoFit?Math.max(.01,Math.min((pane.clientWidth-g)/v.w,(pane.clientHeight-g)/v.h)):Math.max(.05,Math.min(4,k));
 pic.style.width=v.w*zoom+'px';pic.style.height=v.h*zoom+'px';el('scale').textContent=Math.round(zoom*100)+'%';
 pane.scrollLeft=autoFit?0:x*pic.clientWidth-pane.clientWidth/2;pane.scrollTop=autoFit?0:y*pic.clientHeight-pane.clientHeight/2}
function openModel(n){if(n<0||n>=data.length)return;i=n;let v=data[i];buttons.forEach((b,j)=>b.classList.toggle('active',i===j));el('models').value=i;el('tag').textContent='Рисунок '+v.number+'   /   '+v.name+'.puml';el('title').textContent=v.title;el('note').textContent=v.note;pic.alt=v.title;pic.src='data:image/svg+xml;base64,'+v.img;el('counter').textContent=(n+1)+' / '+data.length;el('prev').disabled=i===0;el('next').disabled=i===data.length-1;resize(null);buttons[i].scrollIntoView({block:'nearest'})}
el('prev').onclick=()=>openModel(i-1);el('next').onclick=()=>openModel(i+1);el('minus').onclick=()=>resize(zoom/1.35);el('plus').onclick=()=>resize(zoom*1.35);el('fit').onclick=()=>resize(null);el('full').onclick=()=>resize(1);el('models').onchange=e=>openModel(+e.target.value);pic.ondblclick=()=>resize(autoFit?1:null);
new ResizeObserver(()=>{if(autoFit)resize(null)}).observe(pane);
document.addEventListener('keydown',e=>{if(e.target.tagName==='SELECT'||e.target===pane)return;if(e.key==='ArrowRight')openModel(i+1);if(e.key==='ArrowLeft')openModel(i-1)});openModel(0)
</script></body></html>"""
(cw/'build/MAPZ_models.html').write_text(template.replace('__DATA__',json.dumps(items,ensure_ascii=False)),encoding='utf-8')
