import { getVersion } from '@tauri-apps/api/app';
import { api, esc, icon, refreshIcons, toast } from '../util.js';
import { t, getLang } from '../i18n.js';
import { diagnostics, issueDraft, TEXT_LIMIT } from '../diagnostic-report.js';

export async function render(el) {
  const revision = __XC3_REVISION__;
  let version = '';
  try {
    version = await getVersion();
  } catch {
    version = 'dev';
  }
  function draw() {
    el.innerHTML = `
    <div class="page">
      <div class="hero">
        <h1>${esc(t('about.title'))}</h1>
        <p class="dim">${esc(t('about.intro'))}</p>
      </div>
      <div class="card">
        <h2>${icon('info')}${esc(t('brand.name'))} ${esc(t('about.launcherWord'))}</h2>

        <dl class="kv">
          <dt>${esc(t('about.version'))}</dt><dd>${esc(version)}</dd>
          <dt>${esc(t('about.build'))}</dt><dd><code id="build-revision">${esc(revision || 'dev')}</code>
          ${__XC3_UI_PREVIEW__ ? `<span class="chip warn" id="preview-label">${esc(t('nav.preview'))}</span>` : ''}</dd>
          <dt>${esc(t('about.licence'))}</dt><dd>GPL-3.0-or-later</dd>
          <dt>${esc(t('about.builtWith'))}</dt><dd>Tauri 2, Lucide icons (ISC)</dd>
          <dt>${esc(t('about.credits'))}</dt><dd>${esc(t('about.creditsText'))}</dd>
        </dl>
      </div>
      <section id="diagnostic-report" class="card"></section>
      <div class="banner warn">
        ${icon('triangle-alert')}
        <div>${esc(t('about.legal'))}</div>
      </div>
    </div>`;
    renderDiagnostics(el.querySelector('#diagnostic-report'), version, revision);
    refreshIcons();
  }

  draw();
}

