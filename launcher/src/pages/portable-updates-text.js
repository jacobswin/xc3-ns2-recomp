// SPDX-License-Identifier: GPL-3.0-or-later
// New portable workflow strings are isolated from the existing translation tables.
export const portableText = lang => /^zh/.test(lang) ? {
  title: '便携包增量升级',
  note: '可直接下载稳定版，或选择已下载的官方 ZIP。校验通过后先预览，再确认安装。',
  download: '下载并预览',
  auto: '启动时自动检查并下载新版，安装前先确认',
  cancel: '取消下载',
  cached: '已复用本机校验通过的 ZIP，请查看更改。',
  ready: '更新包已下载并校验，请查看更改。',
  choose: '选择 ZIP 并预览',
  rollback: '预览事务回滚',
  archive: '已验收当前版本，归档上一交易备份',
  archiveConfirm: '确认归档（保留全部备份）',
  archiveQuestion: '你已验收当前版本/回滚结果？归档只重命名交易目录并保留所有备份，不删除任何文件；归档后标准回滚不再使用该交易。确认继续？',
  archiveStates: {none:'没有待处理交易，下次更新可以继续。', committed:'上一交易已完整提交，可确认归档。', 'rolled-back':'上一交易已完整回滚，可确认归档。', staging:'已验证 staging 未更改原安装，可确认归档。', prepared:'上一交易尚未恢复，禁止归档；请先回滚。', unverified:'交易缺少可验证日志/标记，禁止归档；需要人工恢复。'},
  archiveDone: path => '已归档并保留全部备份：' + path + '。下次更新可以继续。',
  archiveBlocked: '检测到上一交易；请先验收并归档，或回滚未完成交易，再继续升级。',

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
  rollbackNote: '回滚仅还原受管包文件，不恢复 Finish upgrade 之后重新生成的本机程序、DLL、构建清单或缓存。回滚后，请先进入旧版 Setup，按提示完成必要重建，确认全部就绪后才能游玩。',
  snapshotNote: '运行 Finish upgrade 前，如需完整恢复旧版，请保留同一时点的完整安装快照（程序、版本标记、构建清单、缓存、配置），并单独备份每个独立 Profile 的存档。仅保留交易备份不能撤销 Setup 或游戏对存档的后续修改。',
  pending: '交易备份将保留；验收后可在本页归档已完成交易，再开始下一次升级。'
} : {
  title: 'Incremental portable package',
  note: 'Download the stable release here or select an official ZIP. Review the verified changes before installing.',
  download: 'Download and preview',
  auto: 'Check and download at startup. Ask before installing.',
  cancel: 'Cancel download',
  cached: 'Verified the cached ZIP. Review the changes.',
  ready: 'Downloaded and verified. Review the changes.',
  choose: 'Choose ZIP and preview',
  rollback: 'Preview transaction rollback',
  archive: 'Accept current version and archive previous transaction',
  archiveConfirm: 'Confirm archive (keep all backups)',
  archiveQuestion: 'Have you accepted the current version or rollback result? Archiving only renames the transaction folder, retains all backups and removes nothing; standard rollback will no longer use this transaction. Continue?',
  archiveStates: {none:'No outstanding transaction; the next update can proceed.', committed:'Previous transaction committed and verified; archive is available.', 'rolled-back':'Previous transaction rolled back and verified; archive is available.', staging:'Verified staging did not change the old installation; archive is available.', prepared:'Unrecovered transaction; archive is blocked. Roll back first.', unverified:'No verifiable journal/staging marker; archive is blocked pending manual recovery.'},
  archiveDone: path => 'Archived with all backups retained: ' + path + '. The next update can proceed.',
  archiveBlocked: 'Previous transaction exists. Accept and archive it, or recover the incomplete transaction, before upgrading.',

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
  rollbackNote: 'Rollback restores packaged files only, not the generated executable, DLLs, build manifest or cache changed by a later Finish upgrade. After rollback, open the old Setup and finish any required rebuild before Play.',
  snapshotNote: 'Before Finish upgrade, keep a consistent full installation snapshot (program, version markers, build manifest, cache and settings) if you need complete restoration, plus separate backups of each independent save profile. Transaction backups alone cannot undo Setup or later save changes.',
  pending: 'Backups are retained. After accepting the result, archive the completed transaction here before the next update.'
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
