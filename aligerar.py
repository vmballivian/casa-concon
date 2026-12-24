#!/usr/bin/env python3
"""Aligera index.html de casa-concon para que no se caiga en el celular.

Deja cada categoría cerrada y crea sus filas y fotos solo al abrirla.
Uso, después de generar index.html y antes del commit:
    python3 aligerar.py [ruta/index.html]
Si la página ya está aligerada, no hace nada.
"""
import html
import re
import sys
from urllib.parse import quote

MARK = "<!-- aligerado -->"

CSS = """
details.cat{overflow-anchor:none;scroll-margin-top:200px;border-bottom:2px solid #222;margin-top:20px;font-size:inherit;color:inherit}
details.cat>summary{cursor:pointer;padding:10px 0;font-size:22px;font-weight:700}
details.cat>summary small{font-size:13px;font-weight:400}
.tw th:not(:empty){cursor:pointer}th[aria-sort]{color:#1565c0}th[aria-sort=descending]::after{content:" ↓"}th[aria-sort=ascending]::after{content:" ↑"}
"""

JS = r"""
// ---- categorías bajo demanda: sin abrir, sus filas y fotos no existen en la página ----
let sortBy=null;
const cats=[...document.querySelectorAll('details.cat')];
cats.forEach(d=>{const t=d.querySelector('template');d._tpl=t;t.remove();
  d._ids=[...new Set([...t.content.querySelectorAll('input.pk')].map(c=>c.dataset.id))]});
function fillCat(d){
  const box=d.querySelector('.catbody'),only=document.body.classList.contains('only');
  const mode=!d.open?'':only?'only':'all';
  const picks=S.picks(),key=mode==='only'?'only:'+d._ids.filter(i=>picks.has(i)).join():mode;
  if(d._key===key)return;d._key=key;
  box.replaceChildren();if(!mode)return;
  const f=d._tpl.content.cloneNode(true);
  if(only)f.querySelectorAll('input.pk').forEach(c=>{if(!picks.has(c.dataset.id))c.closest('tr').remove()});
  box.append(f);sortAll();
}
function countCats(){const picks=S.picks();cats.forEach(d=>{
  const n=d._ids.filter(i=>picks.has(i)).length;
  d.querySelector('.catn').textContent=d._ids.length+' productos'+(n?' · '+n+(n>1?' marcados':' marcado'):'')})}
function fillCats(){sortAll();cats.forEach(fillCat);countCats()}
// al marcar o desmarcar, el contador del título se pone al día (después de que la casilla se guarde)
document.addEventListener('change',ev=>{if(ev.target.classList&&ev.target.classList.contains('pk'))setTimeout(countCats,0)});
document.addEventListener('click',ev=>{if(ev.target.id==='bNone')setTimeout(countCats,0)});
function toCat(d){d.style.scrollMarginTop=document.querySelector('.bar').offsetHeight+8+'px';d.scrollIntoView()}
function goHash(){const h=location.hash.slice(1),d=h&&cats.find(x=>x.id===h);
  if(d){d.open=true;fillCats();paint();toCat(d)}}
cats.forEach(d=>d.addEventListener('toggle',()=>{let closed=false;
  if(d.open&&!document.body.classList.contains('only'))cats.forEach(o=>{if(o!==d&&o.open){o.open=false;fillCat(o);closed=true}});
  fillCats();paint();
  // si se cerró otra categoría la página se movió: con la lista ya puesta, dejar el título a la vista
  if(closed){const y=d.getBoundingClientRect().top;if(y<document.querySelector('.bar').offsetHeight||y>innerHeight-60)toCat(d)}}));
document.addEventListener('click',ev=>{const a=ev.target.closest('a[href^="#"]');
  if(a&&cats.some(d=>'#'+d.id===a.getAttribute('href'))){ev.preventDefault();history.replaceState(null,'',a.getAttribute('href'));goHash()}});
window.addEventListener('hashchange',goHash);
// ---- ordenar por columna: se toca el título; mayor a menor, menor a mayor, orden original ----
const KN='Hoy contra el mínimo';
function cellVal(td){ // número si la celda trae precio, % o nota; si no, texto; vacío o "no está" va al final
  let t='',m;if(td){const c=td.cloneNode(true);c.querySelectorAll('details').forEach(x=>x.remove());t=c.textContent.trim()}
  if(m=t.match(/^\$\s*([\d.]+)/))return +m[1].replace(/\./g,'');
  if(m=t.match(/^([+-]?\d+)\s*%/))return +m[1];
  if(m=t.match(/^\d+(\.\d+)?(?=\s*(\(|\/|$))/))return +m[0];
  return !t||/^(no está|buscar en Knasta|sin revisar)/i.test(t)?null:t.toLowerCase();
}
function sortAll(){document.querySelectorAll('.tw table').forEach(t=>{
  const ths=[...t.querySelectorAll('thead th')],ix=sortBy?ths.findIndex(h=>h.textContent.trim()===sortBy.col):-1;
  const key=ix<0?'':sortBy.col+sortBy.dir;if((t._sort||'')===key)return;t._sort=key;
  ths.forEach((h,i)=>{if(i===ix)h.setAttribute('aria-sort',sortBy.dir<0?'descending':'ascending');else h.removeAttribute('aria-sort')});
  const b=t.tBodies[0],rows=[...b.rows];rows.forEach((r,i)=>{if(r._o===undefined)r._o=i});
  const v=new Map(rows.map(r=>[r,ix<0?null:cellVal(r.cells[ix])]));
  rows.sort((x,y)=>{const a=v.get(x),c=v.get(y);
    if(a===null||c===null)return (a===null)-(c===null)||x._o-y._o;
    return sortBy.dir*(typeof a==='number'&&typeof c==='number'?a-c:String(a).localeCompare(String(c),'es'))||x._o-y._o});
  b.append(...rows)});
  const k=document.getElementById('bKn'),on=sortBy&&sortBy.col===KN;k.classList.toggle('on',!!on);k.textContent='% Knasta'+(on?(sortBy.dir<0?' ↓':' ↑'):' ↕')}
function setSort(col,first){sortBy=!sortBy||sortBy.col!==col?{col:col,dir:first}:sortBy.dir===first?{col:col,dir:-first}:null;sortAll()}
document.getElementById('bKn').onclick=()=>setSort(KN,-1);
document.addEventListener('click',ev=>{const h=ev.target.closest('.tw th');if(!h)return;const col=h.textContent.trim();if(!col)return;
  const i=h.cellIndex,num=[...h.closest('table').tBodies[0].rows].some(r=>typeof cellVal(r.cells[i])==='number');setSort(col,num?-1:1)});
"""


