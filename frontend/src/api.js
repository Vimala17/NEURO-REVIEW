// Backend tho matladadaniki okka function
export async function api(url, method = "GET", body) {
  const opts = { method };
  if (body instanceof FormData) opts.body = body;            // images
  else if (body) {
    opts.body = JSON.stringify(body);                         // text data
    opts.headers = { "Content-Type": "application/json" };
  }
  const res = await fetch(url, opts);
  const json = await res.json().catch(() => ({ error: "Is `python api.py` running?" }));
  if (!res.ok) throw new Error(json.error || res.statusText);
  return json;
}