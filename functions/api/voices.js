// 公開用の窓口：承認済みの一覧を返す（GET）／新しい投稿を受け付ける（POST）
// 必要な設定：D1バインディング DB、環境変数 TURNSTILE_SECRET
// 任意の設定：NTFY_TOPIC（入れると、投稿のたびにスマホへ通知が届く）

const json = (data, status = 200) =>
  new Response(JSON.stringify(data), {
    status,
    headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store" },
  });

const cleanPage = (p) => String(p || "").trim().slice(0, 120).replace(/[^a-zA-Z0-9\-_/.]/g, "");
const isOneKanji = (s) => {
  const chars = Array.from(String(s || "").trim());
  return chars.length === 1 && /^[\p{Script=Han}々〆]$/u.test(chars[0]);
};

export async function onRequestGet({ request, env }) {
  const page = cleanPage(new URL(request.url).searchParams.get("page"));
  if (!page) return json({ error: "page is required" }, 400);
  const { results } = await env.DB.prepare(
    "SELECT kanji, name, message, approved_at FROM voices WHERE page = ? AND status = 'approved' ORDER BY approved_at ASC LIMIT 300"
  ).bind(page).all();
  return json({ voices: results });
}

export async function onRequestPost({ request, env, waitUntil }) {
  let body;
  try { body = await request.json(); } catch { return json({ error: "invalid request" }, 400); }

  const page = cleanPage(body.page);
  const kanji = String(body.kanji || "").trim();
  const name = String(body.name || "").trim().slice(0, 30);
  const message = String(body.message || "").trim().slice(0, 140);

  if (!page) return json({ error: "page is required" }, 400);
  if (!isOneKanji(kanji)) return json({ error: "漢字を一文字だけ入れてください" }, 400);

  // Turnstile（いたずら投稿の確認）
  const form = new FormData();
  form.append("secret", env.TURNSTILE_SECRET || "");
  form.append("response", String(body.token || ""));
  const ip = request.headers.get("CF-Connecting-IP");
  if (ip) form.append("remoteip", ip);
  const check = await fetch("https://challenges.cloudflare.com/turnstile/v0/siteverify", { method: "POST", body: form });
  const verdict = await check.json();
  if (!verdict.success) return json({ error: "確認がうまくいきませんでした。もう一度お試しください" }, 403);

  await env.DB.prepare("INSERT INTO voices (page, kanji, name, message) VALUES (?, ?, ?, ?)")
    .bind(page, kanji, name, message).run();

  // スマホへ通知（ntfy）。失敗しても投稿そのものには影響しない
  if (env.NTFY_TOPIC) {
    const notify = fetch("https://ntfy.sh/", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({
        topic: env.NTFY_TOPIC,
        title: `新しい一文字：${kanji}`,
        message: [`${name || "（名前なし）"}｜${page}`, message].filter(Boolean).join("\n"),
        click: "https://notes.digiterior.net/voices-admin",
        tags: ["butterfly"],
      }),
    }).catch(() => {});
    if (waitUntil) waitUntil(notify); else await notify;
  }

  return json({ ok: true });
}
