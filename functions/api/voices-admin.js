// 管理用の窓口：承認待ちの一覧（GET）／承認・非公開・削除（POST）
// 必要な設定：D1バインディング DB、環境変数 ADMIN_KEY（合言葉）

const json = (data, status = 200) =>
  new Response(JSON.stringify(data), {
    status,
    headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store" },
  });

function authorized(request, env) {
  const given = request.headers.get("x-admin-key") || "";
  const expected = env.ADMIN_KEY || "";
  if (!expected || given.length !== expected.length) return false;
  let diff = 0;
  for (let i = 0; i < expected.length; i++) diff |= given.charCodeAt(i) ^ expected.charCodeAt(i);
  return diff === 0;
}

export async function onRequestGet({ request, env }) {
  if (!authorized(request, env)) return json({ error: "unauthorized" }, 401);
  const status = new URL(request.url).searchParams.get("status") || "pending";
  const { results } = await env.DB.prepare(
    "SELECT id, page, kanji, name, message, status, created_at, approved_at FROM voices WHERE status = ? ORDER BY created_at DESC LIMIT 200"
  ).bind(status).all();
  return json({ voices: results });
}

export async function onRequestPost({ request, env }) {
  if (!authorized(request, env)) return json({ error: "unauthorized" }, 401);
  let body;
  try { body = await request.json(); } catch { return json({ error: "invalid request" }, 400); }
  const id = Number(body.id);
  if (!Number.isInteger(id)) return json({ error: "id is required" }, 400);

  if (body.action === "approve") {
    await env.DB.prepare("UPDATE voices SET status = 'approved', approved_at = datetime('now') WHERE id = ?").bind(id).run();
  } else if (body.action === "reject") {
    await env.DB.prepare("UPDATE voices SET status = 'rejected' WHERE id = ?").bind(id).run();
  } else if (body.action === "delete") {
    await env.DB.prepare("DELETE FROM voices WHERE id = ?").bind(id).run();
  } else {
    return json({ error: "unknown action" }, 400);
  }
  return json({ ok: true });
}