def swap(s, old, new):
    if s.count(old) != 1:
        sys.exit("aligerar: index.html cambió de formato, no lo toqué. No encontré una sola vez: " + old[:70])
    return s.replace(old, new)


VACIAS = set("de del la el los las en con para y o a por un una the with and for".split())
GENERICAS = set("""silla sillas auto nido convertible todo toda uno coche paseo cama europea colchon colchón mesa sofa sofá
comedor juego set pack refrigerador lavadora secadora lavavajillas cocina escritorio cómoda comoda velador librero
rack bebé bebe niño niña base color plazas cuerpos""".split())


def busqueda(nombre):
    """Palabras que distinguen al producto (marca y modelo) y, si caben, qué es. Máximo 5, en su orden."""
    t = re.sub(r"\([^)]*\)", " ", html.unescape(re.sub(r"<[^>]+>", " ", nombre)))
    vistas, out = set(), []
    for w in re.findall(r"[\w.+-]*\w", t):
        if w.lower() not in vistas and w.lower() not in VACIAS:
            vistas.add(w.lower())
            out.append(w)
    propias = [w for w in out if w.lower() not in GENERICAS][:4]
    genericas = [w for w in out if w.lower() in GENERICAS][:5 - len(propias)]
    return " ".join(w for w in out if w in propias or w in genericas)


def links_knasta(s):
    """En las tablas de otras tiendas, agrega "buscar en Knasta" bajo el nombre del producto."""
    def fila(m):
        f = m[0]
        if "knasta.cl" in f:
            return f
        celdas = re.findall(r"<td[^>]*>.*?</td>", f, re.S)
        if len(celdas) < 3:
            return f
        a = re.search(r"<a [^>]*>(.*?)</a>", celdas[2], re.S)
        q = busqueda(a[1] if a else celdas[2].split("<br>")[0])
        if not q:
            return f
        link = f"<br><a class='s2' href='https://knasta.cl/results?q={quote(q)}' target='_blank'>buscar en Knasta</a></td>"
        return f.replace(celdas[2], celdas[2][:-5] + link, 1)
    return re.sub(r"<table class='o'>.*?</table>",
                  lambda t: re.sub(r"<tr(?: [^>]*)?>.*?</tr>", fila, t[0], flags=re.S), s, flags=re.S)


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    with open(path, encoding="utf-8") as f:
        s = f.read()
    if MARK in s:
        print("aligerar: ya estaba aligerada")
        return
    end = s.find('<script src="sync.js">')
    heads = list(re.finditer(r"<h2 id='([^']+)'>(.*?)</h2>", s[:end]))
    if end < 0 or not heads:
        sys.exit("aligerar: index.html cambió de formato, no lo toqué.")
    s = links_knasta(s[:end]) + s[end:]
    end = s.find('<script src="sync.js">')
    heads = list(re.finditer(r"<h2 id='([^']+)'>(.*?)</h2>", s[:end]))
    out = [s[:heads[0].start()], MARK]
    for i, h in enumerate(heads):
        stop = heads[i + 1].start() if i + 1 < len(heads) else end
        out.append(
            f"<details class='cat' id='{h[1]}'><summary>{h[2]} <small class='catn'></small></summary>"
            f"<div class='catbody'></div><template>{s[h.end():stop]}</template></details>\n")
    tail = s[end:]
    tail = swap(tail, "function refresh(){renderAdded();paint()}",
                "function refresh(){renderAdded();fillCats();paint()}" + JS)
    tail = swap(tail, "ev.target.textContent=on?'Ver todos':'Ver solo seleccionados'}",
                "ev.target.textContent=on?'Ver todos':'Ver solo seleccionados';const p=S.picks();"
                "cats.forEach(d=>{d.open=on&&d._ids.some(i=>p.has(i))});fillCats();paint()}")
    tail = swap(tail, "refresh();S.start();", "refresh();goHash();S.start();")
    head = swap("".join(out), "</style>", CSS + "</style>")
    head = swap(head, "<button id=bNone>", "<button id=bKn>% Knasta ↕</button><button id=bNone>")
    s = head + tail
    with open(path, "w", encoding="utf-8") as f:
        f.write(s)
    print(f"aligerar: listo, {len(heads)} categorías bajo demanda")


if __name__ == "__main__":
    main()
