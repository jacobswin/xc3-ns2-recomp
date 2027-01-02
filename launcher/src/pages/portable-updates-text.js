// SPDX-License-Identifier: GPL-3.0-or-later
// New portable workflow strings are isolated from the existing translation tables.
export const portableText = lang => /^zh/.test(lang) ? {
  title: '便携包增量升级',
  note: '选取官方稳定版 ZIP；从 GitHub 核验 SHA-256 和版本。先预览，不写入安装目录。',
  choose: '选择 ZIP 并预览',
  rollback: '预览事务回滚',
  loading: '正在校验，请稍候…',
  preserved: '保留：本地生成程序、配置、存档、游戏数据、构建目录和着色器缓存。',
  potential: '可能需要重建的阶段（由下次 Setup 指纹检查决定）：',
  none: '无需更改受管文件。',
  apply: '确认升级并打开 PowerShell 7',
  undo: '确认回滚并打开 PowerShell 7',
  confirmation: '将准备独立 PowerShell 7 控制台。请关闭游戏和启动器，并在新窗口输入 YES 才执行。继续？',
  handoff: '已打开独立 PowerShell 7 控制台。请关闭启动器和游戏，在控制台输入 YES；结果及恢复操作将在该窗口显示。未自动安装。',
  counts: (a,r,d) => '新增 ' + a + ' · 替换 ' + r + ' · 移除 ' + d,
  list: (shown,total) => '受管更改（显示 ' + shown + '/' + total + ' 项）',
  caveat: '当前需下载完整 ZIP，安装时仅替换变更文件。不验证时不执行。原签名启动器升级路径不受影响。',
  rollbackNote: '回滚仅还原受管包文件，不撤销之后的 Setup 生成内容。',
  pending: '事务备份将保留；下次升级之前可按控制台提示归档已完成事务。'
} : {
  title: 'Incremental portable package',
  note: 'Select an official stable ZIP and verify its SHA-256 and version against GitHub. Preview is read-only.',
  choose: 'Choose ZIP and preview',
  rollback: 'Preview transaction rollback',
  loading: 'Verifying, please wait…',
  preserved: 'Preserved: local generated executable, settings, saves, game data, build directory and shader cache.',
  potential: 'Potential rebuild stages (the next Setup fingerprint check decides):',
  none: 'No managed files need changing.',
  apply: 'Confirm upgrade and open PowerShell 7',
  undo: 'Confirm rollback and open PowerShell 7',
  confirmation: 'Prepare an independent PowerShell 7 console? Close the game and launcher, then type YES in that console before it acts.',
  handoff: 'An independent PowerShell 7 console has opened. Close the launcher and game, then type YES there. Results and recovery instructions appear there. No automatic install.',
  counts: (a,r,d) => 'Add ' + a + ' · Replace ' + r + ' · Remove ' + d,
  list: (shown,total) => 'Managed changes (' + shown + '/' + total + ' shown)',
  caveat: 'Full ZIP download is required; only changed files are installed. No install without verification. The signed launcher updater is unchanged.',
  rollbackNote: 'Rollback restores packaged files only; it does not undo a later Setup rebuild.',
  pending: 'Backups are retained. Archive the completed transaction as instructed in the console before the next update.'
};

export function reportRows(plan, limit = 50) {
  const list = Array.isArray(plan?.report?.changes) ? plan.report.changes : [];
  return {
    total: list.length,
    rows: list.slice(0, limit).map(item => ({
      action: item.old === null ? 'ADD' : item.new === null ? 'REMOVE' : 'REPLACE',
      name: String(item.name ?? '')
    }))
  };
}
