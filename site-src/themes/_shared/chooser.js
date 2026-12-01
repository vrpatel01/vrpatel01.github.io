(function(){try{
var T=__ROTATION__,F=__FALLBACK__,K=__KEY__;
var ids=T.map(function(t){return t.id});
var m=location.search.match(/[?&]theme=([\w-]+)/),c=null;
if(m&&ids.indexOf(m[1])>-1)c=m[1];
if(!c){try{c=sessionStorage.getItem(K)}catch(e){}}
if(!c||ids.indexOf(c)<0){
  var s=0,i;for(i=0;i<T.length;i++)s+=T[i].weight;
  var r=Math.random()*s;c=T[T.length-1].id;
  for(i=0;i<T.length;i++){r-=T[i].weight;if(r<0){c=T[i].id;break}}
}
try{sessionStorage.setItem(K,c)}catch(e){}
if(c!==F){location.replace(c+'/'+(location.protocol==='file:'?'index.html':'')+location.hash)}
}catch(e){}})();
