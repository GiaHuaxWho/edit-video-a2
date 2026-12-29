// Cảnh = 4 tầng, mỗi tầng trôi một tốc độ: 0 ảnh tư liệu kín màn, 1 mảnh giấy xé, 2 vật thật, 3 dải tiêu đề + phụ đề.
const E3=u=>{u=Math.min(1,Math.max(0,u));return 1-Math.pow(1-u,3)};
const LX=t=>t<=0?0:t>1.4?1:1-Math.exp(-8.5*t)*(Math.cos(12*t)+.71*Math.sin(12*t)); // lò xo: vượt nhẹ rồi nằm yên
// bố cục mảnh giấy: [màu, x, y, rộng, cao, góc, vân]; số thứ tự màu lấy từ `mau` của cảnh nếu có
const BO_CUC={
 A:[['kem',540,860,1240,1060,-.6,'ke'],['xanh',300,790,600,800,-1.6],['nau',812,640,520,560,1.8],['dem',800,1200,600,400,-1.2]],
 B:[['nau',372,790,720,900,-2.2],['kem',770,1010,660,720,2.2,'ke'],['xanh',300,1230,560,330,1.4]],
 C:[['kem',540,1080,1240,620,.8,'bao'],['dem',318,730,640,700,1.6],['nau',806,860,560,640,-2.2]],
 D:[['xanh',262,860,680,1060,-1.3],['kem',792,690,660,720,1.8,'ke'],['kraft',806,1190,620,390,-1.8]],
 E:[['kraft',540,1140,1240,560,-2.4],['dem',690,690,720,640,2],['kem',232,700,460,520,-4,'bao']],
 F:[['kem',540,900,980,1000,1.4,'ke'],['nau',250,560,560,420,-3],['xanh',850,1210,560,380,2.6]],
 G:[['dem',540,1150,1240,560,1.2],['kem',430,760,800,820,-1.8,'ke'],['nau',900,900,420,760,2.4]],
 H:[['nau',540,880,1000,960,-1.2],['kem',812,1130,560,480,3,'bao'],['xanh',210,640,460,560,-2.6]]};
let S,C=[],TL,NT;
async function vat(v,i,sd){let c;const im=v.src?await nap(TL+v.src):null,V=im?{...v,src:TL+v.src}:v;switch(v.loai){
 case'giay':c=giay(v.w,v.h,v.mau||'kem',v.seed||sd+i*17,{amp:v.amp||9,vien:v.vien??10,van:v.van,img:im,cat:v.cat,tam:v.tam,tone:TONE[v.tone]});break;
 case'anh':c=await anhKhung(V);break;
 case'cat_anh':case'vat_that':c=catDan(im,v.w,v.w*im.height/im.width,v.vien??14,v.bong??1,TONE[v.tone]||(v.mau_goc?AM:CU));break;
 case'giay_co':c=giayCo(v,v.seed||sd+i*17);break;case'moc':c=moc(v,sd+i);break;case'sap':c=sap(v,sd+i);break;
 case'hinh':{const g=await svgNap(H[v.ten](...(v.ts||[])));c=catDan(g,v.w,v.w*g.height/g.width,v.vien??12,1,AM);break}
 case'nhan':c=nhan(v.chu,v.co||40,v.mau||'kem',sd+i);break;case'dau':c=dau(v.chu,v.co||92,sd+i);break;
 case'chu_cat':c=await chuCat(v,sd+i,TL);break;case'but':c=but(v.kieu,v.w,v.h);break;case'mua':c=mua(v.w,v.h,sd+i);break;default:throw Error('loại lạ: '+v.loai)}
 const d=document.createElement('div');d.className='v';d.append(c);if(c.nhan)d.style.mixBlendMode='multiply';return{v,d,c,cx:c.width/2,cy:c.height/2,sd:sd*13+i*7,ph:[0,1,2].map(k=>rng(sd*31+i*7+k)()*6.28)}}
