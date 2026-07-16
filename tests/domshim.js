/* ================================================================
   Minimal DOM + tarayıcı API taklidi.
   Amaç: uygulama betiğini jsc içinde GERÇEKTEN çalıştırıp
   her dersi render etmek ve runtime hatalarını yakalamak.
   ================================================================ */

function ClassList(el){ this._el = el; }
ClassList.prototype = {
  _list: function(){
    var c = this._el._className || "";
    return c.split(/\s+/).filter(function(x){ return x; });
  },
  _set: function(a){ this._el._className = a.join(" "); },
  add: function(){
    var l = this._list();
    for (var i = 0; i < arguments.length; i++)
      if (arguments[i] && l.indexOf(arguments[i]) < 0) l.push(arguments[i]);
    this._set(l);
  },
  remove: function(){
    var args = Array.prototype.slice.call(arguments);
    this._set(this._list().filter(function(x){ return args.indexOf(x) < 0; }));
  },
  contains: function(c){ return this._list().indexOf(c) >= 0; },
  toggle: function(c, force){
    var has = this.contains(c);
    var want = (force === undefined) ? !has : !!force;
    if (want) this.add(c); else this.remove(c);
    return want;
  }
};

var ALL_ELEMENTS = [];

function El(tag){
  this.tagName = String(tag).toUpperCase();
  this.children = [];
  this.childNodes = [];
  this.parentNode = null;
  this._className = "";
  this._text = "";
  this._html = "";
  this.style = { setProperty: function(){}, cssText: "" };
  this.dataset = {};
  this.attributes = {};
  // gerçek tarayıcıda bu alanlar varsayılan değerlerle gelir
  this.value = "";
  this.disabled = false;
  this.selectionStart = 0;
  this.selectionEnd = 0;
  this.classList = new ClassList(this);
  this._listeners = {};
  ALL_ELEMENTS.push(this);
}
Object.defineProperty(El.prototype, "className", {
  get: function(){ return this._className; },
  set: function(v){ this._className = v == null ? "" : String(v); }
});
Object.defineProperty(El.prototype, "textContent", {
  get: function(){
    if (this.children.length) {
      return this.children.map(function(c){ return c.textContent; }).join("");
    }
    return this._text;
  },
  set: function(v){ this._text = v == null ? "" : String(v); this.children = []; }
});
var VOID_TAGS = ["br","hr","img","input","meta","link","source","area","col"];

/* Basit HTML ayrıştırıcı: innerHTML atamasını gerçek çocuk düğümlere çevirir.
   Amaç mükemmel bir tarayıcı değil; querySelector'ın çalışması ve
   kapanmamış etiketlerin yakalanması. */
function parseHTML(html, root){
  var stack = [root];
  var re = /<\/?([a-zA-Z][a-zA-Z0-9]*)((?:\s+[^>]*?)?)\/?>|([^<]+)/g;
  var m;
  while ((m = re.exec(html)) !== null) {
    var full = m[0];
    if (m[3] !== undefined) {                       // düz metin
      var t = m[3];
      if (t.trim()) {
        var tn = new El("#text");
        tn._text = t;
        stack[stack.length - 1].appendChild(tn);
      }
      continue;
    }
    var tag = m[1].toLowerCase();
    var attrs = m[2] || "";
    if (full.charAt(1) === "/") {                   // kapanış
      for (var i = stack.length - 1; i > 0; i--) {
        if (stack[i].tagName === tag.toUpperCase()) { stack.length = i; break; }
      }
      continue;
    }
    var el = new El(tag);
    var am;
    var are = /([\w-]+)\s*=\s*"([^"]*)"/g;
    while ((am = are.exec(attrs)) !== null) {
      if (am[1] === "class") el.className = am[2];
      else if (am[1] === "id") el.id = am[2];
      else el.setAttribute(am[1], am[2]);
    }
    stack[stack.length - 1].appendChild(el);
    var selfClose = full.slice(-2) === "/>" || VOID_TAGS.indexOf(tag) >= 0;
    if (!selfClose) stack.push(el);
  }
  if (stack.length > 1) {
    var open = stack.slice(1).map(function(e){ return e.tagName.toLowerCase(); });
    throw new Error("kapanmamış etiket: <" + open.join(">, <") + "> → " +
                    html.slice(0, 100).replace(/\n/g, " "));
  }
}

