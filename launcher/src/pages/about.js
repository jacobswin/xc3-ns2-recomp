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
    en: ['Issue diagnostic report','Record status events locally. No logs, files, identifiers, screenshots, game data or saves are collected. Nothing here uploads or posts an issue.','Start recording','Stop and preview','Discard session','Recording. Reproduce the issue, then return here and stop.','Report preview','Optional: driver version (numbers and dots)','Optional: observed frame time (ms)','Reproduction steps (no private information)','Expected behavior','Refresh sanitized preview','Export local JSON report','Editable GitHub Issue draft (copy manually, review and submit yourself)','Only status events after Start are recorded. Detected adapters are local system inventory, not necessarily the active GPU. Driver and frame time can also be entered manually. Review all text before sharing.','Saved report locally.','Could not save report. No existing file was overwritten.','No report yet.','Confirm discard? This removes the current in-memory report and draft.','Copy/edit the draft manually; links to GitHub are not opened by this feature.'],
    'zh-CN': ['问题诊断报告','仅在本机记录状态事件。不采集日志、路径、用户标识、截图、游戏数据或存档。不会上传或提交 Issue。','开始记录','停止并预览','丢弃本次记录','正在记录。复现问题后返回此处停止。','报告预览','可选：显卡驱动版本（数字及小数点）','可选：观察到的帧耗时（毫秒）','复现步骤（请勿填写隐私信息）','预期表现','刷新脱敏预览','导出本地 JSON 报告','可编辑 GitHub Issue 草稿（手动复制、审阅并自行提交）','仅采集开始后发生的状态事件。检测到的显卡是本机硬件清单，并不代表游戏正在使用的显卡。驱动版本和帧耗时也可手动填写。分享前请审阅所有文字。','报告已保存到本机。','保存失败，不会覆盖现有文件。','尚无报告。','确定丢弃？当前内存中的报告和草稿将被清除。','可手动编辑、复制草稿；此功能不会打开 GitHub 链接。'],
    'zh-TW': ['問題診斷報告','僅在本機記錄狀態事件。不蒐集日誌、路徑、使用者識別、截圖、遊戲資料或存檔。不會上傳或提交 Issue。','開始記錄','停止並預覽','捨棄本次記錄','正在記錄。重現問題後返回此處停止。','報告預覽','選填：顯示卡驅動版本（數字及小數點）','選填：觀察到的畫面耗時（毫秒）','重現步驟（請勿填寫隱私資訊）','預期表現','重新整理去識別預覽','匯出本機 JSON 報告','可編輯 GitHub Issue 草稿（手動複製、審閱及自行提交）','僅蒐集開始後發生的狀態事件。偵測到的顯示卡為本機硬體清單，未必是遊戲使用的顯示卡。驅動版本及畫面耗時也可手動填寫。分享前請審閱所有文字。','報告已儲存於本機。','儲存失敗，不會覆蓋現有檔案。','尚無報告。','確定捨棄？記憶體中的報告和草稿將被清除。','可手動編輯、複製草稿；此功能不會開啟 GitHub 連結。'],
    ja: ["問題診断レポート","状態イベントを端末内だけに記録します。ログ、ファイル、識別子、スクリーンショット、ゲームデータ、セーブは収集しません。Issue の自動送信は行いません。","記録開始","停止してプレビュー","記録を破棄","記録中。問題を再現してからここに戻り、停止してください。","レポートのプレビュー","任意：GPU ドライバーのバージョン（数字とドット）","任意：計測したフレーム時間（ms）","再現手順（個人情報は記入しないでください）","期待する動作","匿名化されたプレビューを更新","JSON レポートを端末に保存","編集可能な GitHub Issue 草稿（コピー、確認、送信は手動）","開始後の状態のみ記録します。検出された GPU はシステムの一覧であり、ゲームが使用中とは限りません。ドライバーとフレーム時間は手動入力も可能です。共有前に全文を確認してください。","レポートを端末に保存しました。","保存できませんでした。既存ファイルは上書きしていません。","レポートはまだありません。","記録を破棄しますか？メモリ内のレポートと草稿が消去されます。","草稿は手動で編集・コピーできます。GitHub は開きません。"],
    fr: ["Rapport de diagnostic","Enregistre uniquement les événements d’état en local. Aucun journal, fichier, identifiant, capture, donnée du jeu ou sauvegarde n’est collecté. Aucun envoi automatique.","Démarrer","Arrêter et prévisualiser","Effacer la session","Enregistrement en cours. Reproduisez le problème, puis revenez ici et arrêtez.","Aperçu du rapport","Facultatif : version du pilote GPU (chiffres et points)","Facultatif : temps de trame observé (ms)","Étapes de reproduction (sans données privées)","Comportement attendu","Actualiser l’aperçu expurgé","Exporter le rapport JSON local","Brouillon GitHub Issue modifiable (copier, relire et envoyer vous-même)","Seuls les événements après le démarrage sont enregistrés. Les GPU détectés sont ceux du système, pas nécessairement le GPU actif. Le pilote et le temps de trame peuvent être saisis à la main. Relisez le texte avant de le partager.","Rapport enregistré localement.","Impossible d’enregistrer le rapport. Aucun fichier existant n’a été écrasé.","Pas encore de rapport.","Effacer la session ? Le rapport et le brouillon en mémoire seront perdus.","Modifiez et copiez le brouillon manuellement ; GitHub ne sera pas ouvert."],
    pt: ["Relatório de diagnóstico","Registra eventos de estado apenas localmente. Não coleta logs, arquivos, identificadores, capturas, dados do jogo ou saves. Nenhum envio automático.","Iniciar gravação","Parar e visualizar","Descartar sessão","Gravando. Reproduza o problema, volte aqui e pare a gravação.","Prévia do relatório","Opcional: versão do driver da GPU (números e pontos)","Opcional: tempo de quadro observado (ms)","Passos para reproduzir (sem dados pessoais)","Comportamento esperado","Atualizar prévia anonimizada","Exportar relatório JSON local","Rascunho editável do GitHub Issue (copie, revise e envie manualmente)","Somente eventos após iniciar são gravados. GPUs detectadas são do sistema, não necessariamente a GPU ativa. Driver e tempo de quadro também podem ser inseridos manualmente. Revise o texto antes de compartilhar.","Relatório salvo localmente.","Não foi possível salvar. Nenhum arquivo existente foi sobrescrito.","Ainda não há relatório.","Descartar sessão? O relatório e o rascunho em memória serão apagados.","Edite e copie o rascunho manualmente; GitHub não será aberto."],
    sv: ["Diagnostikrapport","Registrerar endast statushändelser lokalt. Inga loggar, filer, identifierare, skärmbilder, speldata eller sparfiler samlas in. Ingen automatisk överföring.","Börja registrera","Stoppa och förhandsvisa","Rensa session","Registrerar. Återskapa problemet, kom tillbaka hit och stoppa.","Förhandsvisning av rapport","Valfritt: GPU-drivrutinens version (siffror och punkter)","Valfritt: observerad bildtid (ms)","Steg för att återskapa (utan privat information)","Förväntat beteende","Uppdatera avidentifierad förhandsvisning","Exportera lokal JSON-rapport","Redigerbart GitHub Issue-utkast (kopiera, granska och skicka själv)","Endast händelser efter start registreras. Identifierade GPU:er är systemets enheter, inte nödvändigtvis aktiv GPU. Drivrutin och bildtid kan även anges manuellt. Granska texten innan delning.","Rapporten sparades lokalt.","Kunde inte spara rapporten. Ingen befintlig fil skrevs över.","Ingen rapport ännu.","Rensa sessionen? Rapport och utkast i minnet tas bort.","Redigera och kopiera utkastet manuellt; GitHub öppnas inte."],
    de: ["Diagnosebericht","Zeichnet Statusereignisse nur lokal auf. Keine Protokolle, Dateien, Kennungen, Screenshots, Spieldaten oder Spielstände werden erfasst. Kein automatisches Senden.","Aufzeichnung starten","Stoppen und Vorschau","Sitzung verwerfen","Aufzeichnung läuft. Problem reproduzieren, hierher zurückkehren und stoppen.","Berichtsvorschau","Optional: GPU-Treiberversion (Ziffern und Punkte)","Optional: beobachtete Bildzeit (ms)","Schritte zur Reproduktion (keine privaten Daten)","Erwartetes Verhalten","Bereinigte Vorschau aktualisieren","Lokalen JSON-Bericht exportieren","Bearbeitbarer GitHub-Issue-Entwurf (selbst kopieren, prüfen und senden)","Nur Ereignisse nach dem Start werden aufgezeichnet. Erkannte GPUs sind Geräte des Systems, nicht zwingend die aktive GPU. Treiber und Bildzeit können auch manuell eingegeben werden. Vor dem Teilen alle Texte prüfen.","Bericht lokal gespeichert.","Speichern fehlgeschlagen. Keine vorhandene Datei wurde überschrieben.","Noch kein Bericht.","Sitzung verwerfen? Bericht und Entwurf im Arbeitsspeicher werden gelöscht.","Entwurf manuell bearbeiten und kopieren; GitHub wird nicht geöffnet."]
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
    diagnostics.start({version,revision});
    const id = diagnostics.sessionId;
    redraw();
    const environment = await api('diagnostic_environment').catch(()=>({platform:'unknown'}));
    diagnostics.enrich(id,environment);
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