function tieuDe(s,sd){let z=88;const T=s.tieu_de.toUpperCase();while(doRong([T],z)>850)z-=2;const tw=doRong([T],z),w=Math.max(560,tw+104),h=z*1.52,P=70,c=mk(w+P*2,h+P*2),x=c.getContext('2d'),r=rng(sd+5);x.translate(P,P);const p=new Path2D(),pt=[],N=k=>(r()-.5)*k;for(let X=0;X<=w;X+=14)pt.push([X,N(5)+3*Math.sin(X*.013+sd)]);pt.push([w-17,h*.34],[w-5,h*.52],[w-22,h*.72]);for(let X=w-6;X>=0;X-=14)pt.push([X,h+N(5)+3*Math.sin(X*.017)]);pt.push([15,h*.7],[3,h*.46],[18,h*.26]);pt.forEach((q,i)=>i?p.lineTo(...q):p.moveTo(...q));p.closePath();
 bong(x,()=>{x.fillStyle='#faf0dc';x.fill(p)},.8);x.fillStyle=s.tieu_de_mau=='do'?MAU.do:'#faf0dc';x.fill(p);x.globalCompositeOperation='multiply';x.fillStyle=x.createPattern(TEX,'repeat');x.globalAlpha=.8;x.fill(p);x.globalAlpha=1;const g=x.createLinearGradient(0,0,w,h);g.addColorStop(0,'rgba(90,54,20,.02)');g.addColorStop(1,'rgba(90,54,20,.30)');x.fillStyle=g;x.fill(p);
 const d=document.createElement('div');d.className='v';d.append(c);const t=document.createElement('div');t.className='td';t.style.cssText=`left:${P}px;width:${w}px;top:${P+h/2-z*.595}px;font-size:${z}px;line-height:1.25;text-align:center`+(s.tieu_de_mau=='do'?';color:#fbf5e8':'');t.innerHTML=T.split(' ').map(u=>`<span>${u}</span>`).join(' ');d.append(t);return{d,c,sp:[...t.children]}}
// dựng cảnh khi tới lượt rồi bỏ khi đi qua, để không giữ hết ảnh trong bộ nhớ
async function dungCanh(o){const{s,sd}=o,el=document.createElement('div');el.className='canh';o.V=[];o.G=[];
 const nd=document.createElement('div');nd.className='v';if(S.lop)nd.append(mk(2,2));else if(s.nen_anh)nd.append(await nenAnh({...s.nen_anh,src:TL+s.nen_anh.src,src2:s.nen_anh.src2&&TL+s.nen_anh.src2},sd));else nd.append(giay(1190,2116,s.nen||'kem',sd,{amp:2,vien:0,bong:0}));el.append(nd);o.nd=nd;o.nx=nd.firstChild.width/2;o.ny=nd.firstChild.height/2;
 if(s.nen_anh&&!S.lop){const t=mk(1080,1920);t.getContext('2d').drawImage(NT,0,0);t.style.cssText='position:absolute;inset:0';el.append(t)}
 const m=s.manh||(s.bo_cuc?BO_CUC[s.bo_cuc].map((q,i)=>({mau:s.mau?.[i]||q[0],x:q[1],y:q[2],w:q[3],h:q[4],goc:q[5],van:(s.mau?.[i]&&s.mau[i]!='kem')?null:q[6]})):[]);
 for(const[i,v]of m.entries()){const q=await vat({loai:'giay',amp:10,...v},i+50,sd);q.lop=i;el.append(q.d);o.G.push(q)}
 for(const[i,v]of(s.vat||[]).entries()){const q=await vat(v,i,sd);if(v.tu=='tay'){const h=await vat({loai:'cat_anh',src:s.tay||'tay_dat.png',w:v.tay_w||620,tone:'do',vien:12},i+80,sd);q.tay=h;el.append(q.d,h.d)}else el.append(q.d);o.V.push(q)}
 if(s.tieu_de){o.td=tieuDe(s,sd);el.append(o.td.d)}document.getElementById('san').append(el);o.el=el}
