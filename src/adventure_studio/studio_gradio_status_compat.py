"""Compatibility fix for Gradio 6.33's repeated unchanged loading states.

The stock bundle is never modified on disk. A fingerprint limits the fix to
the profiled release; a different upstream bundle is served normally.
"""
from hashlib import sha256
from importlib.resources import files

_ASSET = "Blocks-MVtqv0lS.js"
_UPSTREAM_SHA = "b37d3c019c863fa413b272b695b7cdfab14a10b203f0876df92b675635e9da1b"
_ORIGINAL = (
    b"async update_loading_stati_state(){await Promise.all(Object.entries(this.loading_stati.current)"
    b".map(([e,t])=>this.update_state_cb(Number(e),{loading_status:t},!1)))}"
)
_DEDUP = b'''async update_loading_stati_state(){
  if (this.__adventureStudioStatusSource !== this.dependencies_by_fn) {
    this.__adventureStudioStatusSource = this.dependencies_by_fn;
    this.__adventureStudioStatuses = new Map();
  }
  const previous = this.__adventureStudioStatuses;
  const ids = new Set();
  const updates = [];
  for (const [id,status] of Object.entries(this.loading_stati.current)) {
    ids.add(id);
    const digest = JSON.stringify(status);
    if (previous.get(id) === digest) continue;
    previous.set(id, digest);
    updates.push(this.update_state_cb(Number(id), {loading_status:status}, false));
  }
  for (const id of previous.keys()) if (!ids.has(id)) previous.delete(id);
  await Promise.all(updates);
}'''


def _patch(content):
    if sha256(content).hexdigest() != _UPSTREAM_SHA or content.count(_ORIGINAL) != 1:
        return None
    return content.replace(_ORIGINAL, _DEDUP)


class GradioLoadingStateCompatibility:
    """Serve the version-matched asset; all other ASGI requests pass through."""

    def __init__(self, app):
        self.app = app
        asset = files("gradio").joinpath("templates", "frontend", "assets", _ASSET)
        self.content = _patch(asset.read_bytes()) if asset.is_file() else None

    async def __call__(self, scope, receive, send):
        if (self.content is None or scope["type"] != "http"
                or scope["path"] != f"/assets/{_ASSET}" or scope["method"] not in ("GET", "HEAD")):
            return await self.app(scope, receive, send)
        from starlette.responses import Response
        response = Response(
            self.content if scope["method"] == "GET" else b"",
            media_type="text/javascript",
            headers={"Cache-Control": "no-store", "Content-Length": str(len(self.content))},
        )
        return await response(scope, receive, send)
