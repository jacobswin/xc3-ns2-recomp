import { defineConfig } from 'vite';
import { execFileSync } from 'node:child_process';

// Keep the immutable source revision separate from Tauri's updater version.
function revision() {
  try {
    const sha = process.env.GITHUB_SHA || execFileSync('git', ['rev-parse', 'HEAD'], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }).trim();
    return /^[a-f0-9]{40}$/i.test(sha) ? sha.slice(0, 7) : '';
  } catch { return ''; }
}

// Keep branch previews distinct from the released executable without
// making their internal version sort above a future stable update.
function isWorkspacePreview() {
  try {
    const branch = process.env.GITHUB_REF_NAME ||
      execFileSync('git', ['branch', '--show-current'], { encoding:'utf8', stdio:['ignore','pipe','ignore'] }).trim();
    return branch === 'feature/launcher-workspace';
  } catch { return false; }
}

// Tauri expects a fixed dev port and must not have Vite watch the Rust side.
export default defineConfig({
  define: { __XC3_REVISION__: JSON.stringify(revision()), __XC3_UI_PREVIEW__: isWorkspacePreview() },
  clearScreen: false,
  server: {
    port: 1420,
    strictPort: true,
    watch: { ignored: ['**/src-tauri/**'] },
  },
  build: {
    target: 'es2022', // WebView2 is Chromium
    outDir: 'dist',
  },
});