let PDK=1; // cỡ phụ đề so với bản cũ 62 px (câu hỏi 76 px). Mặc định {co:.78,dem:"8px 16px 10px"}; spec.phu_de_kieu="cu" trả về kiểu trước 29/12
window.__init=async(spec,tl,fontcss)=>{S=spec;TL=tl;FONTCSS=fontcss;if(spec.phu_de_kieu!=='cu'){const k={co:.78,dem:'8px 16px 10px',...spec.phu_de_kieu},N=document.getElementById('pd');PDK=k.co;N.classList.add('nho');N.style.setProperty('--co',62*PDK+'px');N.style.setProperty('--coh',76*PDK+'px');N.style.setProperty('--dem',k.dem);await Promise.all([document.fonts.load('400 40px PhuduPD','Ầ Ể Ỗ'),document.fonts.load('400 40px PhuduPD','Y Ý')])}await Promise.all([900,700,500].map(w=>document.fonts.load(`${w} 40px Phudu`,'Ầ Ể Ỗ Y Ý')));TEX=tex();HAT=hatPhim();NT=lopToi();const h=document.getElementById('hat');h.width=1680;h.height=2520;h.style.width='1680px';h.style.height='2520px';const x=h.getContext('2d');x.fillStyle=x.createPattern(HAT,'repeat');x.fillRect(0,0,1680,2520);let t0=0;C=spec.canh.map((s,n)=>{const o={s,t0,n,sd:s.seed||100+n*37};t0+=s.dai;return o});if(spec.lop){document.documentElement.style.background=document.body.style.background='transparent'}if(spec.lop||!spec.canh.some(s=>s.nen_anh)){h.style.display='none';document.getElementById('toi').style.display='none'}return t0};
// `nguon` trong plan chỉ để lưu, không bao giờ in lên hình (chủ kênh chốt 29/12)
// S.lop: lớp trong suốt dán lên cảnh quay thật (tiêu đề, mộc, ảnh cắt), không có nền
// phụ đề tạp chí: từ khóa (n=1) bật nền vàng kim đúng lúc đọc tới
let pdKey='';window.__phude=(L,u)=>{const N=document.getElementById('pd'),q=(L||[]).find(q=>u>=q.a-1e-6&&u<q.b-1e-6),on=q?q.tu.map(w=>w.n&&u>=w.t-1e-6?1:0):[],k=q?q.a+'|'+q.tu.map(w=>w.c).join(' ')+on.join(''):'';if(k!==pdKey){pdKey=k;N.replaceChildren();if(q){const d=document.createElement('div');d.className='dai'+(q.v?' hoi':'');let i=0;while(i<q.tu.length){let j=i;if(q.tu[i].n)while(j+1<q.tu.length&&q.tu[j+1].n)j++;const e=document.createElement('span');e.className='k'+(on[i]?' on':'');e.textContent=q.tu.slice(i,j+1).map(w=>w.c).join(' ');if(on[i])e.append(document.createElement('i'));e.dataset.t=q.tu[i].t;d.append(e);i=j+1}N.append(d);const w=d.offsetWidth;if(w>930)d.style.fontSize=(q.v?76:62)*PDK*930/w+'px'}}
 if(q)for(const e of N.querySelectorAll('.on')){const p=LX((u-e.dataset.t)*1.6+.12);e.style.transform=`scale(${.86+.14*p})`}};
