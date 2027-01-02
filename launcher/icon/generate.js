// SPDX-License-Identifier: GPL-3.0-or-later
// Use the same renderer as the packaged application, without generating mobile assets in the repo.
import { run } from '@tauri-apps/cli';
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { basename, join } from 'node:path';

const out = mkdtempSync(join(tmpdir(), 'xc3-icons-'));
try {
  await run(['icon', 'icon/xc3.svg', '--output', out]);
  const { bundle } = JSON.parse(readFileSync('src-tauri/tauri.conf.json', 'utf8'));
  for (const file of bundle.icon) {
    const bytes = readFileSync(join(out, basename(file)));
    const target = join('src-tauri', file);
    if (process.argv.includes('--check')) {
      if (!readFileSync(target).equals(bytes)) throw new Error('Run npm run icons to refresh ' + target);
    } else {
      writeFileSync(target, bytes);
    }
  }
} finally {
  rmSync(out, { recursive: true, force: true });
}