Object.defineProperty(El.prototype, "innerHTML", {
  get: function(){ return this._html; },
  set: function(v){
    this._html = v == null ? "" : String(v);
    this.children = [];
    this.childNodes = [];
    if (this._html !== "") parseHTML(this._html, this);
  }
});
El.prototype.appendChild = function(c){
  if (!c) throw new Error("appendChild(null) — " + this.tagName);
  c.parentNode = this;
  this.children.push(c);
  this.childNodes.push(c);
  return c;
};
El.prototype.removeChild = function(c){
  this.children = this.children.filter(function(x){ return x !== c; });
  return c;
};
El.prototype.setAttribute = function(k, v){ this.attributes[k] = String(v); };
El.prototype.getAttribute = function(k){
  return this.attributes[k] === undefined ? null : this.attributes[k];
};
El.prototype.removeAttribute = function(k){ delete this.attributes[k]; };
El.prototype.addEventListener = function(t, fn){
  (this._listeners[t] = this._listeners[t] || []).push(fn);
};
El.prototype.removeEventListener = function(){};
El.prototype.focus = function(){};
El.prototype.blur = function(){};
El.prototype.scrollIntoView = function(){};
El.prototype.click = function(){
  if (this.onclick) this.onclick({ target: this, preventDefault: function(){} });
  (this._listeners["click"] || []).forEach(function(f){
    f({ target: this, preventDefault: function(){} });
  }, this);
};
El.prototype._all = function(out){
  out = out || [];
  this.children.forEach(function(c){ out.push(c); c._all(out); });
  return out;
};
function matchSel(el, sel){
  sel = sel.trim();
  // birden çok seçici
  if (sel.indexOf(",") >= 0) {
    return sel.split(",").some(function(s){ return matchSel(el, s); });
  }
  // "input,textarea" gibi etiket listesi yukarıda ele alındı
  var m;
  if ((m = /^#([\w-]+)$/.exec(sel))) return el.id === m[1];
  if ((m = /^\.([\w-]+)$/.exec(sel))) return el.classList.contains(m[1]);
  // etiket adları rakam içerebilir: h2, h3, h4…
  if ((m = /^([a-z][a-z0-9]*)$/i.exec(sel))) return el.tagName === m[1].toUpperCase();
  if ((m = /^\.([\w-]+)\.([\w-]+)$/.exec(sel)))
    return el.classList.contains(m[1]) && el.classList.contains(m[2]);
  if ((m = /^([a-z][a-z0-9]*)\.([\w-]+)$/i.exec(sel)))
    return el.tagName === m[1].toUpperCase() && el.classList.contains(m[2]);
  if ((m = /^([a-z][a-z0-9]*)\[([\w-]+)="([^"]*)"\]$/i.exec(sel)))
    return el.tagName === m[1].toUpperCase() && el.getAttribute(m[2]) === m[3];
  return false;
}
El.prototype.querySelector = function(sel){
  var all = this._all();
  for (var i = 0; i < all.length; i++) if (matchSel(all[i], sel)) return all[i];
  return null;
};
El.prototype.querySelectorAll = function(sel){
  return this._all().filter(function(e){ return matchSel(e, sel); });
};
El.prototype.matches = function(sel){ return matchSel(this, sel); };
El.prototype.closest = function(sel){
  var n = this;
  while (n) { if (n.matches && n.matches(sel)) return n; n = n.parentNode; }
  return null;
};

var documentElement = new El("html");
var body = new El("body");

var document = {
  documentElement: documentElement,
  body: body,
  createElement: function(t){ return new El(t); },
  createTextNode: function(t){ var e = new El("#text"); e.textContent = t; return e; },
  querySelector: function(s){ return body.querySelector(s); },
  querySelectorAll: function(s){ return body.querySelectorAll(s); },
  getElementById: function(id){ return body.querySelector("#" + id); },
  addEventListener: function(){},
  activeElement: null
};

/* --- Sayfa iskeleti: gerçek HTML'deki id'ler --- */
function mk(tag, id, cls, parent){
  var e = new El(tag);
  if (id) e.id = id;
  if (cls) e.className = cls;
  (parent || body).appendChild(e);
  return e;
}
var shell   = mk("div", "shell", "", body);
var rail    = mk("aside", "rail", "", shell);
var brand   = mk("div", "", "brand", rail);
mk("div", "", "brand-mark", brand);
var pz      = mk("div", "", "progress-zone", rail);
mk("span", "pct", "val", pz);
mk("i", "pbar", "", pz);
mk("nav", "toc", "", rail);
var rf      = mk("div", "", "rail-foot", rail);
mk("button", "btn-ref", "mini-btn", rf);
mk("button", "btn-reset", "mini-btn", rf);
mk("div", "scrim", "", shell);
var main    = mk("div", "main", "", shell);
var topbar  = mk("header", "topbar", "", main);
mk("button", "burger", "", topbar);
mk("div", "crumb", "", topbar);
var sb      = mk("div", "searchbox", "", topbar);
mk("input", "q", "", sb);
mk("button", "lang-tr", "", topbar);
mk("button", "lang-en", "", topbar);
mk("button", "th-l", "", topbar);
mk("button", "th-d", "", topbar);
mk("main", "view", "", main);

/* --- tarayıcı API'leri --- */
var _store = {};
var localStorage = {
  getItem: function(k){ return _store[k] === undefined ? null : _store[k]; },
  setItem: function(k, v){ _store[k] = String(v); },
  removeItem: function(k){ delete _store[k]; }
};
var location = { hash: "" };
var _timers = [];
function setTimeout(fn, ms){ _timers.push(fn); return _timers.length; }
function clearTimeout(){}
function confirm(){ return true; }
function alert(){}

var window = this;
window.document = document;
window.localStorage = localStorage;
window.location = location;
window.matchMedia = function(){ return { matches: false, addEventListener: function(){}, addListener: function(){} }; };
window.addEventListener = function(t, fn){ window["_on" + t] = fn; };
window.scrollTo = function(){};
window.setTimeout = setTimeout;
window.confirm = confirm;
window.getComputedStyle = function(){ return { getPropertyValue: function(){ return ""; } }; };