window.__chiPhuDe=()=>{for(const i of['san','toi','hat'])document.getElementById(i).style.display='none';document.documentElement.style.background=document.body.style.background='transparent'};
let dang=null;
window.__seek=async t=>{const o=C.find(o=>t>=o.t0-1e-6&&t<o.t0+o.s.dai-1e-6)||C[C.length-1];if(dang!==o){if(dang){dang.el.remove();for(const k of['el','V','G','td','nd'])delete dang[k]}await dungCanh(o);dang=o;o.el.style.visibility='visible'}
 const u=t-o.t0,s=o.s,f=Math.min(1,u/s.dai),R=o.n%2?1:-1,mx=R*(f-.5),my=(f-.5)*(o.n%3-1||1),na=s.nen_anh||{},[tx,ty]=na.troi||[R*26,-20];
 {const z=.98*(1+((na.den||1.06)-1)*f);o.nd.style.transform=`translate(${540-o.nx+tx*(f-.5)}px,${960-o.ny+ty*(f-.5)}px) scale(${Math.max(z,.965)})`}
 document.getElementById('hat').style.transform=`translate(${(Math.floor(t*12)*137)%280}px,${(Math.floor(t*12)*211)%280}px)`;
 const may=1+(s.day??.05)*f,dat=(q,x,y,g,k,sau)=>{const Z=1+(may-1)*sau;q.d.style.transform=`translate(${540+(x-540)*Z+mx*34*sau-q.cx}px,${860+(y-860)*Z+my*22*sau-q.cy}px) rotate(${g}deg) scale(${k*Z})`};
 for(const q of o.G){const v=q.v,i=q.lop,p=LX(u*1.15-i*.05+.16),e=1-p,sau=.35+.17*i,b=(v.x<540?-1:1);dat(q,v.x+b*e*(i?170:0)+2*Math.sin(u*.8+q.ph[0]),v.y+e*(i?46:70)+2.5*Math.sin(u*.7+q.ph[1]),(v.goc||0)+b*e*4+.22*Math.sin(u*.75+q.ph[2]),1,sau)}
 for(const q of o.V){const v=q.v,vao=v.vao??-1,d=u-vao,p=vao<0?LX(u*1.1+.26):LX(d*(.34/(v.nhanh||.34))),e=1-p,tu=v.tu||'nay',M=v.rung??1;let x=v.x,y=v.y,k=1,a=vao>=0&&d<0?0:1,g=v.goc||0;
  if(vao<0){k=1-.05*e;y+=e*34;g+=e*2}else if(a){if(tu=='trai'){x-=e*900;g-=e*9}if(tu=='phai'||tu=='tay'){x+=e*900;g+=tu=='tay'?0:e*9}if(tu=='duoi')y+=e*1100;if(tu=='tren'){y-=e*1100;g+=e*7}if(tu=='nay'){k=.62+.38*p;a=Math.min(1,d/.09)}if(tu=='dap'){const w=E3(d/.16);k=1+1.25*(1-w);g+=(1-w)*8;a=Math.min(1,d/.05+.2);if(d>.16)k+=.035*Math.exp(-14*(d-.16))*Math.cos(38*(d-.16))}}
  if(v.di){const w=E3((u-(v.di.luc||0))/(v.di.trong||.6));x+=(v.di.x||0)*w;y+=(v.di.y||0)*w;g+=(v.di.goc||0)*w}const ra=v.ra!=null?E3((u-v.ra)/.32):0;if(ra){y+=ra*(v.roi??-1700);g+=ra*18;if(ra>.995)a=0}
  if(!['but','moc','mua'].includes(v.loai)){x+=3*M*Math.sin(u*1.15+q.ph[0]);y+=4.5*M*Math.sin(u*.95+q.ph[1]);g+=.55*M*Math.sin(u*1.05+q.ph[2]);k*=1+.006*M*Math.sin(u*1.3+q.ph[0])}
  if(q.c.ve){q.c.ve(vao<0?1:Math.min(1,Math.max(0,d/(v.nhanh||.42))));a=vao<0||d>=0?1:0;k=1}
  if(q.c.dong){q.c.dong(Math.max(0,d));k=1;a=Math.min(1,Math.max(0,d/.25))}
  dat(q,x,y,g,k,v.sau??1);q.d.style.opacity=a;
  if(q.tay){const r=E3((d-.62)/.45),hx=(v.tay_x??v.w*.52)+q.cx*0;dat(q.tay,x+hx+r*1000,y+(v.tay_y??0)-r*60,r*8,1,v.sau??1);q.tay.d.style.opacity=d<0||r>.995?0:1}}
 if(o.td){const q=o.td;q.d.style.transform=`translate(${540-q.c.width/2+mx*10}px,${(s.y_tieu_de||192)-q.c.height/2+2*Math.sin(u*.8)}px) rotate(${-1.2+.18*Math.sin(u*.9)}deg)`;q.sp.forEach((e,i)=>e.style.opacity=.2+.8*E3((u-.10-i*.10)/.14))}
 __phude(s.phu_de,u)};
