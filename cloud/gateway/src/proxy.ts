import { createHmac, timingSafeEqual } from "node:crypto";

export interface CloudUserHeaderPayload {
  uid: string;
  email: string;
  name: string;
  emailVerified: boolean;
  plan: string;
  status: string;
  creditsMonthly: number;
  creditsPermanent: number;
  ts: number;
}

export const CLOUD_USER_HEADER = "x-cloud-user";
export const MAX_UPLOAD_BYTES = 35 * 1024 * 1024; // 2x 15MB creatives + multipart overhead
export const MAX_STANDARD_BODY_BYTES = 64 * 1024;

const HOP_BY_HOP_HEADERS = new Set([
  "connection",
  "keep-alive",
  "proxy-authenticate",
  "proxy-authorization",
  "te",
  "trailer",
  "transfer-encoding",
  "upgrade",
]);

const STRIP_CLIENT_HEADERS = new Set([
  CLOUD_USER_HEADER,
  "x-internal-auth",
  "host",
  ...HOP_BY_HOP_HEADERS,
]);

export function signCloudUserHeader(payload: CloudUserHeaderPayload, secret: string): string {
  const encoded = Buffer.from(JSON.stringify(payload), "utf8").toString("base64url");
  const mac = createHmac("sha256", secret).update(encoded, "utf8").digest("hex");
  return `${encoded}.${mac}`;
}

export function verifyCloudUserHeader(
  headerValue: string | undefined,
  secret: string,
  nowSec: number = Math.floor(Date.now() / 1000),
  maxSkewSec = 30
): CloudUserHeaderPayload | null {
  if (!headerValue || !secret) return null;
  const dot = headerValue.indexOf(".");
  if (dot <= 0) return null;
  const encoded = headerValue.slice(0, dot);
  const sig = headerValue.slice(dot + 1);
  if (!encoded || !sig) return null;

  const expected = createHmac("sha256", secret).update(encoded, "utf8").digest("hex");
  const a = Buffer.from(sig, "utf8");
  const b = Buffer.from(expected, "utf8");
  if (a.length !== b.length || !timingSafeEqual(a, b)) return null;

  try {
    const parsed = JSON.parse(Buffer.from(encoded, "base64url").toString("utf8")) as CloudUserHeaderPayload;
    if (!parsed.uid || typeof parsed.ts !== "number") return null;
    if (Math.abs(nowSec - parsed.ts) > maxSkewSec) return null;
    return parsed;
  } catch {
    return null;
  }
}

/**
 * Prevents open redirects in ?next=... parameters.
 * Only permits safe relative paths starting with a single "/".
 */
export function sanitizeNextPath(raw: string | undefined | null): string {
  if (!raw) return "/";
  const trimmed = raw.trim();
  if (!trimmed.startsWith("/")) return "/";
  if (trimmed.startsWith("//") || trimmed.startsWith("/\\")) return "/";
  if (/[\r\n\0]/.test(trimmed)) return "/";
  if (trimmed.startsWith("/auth")) return "/";
  return trimmed;
}

const UNSAFE_METHODS = new Set(["POST", "PUT", "PATCH", "DELETE"]);

export function isSameOriginRequest(req: Request, appUrl: string): boolean {
  if (!UNSAFE_METHODS.has(req.method.toUpperCase())) return true;
  const expectedOrigin = new URL(appUrl).origin.toLowerCase();
  const hostHeader = (req.headers.get("x-forwarded-host") || req.headers.get("host") || "").trim().toLowerCase();
  const origin = req.headers.get("origin");
  if (origin && origin !== "null") {
    try {
      const originUrl = new URL(origin);
      if (originUrl.origin.toLowerCase() === expectedOrigin) return true;
      if (hostHeader && originUrl.host.toLowerCase() === hostHeader) return true;
      return false;
    } catch {
      return false;
    }
  }
  const site = (req.headers.get("sec-fetch-site") || "").trim().toLowerCase();
  if (!site) {
    return origin === null;
  }
  return site === "same-origin" || site === "none";
}

export function bodyLimitForPath(pathname: string): number {
  if (pathname === "/evaluate" || pathname === "/ab/evaluate") {
    return MAX_UPLOAD_BYTES;
  }
  return MAX_STANDARD_BODY_BYTES;
}

export interface ProxyOptions {
  engineUrl: string;
  signedUserHeader?: string;
  fetchImpl?: typeof fetch;
}

