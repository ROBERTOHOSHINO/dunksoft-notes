/* 旅するRe-Creator ひとこと欄 — voices.js
   使い方：各ページの </body> の直前に一行
   <script src="/voices.js" data-sitekey="（TurnstileのSite Key）" defer></script>
   記事の <footer> の直前に、自動で欄が入ります。 */
(function () {
  "use strict";
  var me = document.currentScript;
  var SITEKEY = (me && me.getAttribute("data-sitekey")) || "";
  var MODE = (me && me.getAttribute("data-mode")) || "";
  // 手向け（命日・追悼のページ）の言葉。data-mode="tamuke" で切り替わる
  var T = MODE === "tamuke" ? {
    title: "手向けの一文字",
    lead: "お墓参りのかわりに、浮かんだ漢字を一文字、手向けてください。お名前と想い出のひとことも、よろしければ。書き込みは家族にすぐ届き、目を通してからここに並びます。",
    empty: "最初の一文字を、どうぞ。",
    btn: "手向ける",
    thanks: "ありがとうございます。目を通してから、ここに並べます。",
    msgLabel: "想い出のひとこと（任意・140字まで）"
  } : {
    title: "ひとこと、一文字",
    lead: "読んで浮かんだ漢字を一文字、残していってください。お名前とひとことは、なくても大丈夫です。書き込みは書き手にすぐ届き、目を通してからここに並びます。",
    empty: "まだ、ひとことはありません。最初の一文字をどうぞ。",
    btn: "残す",
    thanks: "ありがとうございます。確認してから掲載します。",
    msgLabel: "ひとこと（任意・140字まで）"
  };
  var PAGE = location.pathname.replace(/\.html$/, "").replace(/\/+$/, "") || "/";

  var css = [
    ".voices{margin:3rem 0 0;padding-top:1.6rem;border-top:1px solid var(--rule,#D8CFBD)}",
    ".voices h2{margin:0 0 .4rem}",
    ".voices .lead{margin:0 0 1.2rem;font-size:.92rem;color:var(--muted,#5F6270)}",
    ".voices .tiles{display:grid;grid-template-columns:repeat(auto-fill,minmax(6.5rem,1fr));gap:.6rem;margin:0 0 1.6rem;padding:0;list-style:none}",
    ".voices .tile{padding:.7rem .6rem;border-radius:2px;background:var(--ivory,#E8E0D0);text-align:center}",
    ".voices .k{display:block;font-family:var(--serif,serif);font-weight:700;font-size:2.2rem;line-height:1.2}",
    ".voices .n{display:block;margin-top:.2rem;font-size:.78rem;color:var(--muted,#5F6270);overflow-wrap:anywhere}",
    ".voices .m{display:block;margin-top:.35rem;font-size:.82rem;line-height:1.6;text-align:left;overflow-wrap:anywhere}",
    ".voices .tile.has-m{grid-column:1/-1;display:grid;grid-template-columns:4.2rem 1fr;column-gap:.9rem;align-items:start;text-align:left;padding:.8rem 1rem}",
    ".voices .tile.has-m .k{grid-row:1/3;text-align:center}",
    ".voices .tile.has-m .n{margin-top:.1rem}",
    ".voices .empty{grid-column:1/-1;font-size:.9rem;color:var(--muted,#5F6270)}",
    ".voices form{display:grid;gap:.7rem;padding:1rem;border:1px solid var(--rule,#D8CFBD);border-radius:2px}",
    ".voices label{display:grid;gap:.25rem;font-size:.86rem;color:var(--muted,#5F6270)}",
    ".voices input,.voices textarea{font:inherit;font-size:1rem;padding:.55rem .6rem;border:1px solid var(--rule,#D8CFBD);border-radius:2px;background:var(--paper,#fff);color:var(--ink,#2A2D3A)}",
    ".voices input.kanji{width:4.2rem;font-size:1.8rem;text-align:center;font-family:var(--serif,serif)}",
    ".voices textarea{min-height:4.5rem;resize:vertical}",
    ".voices button{justify-self:start;font:inherit;padding:.6rem 1.4rem;border:0;border-radius:2px;background:var(--indigo,#1A237E);color:#fff;cursor:pointer}",
    ".voices button[disabled]{opacity:.5;cursor:default}",
    ".voices .note{margin:0;font-size:.78rem;color:var(--muted,#5F6270)}",
    ".voices .status{margin:0;font-size:.9rem;min-height:1.4em}"
  ].join("\n");

  function el(tag, attrs, text) {
    var e = document.createElement(tag);
    if (attrs) for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (text != null) e.textContent = text;
    return e;
  }

  // 天然色漢字の色を割り当てるまでの仮の色（文字ごとに一定）
  function hueOf(ch) { return (ch.codePointAt(0) * 47) % 360; }

  function render(list, box) {
    box.textContent = "";
    if (!list.length) {
      box.appendChild(el("li", { "class": "empty" }, T.empty));
      return;
    }
    list.forEach(function (v) {
      var li = el("li", { "class": v.message ? "tile has-m" : "tile" });
      var k = el("span", { "class": "k" }, v.kanji);
      k.style.color = "hsl(" + hueOf(v.kanji) + " 55% 42%)";
      li.appendChild(k);
      li.appendChild(el("span", { "class": "n" }, v.name || "どなたか"));
      if (v.message) li.appendChild(el("span", { "class": "m" }, v.message));
      box.appendChild(li);
    });
  }

  function load(box) {
    fetch("/api/voices?page=" + encodeURIComponent(PAGE))
      .then(function (r) { return r.json(); })
      .then(function (d) { render(d.voices || [], box); })
      .catch(function () { box.textContent = ""; });
  }

  function init() {
    var style = el("style"); style.textContent = css; document.head.appendChild(style);

    var sec = el("section", { "class": "voices", "aria-labelledby": "voices-title" });
    sec.appendChild(el("h2", { id: "voices-title" }, T.title));
    sec.appendChild(el("p", { "class": "lead" }, T.lead));
    var tiles = el("ul", { "class": "tiles" });
    sec.appendChild(tiles);

    var form = el("form", { novalidate: "" });
    var l1 = el("label", null, "漢字一文字");
    var kanji = el("input", { "class": "kanji", name: "kanji", maxlength: "2", required: "", autocomplete: "off", inputmode: "text" });
    l1.appendChild(kanji);
    var l2 = el("label", null, "お名前・ニックネーム（任意）");
    var name = el("input", { name: "name", maxlength: "30", autocomplete: "nickname" });
    l2.appendChild(name);
    var l3 = el("label", null, T.msgLabel);
    var msg = el("textarea", { name: "message", maxlength: "140" });
    l3.appendChild(msg);
    var ts = el("div", { "class": "cf-turnstile", "data-sitekey": SITEKEY, "data-language": "ja" });
    var btn = el("button", { type: "submit" }, T.btn);
    var status = el("p", { "class": "status", role: "status" });
    var note = el("p", { "class": "note" }, "いただいた一文字は、確認してから掲載します。メールアドレスなどはお預かりしません。");
    [l1, l2, l3, ts, btn, status, note].forEach(function (x) { form.appendChild(x); });
    sec.appendChild(form);

    var anchor = document.querySelector("main footer") || document.querySelector("footer");
    if (anchor && anchor.parentNode) anchor.parentNode.insertBefore(sec, anchor);
    else (document.querySelector("main") || document.body).appendChild(sec);

    var s = el("script", { src: "https://challenges.cloudflare.com/turnstile/v0/api.js", async: "", defer: "" });
    document.head.appendChild(s);

    form.addEventListener("submit", function (e) {
      e.preventDefault();
      var k = Array.from(kanji.value.trim());
      if (k.length !== 1 || !/[\u3400-\u9FFF\uF900-\uFAFF々〆]/.test(k[0])) {
        status.textContent = "漢字を一文字だけ入れてください。";
        kanji.focus(); return;
      }
      var tokenInput = form.querySelector('[name="cf-turnstile-response"]');
      var token = tokenInput ? tokenInput.value : "";
      if (!token) { status.textContent = "確認が終わるまで、少しお待ちください。"; return; }
      btn.disabled = true; status.textContent = "送っています…";
      fetch("/api/voices", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ page: PAGE, kanji: k[0], name: name.value, message: msg.value, token: token })
      })
        .then(function (r) { return r.json().then(function (d) { return { ok: r.ok, d: d }; }); })
        .then(function (res) {
          if (res.ok) {
            form.reset();
            status.textContent = T.thanks;
          } else {
            status.textContent = (res.d && res.d.error) || "うまく送れませんでした。もう一度お試しください。";
          }
        })
        .catch(function () { status.textContent = "うまく送れませんでした。もう一度お試しください。"; })
        .finally(function () {
          btn.disabled = false;
          if (window.turnstile) try { window.turnstile.reset(); } catch (_) {}
        });
    });

    load(tiles);
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
