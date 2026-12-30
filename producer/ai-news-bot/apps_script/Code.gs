var SHEET_ID = '18LBLoAAZgSTJbYqTwMZo25usmn4ceHVnsuUaU67BgKg';
var SHEET_NAME = 'Sent Log';
var AUDIO_FOLDER_ID = '1K_pNcjQDTkNL2BBLQgTn6LSJboqr2NNN';
var MAX_AUDIO_BYTES = 15 * 1024 * 1024;
var AUDIO_MAX_AGE_DAYS = 20;


function getSheet_() {
  var ss = SpreadsheetApp.openById(SHEET_ID);
  var sheet = ss.getSheetByName(SHEET_NAME);
  if (!sheet) {
    throw new Error('تب پیدا نشد: ' + SHEET_NAME);
  }
  return sheet;
}


function doGet() {
  return HtmlService.createHtmlOutputFromFile('index')
    .setTitle('اخبار هوش مصنوعی — آرشیو اخبار')
    .setXFrameOptionsMode(HtmlService.XFrameOptionsMode.ALLOWALL);
}


function formatDateValue_(val) {
  if (!val) return '';
  if (Object.prototype.toString.call(val) === '[object Date]' && !isNaN(val.getTime())) {
    return Utilities.formatDate(val, Session.getScriptTimeZone(), 'yyyy-MM-dd');
  }
  return String(val).trim();
}


function getNews() {
  var sheet = getSheet_();
  var lastRow = sheet.getLastRow();
  if (lastRow < 2) return [];




  var values = sheet.getRange(2, 1, lastRow - 1, 10).getValues();
  var items = [];


  for (var i = 0; i < values.length; i++) {
    var row = values[i];
    var title = String(row[4] || '').trim();
    var url = String(row[5] || '').trim();
    if (!title && !url) continue;


    items.push({
      rowIndex: i + 2,
      date: formatDateValue_(row[0]),
      category: String(row[1] || '').trim(),
      modality: String(row[2] || '').trim(),
      source: String(row[3] || '').trim(),
      title: title,
      url: url,
      summary: String(row[6] || '').trim(),
      related: String(row[7] || '').trim(),


      personalTag: String(row[8] || '').trim(),
      shortTitle: String(row[9] || '').trim() || title
    });
  }


  items.reverse();
  return items;
}


function setPersonalTag(rowIndex, tag) {
  var rowNum = Number(rowIndex);
  if (!rowNum || rowNum < 2) {
    throw new Error('شماره ردیف نامعتبر است.');
  }
  var sheet = getSheet_();
  var cleanTag = String(tag || '').trim();
  sheet.getRange(rowNum, 9).setValue(cleanTag);
  return { ok: true, rowIndex: rowNum, personalTag: cleanTag };
}


function isAudioFile_(file) {
  var mime = String(file.getMimeType() || '').toLowerCase();
  if (mime.indexOf('audio/') === 0) return true;
  var name = String(file.getName() || '').toLowerCase();
  var exts = ['.mp3', '.wav', '.m4a', '.ogg'];
  for (var i = 0; i < exts.length; i++) {
    if (name.endsWith(exts[i])) return true;
  }
  return false;
}


function getAudioFiles() {
  var folder = DriveApp.getFolderById(AUDIO_FOLDER_ID);
  var files = folder.getFiles();
  var list = [];


  while (files.hasNext()) {
    var file = files.next();
    if (file.isTrashed()) continue;
    if (!isAudioFile_(file)) continue;


    var created = file.getDateCreated();
    var id = file.getId();
    var sizeBytes = file.getSize();


    list.push({
      id: id,
      name: file.getName(),
      date: Utilities.formatDate(created, 'America/Chicago', 'yyyy-MM-dd HH:mm'),
      sizeKB: Math.round(sizeBytes / 1024),
      mimeType: file.getMimeType() || 'audio/mpeg',
      downloadUrl: 'https://drive.google.com/uc?export=download&id=' + id,
      createdMs: created.getTime()
    });
  }


  list.sort(function(a, b) {
    return b.createdMs - a.createdMs;
  });


  var result = [];
  for (var j = 0; j < list.length; j++) {
    result.push({
      id: list[j].id,
      name: list[j].name,
      date: list[j].date,
      sizeKB: list[j].sizeKB,
      mimeType: list[j].mimeType,
      downloadUrl: list[j].downloadUrl
    });
  }
  return result;
}


function getAudioBase64(fileId) {
  var cleanId = String(fileId || '').trim();
  if (!cleanId) {
    return { ok: false, error: 'شناسه فایل صوتی نامعتبر است.' };
  }


  var file;
  try {
    file = DriveApp.getFileById(cleanId);
  } catch (e) {
    return { ok: false, error: 'فایل صوتی پیدا نشد.' };
  }


  if (file.isTrashed()) {
    return { ok: false, error: 'این فایل صوتی در سطل زباله است.' };
  }


  var belongsToFolder = false;
  var parents = file.getParents();
  while (parents.hasNext()) {
    if (parents.next().getId() === AUDIO_FOLDER_ID) {
      belongsToFolder = true;
      break;
    }
  }
  if (!belongsToFolder) {
    return { ok: false, error: 'دسترسی به این فایل مجاز نیست.' };
  }


  var sizeBytes = file.getSize();
  if (sizeBytes <= 0) {
    return { ok: false, error: 'فایل صوتی خالی است.' };
  }
  if (sizeBytes > MAX_AUDIO_BYTES) {
    return { ok: false, error: 'حجم فایل بیشتر از ۱۵ مگابایت است؛ لطفاً از دکمه دانلود استفاده کن.' };
  }


  var blob = file.getBlob();
  var mimeType = blob.getContentType() || file.getMimeType() || 'audio/mpeg';
  var base64 = Utilities.base64Encode(blob.getBytes());


  return {
    ok: true,
    mimeType: mimeType,
    base64: base64,
    name: file.getName()
  };
}


function cleanupOldAudio() {
  var cutoff = new Date().getTime() - (AUDIO_MAX_AGE_DAYS * 24 * 60 * 60 * 1000);
  var files = DriveApp.getFolderById(AUDIO_FOLDER_ID).getFiles();


  while (files.hasNext()) {
    var file = files.next();
    if (!file.isTrashed() && file.getDateCreated().getTime() < cutoff) {
      file.setTrashed(true);
    }
  }
}
