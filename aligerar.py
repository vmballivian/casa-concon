#!/usr/bin/env python3
"""Aligera index.html de casa-concon para que no se caiga en el celular.

Deja cada categoría cerrada y crea sus filas y fotos solo al abrirla.
Uso, después de generar index.html y antes del commit:
    python3 aligerar.py [ruta/index.html]
Si la página ya está aligerada, no hace nada.
"""
import re
import sys

MARK = "<!-- aligerado -->"

CSS = """
details.cat{scroll-margin-top:200px;border-bottom:2px solid #222;margin-top:20px;font-size:inherit;color:inherit}
details.cat>summary{cursor:pointer;padding:10px 0;font-size:22px;font-weight:700}
details.cat>summary small{font-size:13px;font-weight:400}
"""

JS = """
// ---- categorías bajo demanda: sin abrir, sus filas y fotos no existen en la página ----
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
  box.append(f);
}
function fillCats(){const picks=S.picks();cats.forEach(d=>{fillCat(d);
  const n=d._ids.filter(i=>picks.has(i)).length;
  d.querySelector('.catn').textContent=d._ids.length+' productos'+(n?' · '+n+(n>1?' marcados':' marcado'):'')})}
function goHash(){const h=location.hash.slice(1),d=h&&cats.find(x=>x.id===h);
  if(d){d.open=true;fillCats();paint();d.scrollIntoView()}}
cats.forEach(d=>d.addEventListener('toggle',()=>{
  if(d.open&&!document.body.classList.contains('only'))cats.forEach(o=>{if(o!==d&&o.open){o.open=false;fillCat(o);
    if(d.getBoundingClientRect().top<0)d.scrollIntoView()}});
  fillCats();paint()}));
document.addEventListener('click',ev=>{const a=ev.target.closest('a[href^="#"]');
  if(a&&cats.some(d=>'#'+d.id===a.getAttribute('href'))){ev.preventDefault();history.replaceState(null,'',a.getAttribute('href'));goHash()}});
window.addEventListener('hashchange',goHash);
"""


def swap(s, old, new):
    if s.count(old) != 1:
        sys.exit("aligerar: index.html cambió de formato, no lo toqué. No encontré una sola vez: " + old[:70])
    return s.replace(old, new)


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
    s = swap("".join(out), "</style>", CSS + "</style>") + tail
    with open(path, "w", encoding="utf-8") as f:
        f.write(s)
    print(f"aligerar: listo, {len(heads)} categorías bajo demanda")


if __name__ == "__main__":
    main()
