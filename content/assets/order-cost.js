(()=>{
const body=document.querySelector('.article-body')
if(!body)return
const panels=[
  [
    "Pet minuta koje",
    "rad",
    "<div class=\"meta\">Kalkulator 01</div><h3>Koliko narudžbi obrađuješ?</h3><form><label>Poslanih narudžbi dnevno<input type=\"number\" value=\"300\" min=\"1\" max=\"10000000\" step=\"1\" required></label><label>Radnih dana mjesečno<input type=\"number\" value=\"22\" min=\"1\" max=\"31\" step=\"1\" required></label><label>Minuta po narudžbi<input type=\"number\" value=\"5\" min=\"0\" max=\"10000000\" step=\"any\" required></label><label>Trošak sata (€)<input type=\"number\" value=\"15\" min=\"0\" max=\"10000000\" step=\"any\" required></label><button type=\"reset\">Vrati ovaj primjer ↺</button></form><div class=\"result\" aria-live=\"polite\"></div><small>Ovi podaci vrijede za cijeli članak. U dnevni prosjek uključi i sezonske vrhunce. Unesi cijenu osnovnog sata bez dodataka koje računaš niže.</small><a class=\"jump\" href=\"#ukupno\">Pogledaj ukupni trošak ↓</a>"
  ],
  [
    "Gdje mi je paket",
    "dostava",
    "<div class=\"meta\">Kalkulator 02</div><h3>Koliko vremena odlazi na praćenje?</h3><form><label>E-mailova mjesečno<input type=\"number\" value=\"330\" min=\"0\" max=\"10000000\" step=\"1\" required></label><label>Minuta po e-mailu<input type=\"number\" value=\"6\" min=\"0\" max=\"10000000\" step=\"any\" required></label><label>Poziva mjesečno<input type=\"number\" value=\"198\" min=\"0\" max=\"10000000\" step=\"1\" required></label><label>Minuta po pozivu<input type=\"number\" value=\"8\" min=\"0\" max=\"10000000\" step=\"any\" required></label><label>Dodatnih provjera mjesečno<input type=\"number\" value=\"66\" min=\"0\" max=\"10000000\" step=\"1\" required></label><label>Minuta po provjeri<input type=\"number\" value=\"18\" min=\"0\" max=\"10000000\" step=\"any\" required></label><button type=\"reset\">Vrati ovaj primjer ↺</button></form><div class=\"result\" aria-live=\"polite\"></div><small>Unesi broj kontakata za odabrani mjesec. Broj ostaje isti kad mijenjaš promet. Isključi vrijeme rješavanja pogrešnih isporuka.</small><a class=\"jump\" href=\"#ukupno\">Pogledaj ukupni trošak ↓</a>"
  ],
  [
    "Koliko me košta kad pošaljem",
    "pogreske",
    "<div class=\"meta\">Kalkulator 04</div><h3>Koliko koštaju pogrešne i odbijene pošiljke?</h3><form><label>Pogrešnih pošiljaka (%)<input type=\"number\" value=\"1\" min=\"0\" max=\"100\" step=\"any\" required></label><label>Dodatne dostave i ambalaža po zamjeni (€)<input type=\"number\" value=\"12\" min=\"0\" max=\"10000000\" step=\"any\" required></label><label>Dodatne minute po zamjeni<input type=\"number\" value=\"32\" min=\"0\" max=\"10000000\" step=\"any\" required></label><label>Odbijenih pošiljaka mjesečno<input type=\"number\" value=\"40\" min=\"0\" max=\"10000000\" step=\"1\" required></label><label>Povrat odbijene pošiljke (€)<input type=\"number\" value=\"4\" min=\"0\" max=\"10000000\" step=\"any\" required></label><label>Minute pregleda po povratu<input type=\"number\" value=\"8\" min=\"0\" max=\"10000000\" step=\"any\" required></label><button type=\"reset\">Vrati ovaj primjer ↺</button></form><div class=\"result\" aria-live=\"polite\"></div><small>Upiši samo dodatne troškove nakon prvog slanja. Isti povrat ne smije biti u obje skupine.</small><a class=\"jump\" href=\"#ukupno\">Pogledaj ukupni trošak ↓</a>"
  ],
  [
    "Black Friday završava",
    "vrh",
    "<div class=\"meta\">Kalkulator 03</div><h3>Koliko košta sezonski zaostatak?</h3><form><label>Narudžbi u petak<input type=\"number\" value=\"500\" min=\"0\" max=\"10000000\" step=\"1\" required></label><label>Ljudi u petak<input type=\"number\" value=\"4\" min=\"0\" max=\"10000000\" step=\"1\" required></label><label>Narudžbi u subotu<input type=\"number\" value=\"200\" min=\"0\" max=\"10000000\" step=\"1\" required></label><label>Ljudi u subotu<input type=\"number\" value=\"4\" min=\"0\" max=\"10000000\" step=\"1\" required></label><label>Sati obrade po osobi dnevno<input type=\"number\" value=\"7\" min=\"0\" max=\"24\" step=\"any\" required></label><label>Dodatak iznad osnovne satnice (€)<input type=\"number\" value=\"7.5\" min=\"0\" max=\"10000000\" step=\"any\" required></label><label>Takvih vikenda godišnje<input type=\"number\" value=\"1\" min=\"0\" max=\"52\" step=\"1\" required></label><button type=\"reset\">Vrati ovaj primjer ↺</button></form><div class=\"result\" aria-live=\"polite\"></div><small>Zaostatak se obrađuje redovnim tempom. Upiši 0 za dodatak ako ga rješavaš u redovnoj smjeni. Ne uključuj sate koji se već vode kao zamjena.</small><a class=\"jump\" href=\"#ukupno\">Pogledaj ukupni trošak ↓</a>"
  ],
  [
    "Tko radi kad",
    "zamjena",
    "<div class=\"meta\">Kalkulator 05</div><h3>Koliko posla ostaje kad netko izostane?</h3><form><label>Dana odsutnosti godišnje<input type=\"number\" value=\"30\" min=\"0\" max=\"365\" step=\"1\" required></label><label>Sati obrade po danu<input type=\"number\" value=\"6\" min=\"0\" max=\"24\" step=\"any\" required></label><label>Minuta po narudžbi na zamjeni<input type=\"number\" value=\"7.5\" min=\"0.01\" max=\"10000000\" step=\"any\" required></label><label>Puna cijena dodatnog sata (€)<input type=\"number\" value=\"22.5\" min=\"0\" max=\"10000000\" step=\"any\" required></label><label>Sati pomoći dnevno<input type=\"number\" value=\"1\" min=\"0\" max=\"24\" step=\"any\" required></label><label>Sat pomoći (€)<input type=\"number\" value=\"20\" min=\"0\" max=\"10000000\" step=\"any\" required></label><button type=\"reset\">Vrati ovaj primjer ↺</button></form><div class=\"result\" aria-live=\"polite\"></div><small>Zamjena radi u redovnoj smjeni. Računam samo dodatne sate zaostatka i pomoć druge osobe izvan redovne obrade. Ne uključuj mentorstvo ili sezonski rad.</small><a class=\"jump\" href=\"#ukupno\">Pogledaj ukupni trošak ↓</a>"
  ],
  [
    "Koliko košta kad nakon",
    "ljudi",
    "<div class=\"meta\">Kalkulator 06</div><h3>Koliko košta zamjensko zapošljavanje?</h3><form><label>Zamjenskih zapošljavanja godišnje<input type=\"number\" value=\"1\" min=\"0\" max=\"10000000\" step=\"1\" required></label><label>Oglas (€)<input type=\"number\" value=\"250\" min=\"0\" max=\"10000000\" step=\"any\" required></label><label>Sati selekcije<input type=\"number\" value=\"16\" min=\"0\" max=\"10000000\" step=\"any\" required></label><label>Sat selekcije (€)<input type=\"number\" value=\"25\" min=\"0\" max=\"10000000\" step=\"any\" required></label><label>Plaćeni sati uhodavanja<input type=\"number\" value=\"160\" min=\"0\" max=\"10000000\" step=\"any\" required></label><label>Početni učinak (%)<input type=\"number\" value=\"50\" min=\"0\" max=\"100\" step=\"any\" required></label><label>Sati mentora<input type=\"number\" value=\"40\" min=\"0\" max=\"10000000\" step=\"any\" required></label><label>Sat mentora (€)<input type=\"number\" value=\"20\" min=\"0\" max=\"10000000\" step=\"any\" required></label><button type=\"reset\">Vrati ovaj primjer ↺</button></form><div class=\"result\" aria-live=\"polite\"></div><small>Računam samo novu selekciju, dio vremena bez redovnog učinka i zasebne sate mentora. Za godinu bez odlazaka stavi 0.</small><a class=\"jump\" href=\"#ukupno\">Pogledaj ukupni trošak ↓</a>"
  ],
  [
    "Koliko onda košta",
    "ukupno",
    "<div class=\"meta\">Kalkulator 07</div><h3>Tvoja računica po poslanoj narudžbi</h3><form><label>Izrada bez otplaćenih rata u naknadama (€)<input type=\"number\" value=\"36000\" min=\"0\" max=\"10000000\" step=\"any\" required></label><label>Mjeseci raspodjele<input type=\"number\" value=\"36\" min=\"1\" max=\"10000000\" step=\"1\" required></label><label>Mjesečne naknade za alate (€)<input type=\"number\" value=\"980\" min=\"0\" max=\"10000000\" step=\"any\" required></label><label>Minute slaganja i pakiranja<input type=\"number\" value=\"4\" min=\"0\" max=\"10000000\" step=\"any\" required></label><label>Ambalaža po narudžbi (€)<input type=\"number\" value=\"1\" min=\"0\" max=\"10000000\" step=\"any\" required></label><label>Prvi prijevoz po narudžbi (€)<input type=\"number\" value=\"4.8\" min=\"0\" max=\"10000000\" step=\"any\" required></label><label>Prihod od dostave po narudžbi (€)<input type=\"number\" value=\"3.2\" min=\"0\" max=\"10000000\" step=\"any\" required></label><label>Naknada za naplatu po narudžbi (€)<input type=\"number\" value=\"0.75\" min=\"0\" max=\"10000000\" step=\"any\" required></label><label>Sati usklađivanja uplata mjesečno<input type=\"number\" value=\"22.5\" min=\"0\" max=\"10000000\" step=\"any\" required></label><label>Ostali nepokriveni troškovi mjesečno (€)<input type=\"number\" value=\"0\" min=\"0\" max=\"10000000\" step=\"any\" required></label><label>Oglasi mjesečno (€)<input type=\"number\" value=\"52800\" min=\"0\" max=\"10000000\" step=\"any\" required></label><button type=\"reset\">Vrati ovaj primjer ↺</button></form><div class=\"result\" aria-live=\"polite\"></div><small>Unesi iznose bez PDV-a. Ostali troškovi mogu obuhvatiti najam skladišta i druge dosad neunesene stavke. Ne unosi cijele plaće ako je isti rad već u satnicama. Godina predstavlja 12 prosječnih mjeseci. Zaokružujem tek na kraju.</small><button type=\"button\" id=\"resetall\">Vrati svih sedam primjera ↺</button>"
  ]
]
const headings=Array.from(body.querySelectorAll('h2'))
const nav=document.createElement('nav')
nav.className='tag-list order-jumps'
nav.setAttribute('aria-label','Kalkulatori')
const names=['Obrada','Praćenje','Zamjene robe','Black Friday','Izostanci','Zapošljavanje','Ukupni trošak']
panels.forEach(([anchor,id,content],i)=>{
  const heading=headings.find(h=>h.textContent.includes(anchor))
  const next=heading && headings[headings.indexOf(heading)+1]
  const panel=document.createElement('section')
  panel.className='order-calc'
  panel.id=id
  panel.innerHTML=content
  if(next)next.before(panel)
  else body.append(panel)
  const link=document.createElement('a')
  link.href='#'+id
  link.textContent=names[i]
  nav.append(link)
})
body.prepend(nav)
nav.insertAdjacentHTML('afterend','<p class="order-note">Brojke u tekstu prikazuju početni primjer. Svaki unos mijenja završni izračun. Podaci ostaju u pregledniku.</p>')
const num=n=>n.toLocaleString('hr-HR',{maximumFractionDigits:2}),eur=n=>n.toLocaleString('hr-HR',{minimumFractionDigits:2,maximumFractionDigits:2})+' €'
const all=[...body.querySelectorAll('.order-calc')],get=id=>document.getElementById(id),values=id=>Array.from(get(id).querySelectorAll('input'),i=>i.valueAsNumber)
function draw(id,total,detail,rows,fmt=eur){
const max=Math.max(.000001,...rows.map(r=>Math.abs(r[1])))
get(id).querySelector('.result').innerHTML='<strong>'+total+'</strong>'+detail+rows.map(([l,v])=>'<div class="line"><span>'+l+'</span><b>'+fmt(v)+'</b></div><div class="track"><div style="width:'+100*Math.abs(v)/max+'%"></div></div>').join('')
}
function update(){
const invalid=all.filter(b=>!b.querySelector('form').checkValidity())
if(invalid.length){for(let b of all)b.querySelector('.result').innerHTML='Za izračun ispravi označena polja u kalkulatoru <a style="color:white" href="#'+invalid[0].id+'">'+invalid[0].querySelector('h3').textContent+'</a>';return}
const [n,d,m,r]=values('rad'),N=n*d,H=N*m/60,R=H*r
const [e,a,p,b,c,t]=values('dostava'),D=(e*a+p*b+c*t)/60*r
const [fri,f,sat,s,h,prem,wk]=values('vrh'),cap=x=>m?Math.floor(x*h*60/m):Infinity,x=Math.max(0,fri-cap(f)),y=Math.max(0,x+sat-cap(s)),V=y*m/60*prem*wk
const [q,k,j,count,fee,mins]=values('pogreske'),W=N*q/100*(k+j*r/60),B=count*(fee+mins*r/60)
const [days,hrs,slow,rate,help,mentor]=values('zamjena'),affected=m?Math.min(N*12,days*Math.min(n,Math.floor(hrs*60/m))):0,left=Math.max(0,affected-days*Math.floor(hrs*60/slow)),extra=left*m/60,A=extra*rate+days*help*mentor
const [times,ad,sel,cost,paid,eff,train,coach]=values('ljudi'),first=ad+sel*cost,second=paid*(1-eff/100)*r+train*coach,L=times*(first+second)
const [i,months,subs,pack,mat,ship,rev,pay,recon,other,ads]=values('ukupno')
draw('rad',eur(R)+' mjesečno',num(N)+' narudžbi mjesečno · '+num(H)+' h · '+eur(m*r/60)+' po narudžbi · '+eur(R*12)+' godišnje',[['Sati dnevno',n*m/60],['Sati mjesečno',H]],num)
draw('dostava',eur(D)+' mjesečno',num((e*a+p*b+c*t)/60)+' h · '+eur(D/N)+' po narudžbi',[['E-mailovi',e*a*r/60],['Pozivi',p*b*r/60],['Dodatne provjere',c*t*r/60]])
draw('vrh',eur(V)+' godišnje',num(y*m/60)+' h zaostatka po vikendu · '+num(m)+' min po narudžbi',[['Zaostatak u petak',x],['Zaostatak u subotu',y]],num)
draw('pogreske',eur(W+B)+' mjesečno',num(N*q/100)+' očekivanih zamjena · '+num(count)+' odbijenih pošiljaka',[['Zamjene',W],['Odbijene pošiljke',B]])
draw('zamjena',eur(A)+' godišnje',num(left)+' narudžbi u zaostatku · '+num(extra)+' dodatnih sati · '+num(affected)+' narudžbi za zamjenu',[['Dodatni sati',extra*rate],['Pomoć kolega',days*help*mentor]])
draw('ljudi',eur(L)+' godišnje',eur(first+second)+' po zamjenskom zapošljavanju',[['Oglasi i selekcija',first*times],['Uhodavanje i mentorstvo',second*times]])
const rows=[['Webshop i alati',i/months+subs],['Administracija',R],['Slaganje i ambalaža',N*(pack*r/60+mat)],['Prijevoz umanjen za prihod',N*(ship-rev)],['Naplata i usklađivanje',N*pay+recon*r],['Praćenje',D],['Pogrešne i odbijene pošiljke',W+B],['Sezonski dodatak',V/12],['Izostanci',A/12],['Zapošljavanje',L/12],['Ostalo',other]]
const base=rows.reduce((z,row)=>z+row[1],0),sum=base+ads
const warning=count+N*q/100>N?'Broj odbijenih i pogrešnih pošiljaka premašuje broj narudžbi.':wk*(fri+sat)+affected>N*12?'Sezonski i zamjenski posao premašuju godišnji broj narudžbi.':''
if(warning){get('ukupno').querySelector('.result').textContent=warning;return}
draw('ukupno',eur(sum/N)+' po narudžbi','S oglašavanjem · '+num(N)+' narudžbi mjesečno<br>Prije oglasa <b>'+eur(base/N)+'</b> po narudžbi · '+eur(base)+' mjesečno<br>Ukupno s oglasima <b>'+eur(sum)+'</b> mjesečno · '+eur(sum*12)+' godišnje<br><br>Mjesečni troškovi',rows.concat([['Oglasi',ads]]))
}
for(const f of body.querySelectorAll('.order-calc form')){f.oninput=update;f.onreset=()=>setTimeout(update);f.onsubmit=e=>e.preventDefault()}
get('resetall').onclick=()=>{for(const f of body.querySelectorAll('.order-calc form'))f.reset();update()}
update()

if(panels.some(([,id])=>location.hash==='#'+id))get(location.hash.slice(1)).scrollIntoView()
})()
