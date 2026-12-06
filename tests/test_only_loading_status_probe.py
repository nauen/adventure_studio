"""Diagnostic-only patch for the observed Gradio 6.33 loading-state traversal."""
BEFORE = 'async update_loading_stati_state(){await Promise.all(Object.entries(this.loading_stati.current).map(([e,t])=>this.update_state_cb(Number(e),{loading_status:t},!1)))}'
AFTER = '''async update_loading_stati_state(){
  const previous = this.__studioProbeLastStatuses ??= new Map();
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


def install_status_diagnostic(page, observe):
    """Serve the same synthetic-test page with only this opt-in patch."""
    def intercept(route):
        reply = route.fetch()
        source = reply.text()
        if source.count(BEFORE) != 1:
            raise RuntimeError("The scheduled probe no longer matches the pinned Gradio build.")
        # Let the browser compute length/encoding for the new diagnostic body.
        headers = {key: value for key, value in reply.headers.items()
                   if key.lower() not in ("content-length", "content-encoding", "etag")}
        route.fulfill(status=reply.status, headers=headers, body=source.replace(BEFORE, AFTER))
        observe(route.request.url.split("/")[-1])

    page.route("**/assets/Blocks-*.js", intercept)