function renderDiagnostics(host, version, revision) {
  if (!host) return;
  const strings = {
    en: ['Issue diagnostic report','Record status events locally. No logs, files, identifiers, screenshots, game data or saves are collected. Nothing here uploads or posts an issue.','Start recording','Stop and preview','Discard session','Recording. Reproduce the issue, then return here and stop.','Report preview','Optional: driver version (numbers and dots)','Optional: observed frame time (ms)','Reproduction steps (no private information)','Expected behavior','Refresh sanitized preview','Export local JSON report','Editable GitHub Issue draft (copy manually, review and submit yourself)','Only status events after Start are recorded. Driver and frame time are optional manual observations. Review all text before sharing.','Saved report locally.','Could not save report. No existing file was overwritten.','No report yet.','Confirm discard? This removes the current in-memory report and draft.','Copy/edit the draft manually; links to GitHub are not opened by this feature.'],
    'zh-CN': ['问题诊断报告','仅在本机记录状态事件。不采集日志、路径、用户标识、截图、游戏数据或存档。不会上传或提交 Issue。','开始记录','停止并预览','丢弃本次记录','正在记录。复现问题后返回此处停止。','报告预览','可选：显卡驱动版本（数字及小数点）','可选：观察到的帧耗时（毫秒）','复现步骤（请勿填写隐私信息）','预期表现','刷新脱敏预览','导出本地 JSON 报告','可编辑 GitHub Issue 草稿（手动复制、审阅并自行提交）','仅采集开始后发生的状态事件。驱动版本和帧耗时可手动填写。分享前请审阅所有文字。','报告已保存到本机。','保存失败，不会覆盖现有文件。','尚无报告。','确定丢弃？当前内存中的报告和草稿将被清除。','可手动编辑、复制草稿；此功能不会打开 GitHub 链接。'],
    'zh-TW': ['問題診斷報告','僅在本機記錄狀態事件。不蒐集日誌、路徑、使用者識別、截圖、遊戲資料或存檔。不會上傳或提交 Issue。','開始記錄','停止並預覽','捨棄本次記錄','正在記錄。重現問題後返回此處停止。','報告預覽','選填：顯示卡驅動版本（數字及小數點）','選填：觀察到的畫面耗時（毫秒）','重現步驟（請勿填寫隱私資訊）','預期表現','重新整理去識別預覽','匯出本機 JSON 報告','可編輯 GitHub Issue 草稿（手動複製、審閱及自行提交）','僅蒐集開始後發生的狀態事件。驅動版本及畫面耗時可手動填寫。分享前請審閱所有文字。','報告已儲存於本機。','儲存失敗，不會覆蓋現有檔案。','尚無報告。','確定捨棄？記憶體中的報告和草稿將被清除。','可手動編輯、複製草稿；此功能不會開啟 GitHub 連結。']
  };
  const l = strings[getLang()] || strings.en;
  const n = diagnostics.notes, phase = diagnostics.phase, report = diagnostics.report();
  const field = (id, label, value, size, large = false) => 
    '<label class="stack" for="'+id+'"><span>'+esc(label)+'</span>'+
    (large ? '<textarea id="'+id+'" rows="4" maxlength="'+size+'">'+esc(value)+'</textarea>'
      : '<input id="'+id+'" maxlength="'+size+'" value="'+esc(value)+'" />')+'</label>';
  host.innerHTML = '<h2>'+icon('shield-check')+esc(l[0])+'</h2><p class="dim">'+esc(l[1])+'</p>'+
    '<p class="faint">'+esc(l[14])+'</p><div class="row">'+
    (phase === 'idle' ? '<button id="diag-start" class="btn primary">'+esc(l[2])+'</button>' :
      (phase === 'recording' ? '<button id="diag-stop" class="btn primary">'+esc(l[3])+'</button>' : '')+
      '<button id="diag-discard" class="btn">'+esc(l[4])+'</button>')+'</div>'+
    '<p role="status">'+esc(phase === 'recording' ? l[5] : phase === 'idle' ? l[17] : '')+'</p>'+
    (report ? '<div class="stack">'+field('diag-driver',l[7],n.driver,32)+field('diag-frame',l[8],n.frame,12)+
      field('diag-repro',l[9],n.repro,TEXT_LIMIT,true)+field('diag-expect',l[10],n.expected,TEXT_LIMIT,true)+
      '<button class="btn" id="diag-preview">'+esc(l[11])+'</button>'+
      '<h3>'+esc(l[6])+'</h3><pre id="diag-json" style="white-space:pre-wrap;overflow-wrap:anywhere">'+esc(JSON.stringify(report,null,2))+'</pre>'+
      '<button class="btn" id="diag-export">'+esc(l[12])+'</button>'+
      '<label class="stack" for="diag-draft"><span>'+esc(l[13])+'</span><textarea id="diag-draft" rows="12" maxlength="32768">'+
      esc(issueDraft(report))+'</textarea></label><p class="faint">'+esc(l[19])+'</p></div>' : '');
  const q = id => host.querySelector('#'+id);
  const redraw = () => { renderDiagnostics(host,version,revision); refreshIcons(); };
  q('diag-start')?.addEventListener('click',async () => {
    q('diag-start').disabled = true;
    const platform = await api('diagnostic_platform').catch(()=>'unknown');
    diagnostics.start({version,revision,platform});
    redraw();
  });
  q('diag-stop')?.addEventListener('click',()=>{diagnostics.stop();redraw();});
  q('diag-discard')?.addEventListener('click',()=>{if(confirm(l[18])){diagnostics.discard();redraw();}});
  const edit = () => diagnostics.edit({driver:q('diag-driver').value,frame:q('diag-frame').value,
    repro:q('diag-repro').value,expected:q('diag-expect').value});
  q('diag-preview')?.addEventListener('click',()=>{edit();redraw();});
  // Editing the form invalidates the displayed JSON until explicitly refreshed.
  for (const id of ['diag-driver','diag-frame','diag-repro','diag-expect']) q(id)?.addEventListener('input',()=>{
    q('diag-export').disabled=true;
    q('diag-json').hidden=true;
    q('diag-draft').disabled=true;
  });
  q('diag-export')?.addEventListener('click',async () => {
    const button = q('diag-export');button.disabled=true;
    try {
      if (await api('diagnostic_export',{report:JSON.stringify(diagnostics.report(),null,2)})) toast(l[15]);
    } catch {toast(l[16],'error');}
    finally {button.disabled=false;}
  });
}
