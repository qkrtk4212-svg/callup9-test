// v269 · 전설의 점검반 · 컴뱃 엔지니어. DOT9의 역할 · 원화 번호와 1:1로 연결한다.
// 판과 좌표만 갖고 프레임 키, 진행 시간, 기준점, 공의 위치는 경기에서 그대로 받는다.
const Hunter269=(()=>{
  const pages={"pitcher":["assets/hunter269/hunter-pitcher-0.webp","assets/hunter269/hunter-pitcher-1.webp"],"fielder":["assets/hunter269/hunter-fielder-0.webp","assets/hunter269/hunter-fielder-1.webp","assets/hunter269/hunter-fielder-2.webp","assets/hunter269/hunter-fielder-3.webp"],"runner":["assets/hunter269/hunter-runner-0.webp","assets/hunter269/hunter-runner-1.webp"],"batter":["assets/hunter269/hunter-batter-0.webp"],"catcher":["assets/hunter269/hunter-catcher-0.webp","assets/hunter269/hunter-catcher-1.webp"]};
  const jets={"pitcher":{"17":[0.5,78.248,78.107,-0.99,0.138,-0.318,80.086,74.603,-0.961,-0.276,0.086,79.423,84.06,-0.928,0.374,-0.699],"18":[1.0,82.666,73.763,-0.997,0.074,-0.186,84.413,73.098,-0.993,-0.122,0.242,81.264,77.185,-0.986,0.166,-0.589],"19":[1.0,84.25,71.581,-0.994,0.109,-0.114,86.113,72.821,-0.994,0.113,0.331,82.589,73.137,-0.994,0.108,-0.508],"20":[0.5,84.868,70.957,-0.994,0.113,-0.055,87.938,73.326,-0.976,0.22,0.382,84.342,71.611,-0.998,0.058,-0.454],"52":[0.5,60.38,78.119,-0.939,0.345,-0.638,70.229,74.507,0.784,-0.621,-0.264,53.349,84.127,-0.902,0.431,-0.806],"53":[1.0,64.525,72.724,-0.932,0.362,-0.672,75.368,71.941,0.995,-0.102,-0.258,54.244,76.254,-0.964,0.264,-0.778],"54":[1.0,67.02,71.522,-0.959,0.282,-0.642,77.937,72.644,0.99,0.142,-0.224,56.302,73.194,-0.992,0.129,-0.74],"55":[0.5,67.799,70.913,-0.957,0.29,-0.532,78.63,73.153,0.949,0.315,-0.17,58.417,71.66,-0.997,0.075,-0.675],"87":[0.5,38.34,78.206,0.937,0.349,-0.575,50.429,74.389,0.98,-0.197,-0.448,27.221,84.383,-0.471,0.882,-0.433],"88":[1.0,40.369,73.763,0.983,0.185,-0.757,53.957,72.752,0.997,-0.075,-0.598,27.232,77.511,-0.783,0.622,-0.503],"89":[1.0,40.9,71.533,0.97,0.242,-0.787,54.475,72.426,0.999,0.044,-0.639,27.404,73.43,-0.863,0.505,-0.53],"90":[0.5,41.969,70.915,0.966,0.258,-0.687,54.216,72.94,0.994,0.106,-0.613,29.227,71.868,-0.944,0.33,-0.491],"122":[0.5,32.909,79.315,0.993,0.115,-0.165,40.157,75.318,0.979,-0.202,-0.358,24.215,85.677,0.797,0.604,0.2],"123":[1.0,29.633,73.856,0.996,0.091,-0.391,38.006,72.641,0.997,-0.074,-0.577,21.335,77.804,0.931,0.364,0.074],"124":[1.0,29.303,72.605,0.997,0.071,-0.463,37.584,73.295,1.0,0.006,-0.67,20.934,74.706,0.983,0.183,-0.001],"125":[0.5,30.036,70.962,0.991,0.134,-0.431,36.525,72.812,0.995,0.099,-0.688,21.398,72.114,0.98,0.198,-0.01],"157":[0.5,50.752,79.384,0.994,0.114,0.351,48.914,75.336,0.94,-0.341,-0.046,49.577,85.837,0.926,0.377,0.723],"158":[1.0,46.334,74.949,0.999,0.047,0.213,44.587,73.672,0.977,-0.211,-0.208,47.736,78.961,0.985,0.17,0.617],"159":[1.0,44.75,72.698,0.996,0.084,0.14,42.887,73.327,1.0,0.018,-0.3,46.411,74.862,0.994,0.114,0.538],"160":[0.5,44.132,72.025,0.996,0.089,0.087,41.062,73.844,0.991,0.136,-0.351,44.658,73.253,0.998,0.065,0.487],"192":[0.5,67.62,79.371,0.961,0.276,0.671,57.771,75.433,-0.717,-0.698,0.304,74.651,85.77,0.907,0.421,0.83],"193":[1.0,63.475,74.988,0.991,0.134,0.7,52.632,73.829,-0.959,-0.284,0.292,73.756,78.892,0.981,0.196,0.806],"194":[1.0,60.98,72.756,0.976,0.219,0.669,50.063,73.505,-0.999,0.043,0.255,71.698,74.805,0.992,0.123,0.77],"195":[0.5,60.201,72.069,0.971,0.24,0.563,49.37,74.017,-0.973,0.229,0.2,69.583,73.204,0.997,0.073,0.708],"227":[0.5,89.66,79.284,-0.971,0.239,0.608,77.571,75.55,-0.973,-0.231,0.488,100.779,85.514,0.519,0.855,0.458],"228":[1.0,87.631,74.95,-0.997,0.082,0.785,74.043,74.018,-0.995,-0.1,0.631,100.768,78.635,0.857,0.515,0.531],"229":[1.0,87.1,72.746,-0.988,0.155,0.814,73.525,73.723,-1.0,0.022,0.67,100.596,74.569,0.932,0.363,0.56],"230":[0.5,86.031,72.067,-0.984,0.178,0.719,73.784,74.23,-0.996,0.086,0.643,98.773,72.996,0.984,0.177,0.524],"262":[0.5,96.091,78.175,-0.988,0.154,0.198,88.843,74.621,-0.988,-0.156,0.398,104.785,84.22,-0.776,0.631,-0.175],"263":[1.0,99.367,73.857,-0.997,0.078,0.418,90.994,73.13,-0.998,-0.059,0.611,107.665,77.342,-0.951,0.309,-0.047],"264":[1.0,99.697,72.674,-0.998,0.059,0.49,91.416,73.854,-1.0,0.023,0.701,108.066,74.293,-0.993,0.121,0.03],"265":[0.5,98.964,71.02,-0.992,0.124,0.463,92.475,73.358,-0.993,0.117,0.719,107.602,71.75,-0.99,0.138,0.043]},"fielder":{"583":[0.5,64.248,39.442,0.4,0.917,0.055,66.161,35.446,0.643,0.766,0.482,63.577,39.722,0.297,0.955,-0.347],"584":[1.0,69.141,51.866,0.315,0.949,-0.219,68.019,47.894,0.027,1.0,0.244,72.37,53.988,0.367,0.93,-0.57],"585":[1.0,70.095,59.306,0.324,0.946,-0.296,68.415,54.402,-0.292,0.956,0.171,73.991,62.494,0.387,0.922,-0.618],"586":[0.5,73.875,63.843,0.032,0.999,-0.365,71.848,57.483,-0.964,0.264,0.074,77.854,66.83,0.192,0.981,-0.686],"605":[0.5,44.376,39.715,0.629,0.778,0.724,54.153,35.611,0.952,0.306,0.943,34.88,40.09,0.158,0.987,0.417],"606":[1.0,44.369,52.15,0.699,0.715,0.511,52.773,48.11,0.971,0.24,0.85,37.376,54.308,0.357,0.934,0.178],"607":[1.0,46.862,58.568,0.694,0.72,0.433,54.587,53.607,0.982,0.189,0.8,40.641,61.777,0.353,0.936,0.118],"608":[0.5,50.162,63.066,0.643,0.766,0.362,56.347,56.668,0.993,0.121,0.711,44.696,66.067,0.28,0.96,0.029],"627":[0.5,36.363,39.923,0.562,0.827,0.972,48.277,35.616,0.959,0.284,0.855,23.606,40.505,-0.101,0.995,0.938],"628":[1.0,32.632,53.411,0.712,0.702,0.945,45.639,49.171,0.987,0.159,0.96,19.514,55.756,0.099,0.995,0.821],"629":[1.0,32.789,59.804,0.768,0.641,0.913,45.394,54.654,0.997,0.08,0.964,20.096,63.19,0.203,0.979,0.785],"630":[0.5,34.263,64.267,0.792,0.61,0.881,45.036,57.711,1.0,0.017,0.936,22.553,67.428,0.266,0.964,0.728],"649":[0.5,43.531,40.942,0.213,0.977,0.654,50.603,36.459,0.901,0.433,0.268,34.985,41.723,-0.245,0.97,0.91],"650":[1.0,38.261,53.496,0.409,0.913,0.829,48.252,49.042,0.979,0.206,0.509,26.702,56.071,-0.232,0.973,0.982],"651":[1.0,37.405,59.877,0.517,0.856,0.861,47.506,54.515,0.993,0.118,0.565,25.675,63.49,-0.141,0.99,0.991],"652":[0.5,37.188,64.328,0.605,0.796,0.888,46.239,57.587,0.997,0.082,0.618,26.094,67.702,-0.021,1.0,1.0],"671":[0.5,63.752,40.763,-0.412,0.911,-0.044,61.839,36.231,-0.702,0.712,-0.473,64.423,41.617,-0.298,0.955,0.35],"672":[1.0,58.859,53.355,-0.328,0.945,0.23,59.981,48.797,-0.036,0.999,-0.237,55.63,56.068,-0.369,0.929,0.567],"673":[1.0,57.905,60.743,-0.341,0.94,0.309,59.585,55.272,0.477,0.879,-0.161,54.009,64.502,-0.391,0.92,0.616],"674":[0.5,54.125,65.213,-0.034,0.999,0.379,56.152,58.369,1.0,-0.029,-0.058,50.146,68.728,-0.195,0.981,0.687],"693":[0.5,83.624,40.489,-0.629,0.777,-0.713,73.847,36.067,-0.958,0.286,-0.934,93.12,41.248,-0.152,0.988,-0.414],"694":[1.0,83.631,54.071,-0.724,0.69,-0.5,75.227,49.581,-0.985,0.171,-0.843,90.624,56.748,-0.377,0.926,-0.18],"695":[1.0,81.138,60.482,-0.723,0.69,-0.42,73.413,55.067,-0.994,0.106,-0.79,87.359,64.219,-0.375,0.927,-0.12],"696":[0.5,77.838,64.99,-0.68,0.733,-0.348,71.653,58.184,-1.0,0.011,-0.695,83.304,68.49,-0.303,0.953,-0.028],"715":[0.5,91.637,40.282,-0.562,0.827,-0.961,79.723,36.061,-0.958,0.286,-0.845,104.394,40.834,0.092,0.996,-0.935],"716":[1.0,95.368,52.81,-0.687,0.727,-0.934,82.361,48.52,-0.983,0.183,-0.953,108.486,55.3,-0.072,0.997,-0.823],"717":[1.0,95.211,59.246,-0.742,0.67,-0.9,82.606,54.02,-0.994,0.107,-0.954,107.904,62.807,-0.168,0.986,-0.787],"718":[0.5,93.737,64.789,-0.794,0.608,-0.867,82.964,58.141,-1.0,0.007,-0.92,105.447,68.129,-0.268,0.964,-0.726],"737":[0.5,84.469,40.262,-0.207,0.978,-0.642,77.397,36.219,-0.878,0.479,-0.258,93.015,40.616,0.243,0.97,-0.907],"738":[1.0,89.739,52.725,-0.396,0.918,-0.817,79.748,48.649,-0.969,0.245,-0.503,101.298,54.985,0.227,0.974,-0.984],"739":[1.0,90.595,59.173,-0.501,0.865,-0.848,80.494,54.159,-0.988,0.155,-0.555,102.325,62.507,0.138,0.99,-0.993],"740":[0.5,90.812,63.728,-0.591,0.807,-0.874,81.761,57.265,-0.993,0.115,-0.601,101.906,66.856,0.02,1.0,-0.999]}};
  const hammer={"pics":[19,20,21,22,23,24,25,26,27,28,29,30,31,32,33,34,35,36,37,38,39,40,41,42,43,44,45,46,47,48,49,50,51,52,53,54,55],"xy":[[67.2,59.5,89.8,28.0],[67.3,59.5,89.6,28.0],[67.4,59.7,90.3,28.6],[67.5,60.0,91.4,30.1],[67.9,61.0,89.6,32.6],[68.1,61.6,89.0,34.7],[68.3,62.2,87.5,35.4],[68.6,62.7,85.0,34.6],[69.1,63.7,79.0,33.8],[69.4,64.2,74.7,33.7],[69.8,64.7,69.3,34.9],[70.2,65.2,64.1,38.9],[70.8,65.6,61.6,54.0],[71.3,65.5,80.9,65.8],[71.5,65.6,107.4,72.3],[71.3,65.7,116.9,71.6],[70.8,65.6,110.3,67.9],[69.1,64.9,74.2,49.7],[67.8,64.1,53.2,38.7],[66.7,63.3,39.1,31.7],[65.7,62.5,33.1,28.6],[64.8,61.8,30.8,27.3],[64.0,61.2,29.1,27.3],[63.0,60.4,25.5,30.5],[62.8,60.2,26.1,31.8],[62.8,60.1,27.2,32.6],[62.9,60.1,28.4,33.0],[63.2,60.1,29.2,33.4],[63.6,60.3,28.8,34.4],[64.0,60.4,27.9,35.5],[64.8,60.7,26.7,37.1],[65.2,60.9,25.1,37.7],[65.5,61.0,23.3,38.1],[66.1,61.2,19.8,38.2],[66.3,61.2,18.0,38.2],[66.4,61.2,17.1,38.2],[66.5,61.3,17.4,38.7]]};
  const swing='batter.swing_back.BODY_RIGHT_HEAD_UP';
  // 다이빙의 접지 손이 잘리지 않게 판 안에서 두 칸 올린 원화만 화면에서 내린다.
  const lifted=new Set([761, 762, 785, 786, 809, 810, 833, 834, 857, 858, 881, 882, 905, 906, 929, 930]);
  const atlas=new Map(), cells=new Map();
  function page(role,pic){
    const i=pic>>8, key=role+'/'+i, src=pages[role]?.[i];
    if(!src) return null;
    const old=atlas.get(key);
    if(old && (!old.failed||performance.now()-old.failed<15000)) return old;
    const img=new Image(), rec={img};
    rec.ready=new Promise(resolve=>{
      img.onload=()=>{rec.ok=true;resolve(true);};
      img.onerror=()=>{rec.failed=performance.now();resolve(false);};
    });
    atlas.set(key,rec);
    img.src=src;
    return rec;
  }
  function warm(role,pic){return page(role,pic)?.ready||Promise.resolve(false);}
  function prepare(){
    // 장착하지 않은 계정에는 아틀라스 요청이 없다. 로딩 실패 시 기본 도트 사용.
    const roles=new Set();
    for(const pos of GearUI.positions){
      if(!GearUI.items(pos).includes('hunter269'))continue;
      if(pos==='P') roles.add('pitcher');
      else {roles.add('batter');roles.add('runner');}
      roles.add(pos==='C'?'catcher':'fielder');
    }
    for(const key of atlas.keys())if(!roles.has(key.split('/')[0]))atlas.delete(key);
    if(!roles.size)cells.clear();
    const list=[];
    for(const r of roles)pages[r].forEach((_,i)=>list.push(warm(r,i*256)));
    return Promise.all(list);
  }
  function cell(role,pic){
    const key=role+'/'+pic;
    let cv=cells.get(key);
    if(cv){cells.delete(key);cells.set(key,cv);return cv;}
    const p=page(role,pic);
    if(!p?.ok)return null;
    if(cells.size>=128){
      const oldest=cells.keys().next().value;
      cv=cells.get(oldest);cells.delete(oldest);
    }else{
      cv=document.createElement('canvas');
      cv.width=cv.height=128;cv.complete=true;cv.naturalWidth=128;cv.__hunter269=true;
    }
    const q=cv.getContext('2d');
    q.clearRect(0,0,128,128);
    q.drawImage(p.img,(pic&15)*128,((pic>>4)&15)*128,128,128,0,0,128,128);
    cv.__hunterY=role==="fielder"&&lifted.has(pic)?2:0;
    cv.__c9tid=0;cv.__v9=(cv.__v9||0)+1;
    cells.set(key,cv);
    return cv;
  }
  // 포구 전후에 관절과 함께 움직이는 손등의 판 세 개. 뒤쪽의 분사는 선수보다 먼저 그린다.
  function steam(q,port,t,behind){
    const time=Math.floor(t/12)*12;
    if(time<0||time>252)return;
    q.save();q.scale(2,2);
    function square(x,y,n,color){
      q.fillStyle=color;
      q.fillRect(Math.round(x-n/2),Math.round(y-n/2),n,n);
    }
    for(const slot of [1,2,0]){
      const o=1+slot*5, main=!slot;
      if((port[5]<-.18||port[o+4]<=0)!==behind)continue;
      const u=port[o+2],v=port[o+3];
      for(let i=0;i<(main?10:8);i++){
        const f=(time-12*i)/((main?147:132)-i*2);
        if(f<0||f>=1)continue;
        const dist=.5+(main?19:15)*1.23*(1.69*f-.69*f*f);
        const side=i%2?1:-1, drift=side*f*(1+i%3*.6)*1.38;
        const x=port[o]*.5+u*dist-v*drift, y=port[o+1]*.5+v*dist+u*drift-f*f*1.65;
        const n=f<.09?1:f<.31?2:f<.53?3:f<.76?(main?4:3):f<.9?2:1;
        if(f<.53)square(x-u*1.35,y-v*1.35,f<.18?1:2,'#fcffef');
        if(f>=.18&&f<.84){
          square(x+v*1.25,y-u*1.25+1.1,Math.max(2,n-1),'#94c9d6');
          square(x-v*1.55,y+u*1.55,n>2?3:2,'#d2f6fc');
          if(f>.34)square(x+v*2.4*side,y-u*2.4*side-1,n-1,'#d2f6fc');
        }
        square(x,y,n,f>.8?'#d2f6fc':'#fcffef');
        if(f>.61)square(x+3.5*v*side,y-3.5*u*side-1.1,f<.73?2:1,'#fcffef');
      }
    }
    q.restore();
  }

  // 후면 타석 기준. 머리 위로 넘어가는 픽셀은 생성 당시의 깊이를 보존한다.
  const track=[[32,19],[22,22],[16,29],[21,37],[37,42],[52,39],[58,36],[55,34],[54,18],[36,5],[18,11],[16,14]];
  const depth=[-20,-19,-18,-19,-17,-9,6,20,30,27,21,15];
  function swingDots(v){
    const frames=Array.from({length:33},()=>[]),path=track,round=Math.round,sqrt=Math.hypot;
 const place=(k,x,y,n,col,age,behind)=>{
  const X=round(x-n*.5),Y=round(y-n*.5)
  if(X< -12||X+n>76||Y< -13||Y+n>77)return
  // Ink-free pixels between every two shards, even when foreshortened.
  const all=frames[k]
  if(all.some(p=>p.x<=X+n&&p.x+p.n>=X&&p.y<=Y+n&&p.y+p.n>=Y))return
  all.push({x:X,y:Y,n,col,behind})
 }
 const pink='#ff159d',light='#ff96dc',mint='#22fffa',pale='#fff4c6'
 const seeds=[]
 function emit(k,x,y,n,col,life,vx,vy,top){
  seeds.push({k,x,y,n,col,life,vx,vy,top})
 }
 let ordinal=0
 for(let i=1;i<path.length;i++){
  const [a,b]=path[i-1],[c,e]=path[i],tick=i+9
  const L=sqrt(c-a,e-b)
  if(L<2.1)continue
  const ux=(c-a)/L,uy=(e-b)/L
  const count=Math.max(1,round(L/(7)))
  for(let j=0;j<count;j++,ordinal++){
   const t=(j+.63)/count,x=a+(c-a)*t,y=b+(e-b)*t
   const r=ordinal,o=r%2?1:-1,top=i>7
   const first=seeds.length
    // Staggered square clusters follow the hammer back over the helmet.
    const col=top?mint:pink
    emit(tick,x,y,r%3===0?5:4,col,6,ux*.15,uy*.15,top)
    emit(tick,x+uy*4.8*o-ux*1.4,y-ux*4.8*o-uy*1.4,2,r%3?col:pale,5,uy*o*.9,-ux*o*.9,top)
    emit(tick,x-uy*4.6*o+ux*1.8,y+ux*4.6*o+uy*1.8,2,top?pale:light,5,-uy*o*.81,ux*o*.81,top)
    emit(tick,x+uy*4*o+ux*3,y-ux*4*o+uy*3,1,col,4,uy*o,-ux*o,top)

    const z=interpolateDepth(depth,i,t)
    for(let n=first;n<seeds.length;n++)seeds[n].z=z
  }
 }
 // Resolve large particles first. Each emitted group lingers where it
 // was laid down before peeling off. No radial launch from the ball.
 seeds.sort((a,b)=>b.n-a.n||b.k-a.k)
 for(const p of seeds)for(let age=0;age<p.life;age++){
  const k=p.k+age,split=Math.max(0,age-2),f=age/p.life
  const X=p.x+p.vx*split,Y=p.y+p.vy*split+split*split*.09
  const n=Math.max(1,round(p.n*(1-.92*f*f)))
  const hide=behindActor(p.z,X,Y,v[k])
  place(k,X,Y,n,p.col,age,hide)
 }
 return frames
}
function interpolateDepth(row,i,t){return row[i-1]+(row[i]-row[i-1])*t}
function behindActor(depth,x,y,head){
 // Depth landmarks choose the pass only. The player's actual moving alpha
 // cuts the squares at the helmet, torso, hands and hammer silhouettes.
 const u=x-head[0]/2,v=y-head[1]/2+9
 const dome=1-(u*u+v*v)/256
 const surface=dome>0?-Math.max(6,14*Math.sqrt(dome)):-6
 return depth>=surface
}

const frames=swingDots(hammer.xy)
function trailFX(q,k,behind,impact){
 q.save();q.scale(2,2)
 for(const p of frames[k])if(p.behind===behind){
  q.fillStyle=p.col;q.fillRect(p.x,p.y,p.n,p.n)
 }
 q.restore()
 if(impact&&!behind&&k>=16&&k<=21)drawContact(q,k)
}
function drawContact(q,k){
 const v=hammer.xy,cx=v[k][0]/2,cy=v[k][1]/2
 function rect(x,y,n,col){q.fillStyle=col;q.fillRect(x,y,n,n)}
 q.save();q.scale(2,2)
  const f=k-16,h=v[16],x=h[2]/2,y=h[3]/2
  for(let j=0;j<11;j++){
   const a=j*2*Math.PI/11+.23
   const r=6+(j*7%5)+(2.6+j%3*.7)*f
   const n=Math.max(1,[4,2,3,1][j%4]-Math.floor(f*.69))
   const X=Math.round(x+Math.cos(a)*r-n*.5),Y=Math.round(y+Math.sin(a)*r+.25*f*f-n*.5)
   if(f>2&&j%4<f-2||X< -12||X+n>76||Y< -13||Y+n>77)continue
   if(Math.abs(X-cx)<13&&Y<cy+4)continue
   rect(X,Y,n,j%3?'#ffbc15':'#fff9a5')
  }
  if(f<=1){
   const u=Math.round(x),w=Math.round(y)
   rect(u-3,w-3,7,'#fff9a5')
  }
 q.restore()
}

function drawPet(ctx,v,t,role){
 const memo=drawPet.memo||(drawPet.memo=new Map())
 function build(eye,mode,look,lean,jet,ears){
  const tag=[eye,mode,look,lean,jet,ears].join(',')
  if(memo.has(tag))return memo.get(tag)
  const a=document.createElement('canvas')
  a.width=31;a.height=33
  const q=a.getContext('2d')
  const ink='#151026',steel='#595575',silver='#c4d2e7',sun='#ffe022',sand='#ec9215'
  const glass='#095477',ice='#1ff4ff',leaf='#b6f824',green='#67b627'
  const white='#fffdf3',red='#ff5468'
  function b(x,y,w,h,c){
   q.fillStyle=c
   const k=x+3+Math.round((10-y)*lean/14)
   q.fillRect(k,y+5,w,h)
  }
  for(const side of [-1,1]){
   const x=12+side*7,H=jet===side?6:jet===2?7:4
   b(x-2,19,5,H,'#ff650e');b(x-1,20,3,H,'#ffaf04')
   b(x,21,1,H,'#fff76a');b(x-1,20,3,H-2,'#fff87a')
   b(x-3,17,7,4,ink);b(x-2,18,5,2,steel)
   const u=12+side*6
   b(u-1,-1,2,5,ink)
   const y=ears? -3:-4
   b(u+side-1,y,3,4,ink);b(u+side,y+1,1,2,sun)
  }
  b(5,0,15,20,ink);b(2,2,21,17,ink);b(0,6,25,10,ink)
  b(6,1,13,18,steel);b(3,3,19,15,steel);b(1,7,23,8,steel)
  b(3,5,19,11,ink);b(5,3,15,15,ink)
  b(5,5,15,10,glass);b(6,4,13,12,glass)
  b(9,1,7,2,ice);b(10,1,5,1,white)
  b(5,6,3,1,ice);b(6,5,3,1,ice);b(7,4,2,1,white)
  for(const i of [0,1]){
   const x=i?21:1
   b(x,7,3,7,ink);b(x,8,3,5,sand);b(x+1,8,2,4,sun)
   for(const y of [3,15]){
    const u=i?19:3
    b(u-1,y-1,5,5,ink);b(u,y,3,3,silver);b(u+1,y+1,1,1,steel)
   }
  }
  b(7,17,11,2,sun);b(9,17,2,2,ink);b(14,17,2,2,ink)
  const shift=look===0?0:Math.sign(look)
  const x=12+shift,y=mode===1?5:6
  b(x-5,y,11,10,green);b(x-6,y+1,13,8,green)
  b(x-5,y,11,8,leaf);b(x-6,y+1,13,6,leaf)
  b(x-4,y,8,1,'#e9ff6f')
  for(const i of [-3,3]){
   const u=x+i
   if(eye===1)b(u-1,y+4,3,1,ink)
   else if(eye===2){b(u-1,y+3,3,1,ink);b(u-1,y+4,1,1,ink);b(u+1,y+4,1,1,ink)}
   else{
    b(u-2,y+1,4,5,white);b(u-1+Number(look>0),y+2,2,3,ink)
   }
  }
  if(mode===1)b(x-1,y+6,2,3,ink)
  else if(mode===2||mode===3){
   b(x-2,y+6,5,2,ink);b(x-1,y+8,3,1,red)
  }else{b(x-1,y+7,3,1,ink);b(x-2,y+6,1,1,ink);b(x+2,y+6,1,1,ink)}
  memo.set(tag,a)
  return a
 }
 const pitch=role==='pitch',side=pitch?-1:1,k=v.k
 const local=v.petMs
 const dt=local-(pitch?616:637)
 const age=t%5400,a=age*Math.PI/2700
 const focus=dt>=-145&&dt<240
 const react=dt>=0&&dt<195
 const blink=!focus&&(age>=1260&&age<1380||age>=3800&&age<3920||age>=4010&&age<4100)
 const look=focus?side:age<950?0:age<2400?side:age<3450?-side:0
 const mode=react?1:age>=2020&&age<2820?3:0
 const eye=blink?1:mode===3?2:0
 const lean=react?-side:Math.round(Math.sin(a*2)*.86)
 const jet=react?2:Math.sin(a*18)>.46?1:Math.sin(a*18)<-.46?-1:0
 const img=build(eye,mode,look,lean,jet,Math.cos(3*a)<0)
 const kick=react?Math.sin(dt/195*Math.PI):0
 const dx=Math.round(2.4*Math.sin(a*2)-side*2*kick)
 const dy=Math.round(3.6*Math.sin(a*3)+1.1*Math.cos(a*2)-5*kick)
 const x=v.x+k*((pitch?137:-18)+dx-15)
 const y=v.y+k*((pitch?28:54)+dy-15)
 ctx.save()
 ctx.imageSmoothingEnabled=false
 ctx.drawImage(img,Math.round(x),Math.round(y),Math.round(31*k),Math.round(33*k))
 ctx.restore()
}

  const hit=new WeakMap();
  function contact(a){if(a?.act?.key===swing)hit.set(a,a.act);}
  function draw(ctx,a,pose,dx,dy,g,now,behind){
    const [role,pic]=pose.frame.dot, key=pose.clip, act=key===swing?a._sw9||a.act:a.act;
    const tl=DOT9.timeline(key);
    if(!tl)return;
    const t=act&&act.key===key?(now-act.t0)*tl.duration/act.dur:-1;
    const arm=jets[role]?.[pic];
    if(arm||key===swing){
      ctx.save();ctx.translate(dx,dy);ctx.scale(g,g);
      if(key===swing){
        const k=hammer.pics.indexOf(pic);
        if(k>=10&&k<=25)trailFX(ctx,k,behind,!!act&&hit.get(a)===act);
      }
      if(arm&&t>=0)steam(ctx,arm,role==='pitcher'?(t-616)/.675:t-280,behind);
      ctx.restore();
    }
    // 타석 · 마운드는 고정 자리, 야수는 포구 때만. 다른 수비수와 공을 가리지 않는다.
    if(behind)return;
    const batter=role==='batter', pitch=role==='pitcher';
    const field=role==='fielder'&&/^fielder\.(catch|field|sliding_catch)\./.test(key);
    const catcher=role==='catcher'&&key==='catcher.catch_back.BACK';
    if(!batter&&!pitch&&!field&&!catcher)return;
    const age=key===swing||key.startsWith('pitcher.pitch.')?t:
      (field||catcher)&&t>=0?t+296:-1000;
    const x=dx+(pitch?0:field||catcher?-12:0)*g;
    drawPet(ctx,{x,y:dy,k:g,petMs:age},now,batter?'swing':'pitch');
  }
  // 상품 상세에서도 같은 펫의 표정과 제트가 움직인다. 창을 닫으면 재생을 끊는다.
  function showPet(stage){
    const c=document.createElement('canvas');
    c.width=43;c.height=45;c.className='hunter-pet';c.setAttribute('aria-hidden','true');
    stage.append(c);
    const q=c.getContext('2d'), reduce=matchMedia('(prefers-reduced-motion: reduce)').matches;
    let last=-100;
    function tick(now){
      if(!c.isConnected)return;
      if(now-last>=50){
        q.clearRect(0,0,43,45);
        drawPet(q,{x:39,y:-32,k:1,petMs:-1000},now,'swing');
        last=now;
      }
      if(!reduce)requestAnimationFrame(tick);
    }
    tick(0);
  }
  return {warm,prepare,cell,draw,contact,showPet};
})();