/**
 * Streams an incoming request to the internal FastAPI engine while enforcing:
 * - body byte cap
 * - stripping spoofable internal headers
 * - redirect: "manual" (so FastAPI 303 -> /runs/{id}/live reaches the browser)
 * - Cache-Control: no-store on all non-/static/ responses
 */
export async function proxyToEngine(req: Request, opts: ProxyOptions): Promise<Response> {
  const incomingUrl = new URL(req.url);
  const pathname = incomingUrl.pathname;
  const method = req.method.toUpperCase();
  const limit = bodyLimitForPath(pathname);

  const contentLengthRaw = req.headers.get("content-length");
  if (contentLengthRaw) {
    const len = Number.parseInt(contentLengthRaw, 10);
    if (Number.isFinite(len) && len > limit) {
      return new Response(JSON.stringify({ detail: "Request body too large" }), {
        status: 413,
        headers: { "content-type": "application/json", "cache-control": "no-store" },
      });
    }
  }

  const outHeaders = new Headers();
  req.headers.forEach((value, key) => {
    const low = key.toLowerCase();
    if (STRIP_CLIENT_HEADERS.has(low)) return;
    outHeaders.set(key, value);
  });

  const origHost = req.headers.get("x-forwarded-host") || req.headers.get("host");
  if (origHost) {
    outHeaders.set("x-forwarded-host", origHost);
  }
  outHeaders.set("x-forwarded-proto", incomingUrl.protocol.replace(":", ""));
  if (opts.signedUserHeader) {
    outHeaders.set(CLOUD_USER_HEADER, opts.signedUserHeader);
  }

  const targetUrl = `${opts.engineUrl}${pathname}${incomingUrl.search}`;
  const hasBody = method !== "GET" && method !== "HEAD";

  // Enforce limit even on chunked requests without Content-Length by buffering
  // small bodies or wrapping streaming uploads with a byte counter.
  let outBody: RequestInit["body"] | undefined;
  if (hasBody && req.body) {
    if (limit <= MAX_STANDARD_BODY_BYTES) {
      const buf = new Uint8Array(await req.arrayBuffer());
      if (buf.byteLength > limit) {
        return new Response(JSON.stringify({ detail: "Request body too large" }), {
          status: 413,
          headers: { "content-type": "application/json", "cache-control": "no-store" },
        });
      }
      outBody = buf;
    } else {
      let seen = 0;
      const counter = new TransformStream<Uint8Array, Uint8Array>({
        transform(chunk, controller) {
          seen += chunk.byteLength;
          if (seen > limit) {
            controller.error(new Error("BODY_TOO_LARGE"));
            return;
          }
          controller.enqueue(chunk);
        },
      });
      outBody = req.body.pipeThrough(counter);
    }
  }

  const fetchImpl = opts.fetchImpl ?? fetch;
  let upstream: Response;
  try {
    const init: RequestInit & { duplex?: "half" } = {
      method,
      headers: outHeaders,
      redirect: "manual",
    };
    if (outBody !== undefined) {
      init.body = outBody;
      if (outBody instanceof ReadableStream) {
        init.duplex = "half";
      }
    }
    upstream = await fetchImpl(targetUrl, init);
  } catch (err) {
    const msg = err instanceof Error ? err.message : "";
    const causeMsg =
      err instanceof Error && err.cause instanceof Error ? err.cause.message : "";
    if (msg.includes("BODY_TOO_LARGE") || causeMsg.includes("BODY_TOO_LARGE")) {
      return new Response(JSON.stringify({ detail: "Request body too large" }), {
        status: 413,
        headers: { "content-type": "application/json", "cache-control": "no-store" },
      });
    }
    console.error("[adtestpro-cloud] engine proxy error:", err);
    return new Response("AdTestPro engine temporarily unavailable.", {
      status: 502,
      headers: { "content-type": "text/plain; charset=utf-8", "cache-control": "no-store" },
    });
  }

  const respHeaders = new Headers();
  upstream.headers.forEach((value, key) => {
    const low = key.toLowerCase();
    if (HOP_BY_HOP_HEADERS.has(low)) return;
    respHeaders.append(key, value);
  });

  if (!pathname.startsWith("/static/")) {
    respHeaders.set("cache-control", "no-store");
  }
  respHeaders.set("x-content-type-options", "nosniff");
  respHeaders.set("x-frame-options", "DENY");
  respHeaders.set("referrer-policy", "no-referrer");

  return new Response(upstream.body, {
    status: upstream.status,
    statusText: upstream.statusText,
    headers: respHeaders,
  });
}
