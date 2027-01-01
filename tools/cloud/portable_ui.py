# SPDX-License-Identifier: GPL-3.0-or-later
"""Exercise the release frontend with mocked OS pickers and IPC. No game, downloads or installation."""
import json
import shutil
import subprocess
from launcher_smoke import DIST, MOCK, ORIGIN, route_local, sync_playwright, expect

VERSION = json.loads((DIST.parent / "src-tauri/tauri.conf.json").read_text(encoding="utf-8"))["version"]
PICKER = r"""
const fallback = window.__TAURI_INTERNALS__.invoke;
window.calls = [];
window.__TAURI_INTERNALS__.invoke = async (cmd,args) => {
  const log = (...event) => window.calls.push(event);
  switch(cmd) {
    case 'plugin:app|version': return window.version;
    case 'get_config': return {lang:"en", dump_dir:"", isolated:true, game_dir:"", repo_dir:"", jobs:0};
    case 'get_overview': return {repo_ok:true, exe:'mock'};
    case 'setup_status':
      log(cmd);
      return {package:true, complete:false, progress:{state:window.running?'running':'idle'}, steps:[], log:[],
              jobs:8, cpu_problem:window.mode==='cpu'?'test error':''};
    case 'pick_folder':
    case 'pick_nup':
      log(cmd);
      return window.mode==='cancel'?null:cmd==='pick_folder'?'input folder':'test.nup';
    case 'import_nup':
      log(cmd,args.path);
      if(window.mode==='bad-file') throw 'input rejected';
      return 'imported';
    case 'validate_dump':
      log(cmd,args.path);
      return {chosen:window.mode==='bad-folder'?null:{}, candidates:[], dlc:[], errors:[]};
    case 'save_dump':
      log(cmd,args.path);
      return;
    case 'start_setup':
      log(cmd);
      window.running = true;
      return;
    default: return fallback(cmd,args);
  }
};
"""


def test(browser, mode):
    page = browser.new_page(viewport={"width": 1080, "height": 900})
    page.set_default_timeout(5000)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.route("**/*", route_local)
    page.add_init_script(MOCK + PICKER + f"window.version={json.dumps(VERSION)};window.mode='{mode}';")
    page.goto(ORIGIN)
    button = "#browse" if mode in ("folder", "bad-folder", "cpu") else "#browse-nup"
    page.wait_for_selector(button)
    page.evaluate("window.calls=[]")
    page.click(button)
    page.wait_for_function("window.calls.some(e=>e[0]==='setup_status')")
    events = page.evaluate("window.calls.filter(e=>e[0]!=='setup_status')")
    if mode in ("folder", "nup"):
        source = "input folder" if mode == "folder" else "imported"
        prefix = [["pick_folder"]] if mode == "folder" else [["pick_nup"], ["import_nup", "test.nup"]]
        assert events == prefix + [["validate_dump", source], ["save_dump", source], ["start_setup"]], events
        expect(page.locator("#browse")).to_be_disabled()
        expect(page.locator("#browse-nup")).to_be_disabled()
        expect(page.locator("#setup-cancel")).to_be_visible()
    else:
        assert not any(call[0] in ("start_setup", "save_dump") for call in events), events
        expect(page.locator(button)).to_be_enabled()
    if mode == "cancel":
        page.click("[data-page=about]")
        revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=DIST, text=True).strip()
        expect(page.locator("#build-revision")).to_have_text(revision[:7])
        expect(page.locator(".kv dd").first).to_have_text(VERSION)
    assert page.evaluate("window.updateRequests") == []
    assert not errors, errors
    page.close()
    print("PASS", mode)


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        for mode in ("cancel", "bad-file", "bad-folder", "cpu", "folder", "nup"):
            test(browser, mode)
        browser.close()
