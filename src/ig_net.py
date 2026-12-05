"""Time limit on every REST call to IG (5 Dec 2026, doc 356).
The trading-ig client sets no timeout. When IG silently dropped a kept-alive connection, the next call hung until the socket gave up - 15-16 minutes
(live log 4 Dec 10:30-10:46 UTC: "[range] NQ sync: ('Connection aborted.', RemoteDisconnected(...))"). The call was made inside the price-stream
callback, so no engine saw a price or managed a position while it hung: 26 times on 6 days on the live book since 5 Nov (265 minutes), 48 times on demo.
guard(session): every request gets a (connect, read) timeout; a READ (GET) that fails on the connection or times out is retried once, which opens a
fresh connection. Orders and other writes (POST/PUT/DELETE) are NEVER retried here - a second send could double an order; they fail fast and the
caller's own handling applies, exactly as it did when the hung call finally errored."""
import requests

CONNECT, READ = 5.0, 15.0


def guard(session, connect=CONNECT, read=READ, log=None):
    if getattr(session, "_qlab_guarded", False): return session
    orig = session.request

    def request(method, url, **kw):
        kw.setdefault("timeout", (connect, read))
        try: return orig(method, url, **kw)
        except (requests.ConnectionError, requests.Timeout) as ex:
            if str(method).upper() != "GET": raise
            if log:
                try: log(f"IG GET failed ({type(ex).__name__}) - one retry on a fresh connection")
                except Exception: pass
            return orig(method, url, **kw)

    session.request = request; session._qlab_guarded = True
    return session
