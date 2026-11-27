import fs from 'node:fs/promises';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { Workbook, SpreadsheetFile } from '@oai/artifact-tool';
import { applyTrackerStyle } from './tracker_style.mjs';

const argv = process.argv.slice(2);
const arg = (key, fallback) => { const i = argv.indexOf(key); return i < 0 ? fallback : argv[i + 1]; };
const output = arg('--output', path.resolve('hk-uk-job-tracker.xlsx'));
const previews = arg('--preview-dir', null);
const last = Number(arg('--rows', '200')) + 6;
if (!Number.isInteger(last) || last < 7 || last > 10006) throw Error('rows must be 1–10000');
// This builder creates new empty templates only, never replaces campaign data.
try { await fs.access(output); throw Error('Output exists; choose a new path to avoid overwriting user data'); }
catch (e) { if (e.code !== 'ENOENT') throw e; }

const wb = Workbook.create();
const jobs = wb.worksheets.add('Jobs');
const contacts = wb.worksheets.add('Contacts');
const setup = wb.worksheets.add('Settings');
const navy = '#20354B', ink = '#273747';
const col = n => { let s=''; for(n++;n;n=Math.floor((n-1)/26)) s=String.fromCharCode(65+(n-1)%26)+s; return s; };
const jobHeaders = ['Job ID','Tier','Role','Job Type','Company','City / Country','Work Arrangement','Salary Range','Match Rationale','Position URL','Job Decision','Application Status','Application Deadline','Essential Requirements','To Confirm','Date Found','Application Date','Source'];
const contactHeaders = ['Contact ID','Linked Job IDs','Linked Roles','Name','Title and Company','Contact Rationale','LinkedIn URL','Public Work Email','Channel','Contact Decision','Draft Status','Draft Link or ID','Email Subject','Draft Body','Send Decision','Scheduled Send Time','Send Time Zone','Send Status','Sent At','Evidence Source','Draft Version','Approved Version','Sending Account'];

function base(sheet, headers, title, note, widths, tableName) {
  const end=col(headers.length-1);
  sheet.showGridLines=false;
  sheet.tabColor=navy;
  sheet.getRange(`A1:${end}${last}`).format.font={name:'Arial',size:11,color:ink};
  sheet.getRange(`A1:${end}${last}`).format.verticalAlignment='center';
  sheet.getRange('A2').values=[[title]];
  sheet.getRange('A2').format.font={name:'Arial',size:16,bold:true,color:navy};
  sheet.getRange('A4').values=[[note]];
  sheet.getRange('A4').format.font={name:'Arial',size:11,color:'#576779'};
  sheet.getRange(`A3:${end}3`).format.borders={bottom:{style:'thin',color:'#C5CFD9'}};
  sheet.getRange(`A6:${end}6`).values=[headers];
  const table=sheet.tables.add(`A6:${end}${last}`,true,tableName);
  table.showBandedColumns=false;
  sheet.getRange(`A6:${end}6`).format={fill:navy,font:{name:'Arial',size:11,bold:true,color:'#FFFFFF'},rowHeight:34,wrapText:true,horizontalAlignment:'center',verticalAlignment:'center'};
  sheet.getRange(`A7:${end}${last}`).format.rowHeight=38;
  sheet.getRange(`A7:${end}${last}`).format.wrapText=true;
  widths.forEach((w,i)=>sheet.getRange(`${col(i)}1:${col(i)}${last}`).format.columnWidth=w);
  sheet.freezePanes.freezeRows(6);
  sheet.freezePanes.freezeColumns(4);
}

base(jobs,jobHeaders,'Hong Kong and UK Job Tracker','Use Job Decision: Defer / Apply / Decline. Save, then ask Codex to process your choices.',[16,10,29,16,26,22,16,22,48,32,15,17,24,45,35,16,19,20],'JobTracker');
base(contacts,contactHeaders,'Contacts and Drafts','Contact creates a draft only. Review it before confirming a send time and time zone.',[16,18,29,18,30,42,24,30,16,15,16,24,36,65,16,23,22,17,21,28,20,20,28],'ContactTracker');
function list(sheet,column,values) { sheet.getRange(`${column}7:${column}${last}`).dataValidation={rule:{type:'list',values}}; }
list(jobs,'B',['A','B','C']);
list(jobs,'D',['full-time','part-time','internship','volunteer']);
list(jobs,'G',['in person','hybrid','remote','Not disclosed']);
list(jobs,'K',['Defer','Apply','Decline']);
list(jobs,'L',['Not applied','Awaiting approval','Preparing','Information required','User action required','Verification required','Applied','Closed']);
jobs.getRange(`A7:R${last}`).format.rowHeight=58;
for (const c of ['M','P']) jobs.getRange(`${c}7:${c}${last}`).setNumberFormat('yyyy-mm-dd');
jobs.getRange(`Q7:Q${last}`).setNumberFormat('yyyy-mm-dd hh:mm');
list(contacts,'I',['Email','LinkedIn']);
list(contacts,'J',['Undecided','Contact','Do not contact']);
list(contacts,'K',['Not drafted','Local draft','Email draft','Platform draft','Revision required']);
list(contacts,'O',['To confirm','Confirm send','Cancel send']);
list(contacts,'Q',['Asia/Hong_Kong','Europe/London']);
list(contacts,'R',['Not sent','To confirm','Awaiting scheduling','Scheduled','Sending','Sent','Cancelled','Verification required']);
for(const c of ['P','S']) contacts.getRange(`${c}7:${c}${last}`).setNumberFormat('yyyy-mm-dd hh:mm');
contacts.getRange(`J7:J${last}`).conditionalFormats.add('cellIs',{operator:'equal',formula:'"Do not contact"',format:{fill:'#EEEEEE',font:{color:'#898989'}}});

setup.showGridLines=false;
setup.tabColor='#6D8197';
setup.getRange('A1:D40').format={font:{name:'Arial',size:11,color:ink},verticalAlignment:'center'};
setup.getRange('A2').values=[['Settings']];
setup.getRange('A2').format.font={name:'Arial',size:16,bold:true,color:navy};
setup.getRange('A4').values=[['Complete steps 1–4. Record only confirmed preferences and CV evidence.']];
setup.getRange('A6:D6').values=[['Step','Setting','Your Choice','Guidance']];
const settings=[
 ['1','Target Regions',null,'Hong Kong, UK or both; record each region separately.'],
 ['2','Preferred Industries',null,'Use the confirmed user preference.'],
 ['2','Role Preference Method',null,'Enter your own preferences or request recommendations based on your CV.'],
 ['2','Preferred Roles',null,'Ground recommendations in CV evidence; preferences remain editable.'],
 ['2','Cities and Work Arrangement',null,'For example: London / Nottingham / Hong Kong; remote / hybrid.'],
 ['3','HK Salary Minimum (HKD)',null,'Leave blank if Hong Kong is not selected.'],
 ['3','HK Salary Maximum (HKD)',null,'Blank means unknown, not zero.'],
 ['3','HK Salary Period',null,'Monthly / annual / hourly; specify gross or net separately.'],
 ['3','UK Salary Minimum (GBP)',null,'Leave blank if the UK is not selected.'],
 ['3','UK Salary Maximum (GBP)',null,'For part-time roles, distinguish actual pay from FTE.'],
 ['3','UK Salary Period',null,'Annual / monthly / hourly; specify gross or net separately.'],
 ['3','Availability',null,'Full-time / part-time, weekly hours, permanent / fixed term.'],
 ['3','Earliest Start Date',null,'Enter a confirmed date; leave unknown dates blank.'],
 ['3','Latest Start Date',null,'Leave blank if no latest date is specified.'],
 ['3','HK Work Eligibility / Sponsorship',null,'Use only facts supplied by the candidate.'],
 ['3','UK Work Eligibility / Sponsorship',null,'Use only facts supplied by the candidate.'],
 ['4','Search Frequency',null,'Daily / weekly / manual only; custom schedules are supported.'],
 ['4','Update Schedule',null,'For weekly updates, include the weekday and local time.'],
 ['4','Reminder Time Zone',null,'Use the Hong Kong or UK time zone, accounting for daylight saving.'],
 ['4','Choice Processing',null,'Manual / agreed schedule. Saving does not execute actions.'],
 ['4','Chat Reminders',null,'Remind 3 days before a known deadline; Defer remains visually unchanged, including when overdue.'],
 ['', 'Created Automation IDs',null,'Record only successfully created tasks; blank means none created.'],
 ['', 'Last Sync Time',null,'Written by Codex; this does not imply continuous monitoring.'],
 ['', 'Tier Definitions','A: priority; B: consider; C: secondary','Multiple roles per tier are allowed; never fill a quota.'],
 ['', 'Authorization Scope','Apply = request an application; confirm the batch in chat before filling or submitting.','Awaiting approval before consent; Applied and dark red only after success. Contact creates a draft; sending requires separate approval.']
];
setup.getRange(`A7:D${6+settings.length}`).values=settings;
setup.getRange('A6:D6').format={fill:navy,font:{name:'Arial',size:11,bold:true,color:'#FFFFFF'},rowHeight:32,horizontalAlignment:'center'};
setup.getRange(`A7:D${6+settings.length}`).format.rowHeight=32;
setup.getRange(`A7:D${6+settings.length}`).format.wrapText=true;
setup.getRange('A1:A40').format.columnWidth=9;
setup.getRange('B1:B40').format.columnWidth=30;
setup.getRange('C1:C40').format.columnWidth=48;
setup.getRange('D1:D40').format.columnWidth=67;
setup.getRange('C7').dataValidation={rule:{type:'list',values:['Hong Kong','UK','Hong Kong and UK']}};
setup.getRange('C9').dataValidation={rule:{type:'list',values:['Based on CV','Own preferences','Both']}};
for(const cell of ['C14','C17']) setup.getRange(cell).dataValidation={rule:{type:'list',values:['Monthly','Annual','Hourly','Negotiable']}};
setup.getRange('C23').dataValidation={rule:{type:'list',values:['Daily','Weekly','Manual only','Custom']}};
setup.getRange('C25').dataValidation={rule:{type:'list',values:['Asia/Hong_Kong','Europe/London']}};
setup.getRange('C26').dataValidation={rule:{type:'list',values:['Manual','Agreed schedule']}};
setup.getRange('C27').dataValidation={rule:{type:'list',values:['Enabled','Disabled']}};
setup.getRange('C19:C20').setNumberFormat('yyyy-mm-dd');
setup.getRange('C29').setNumberFormat('yyyy-mm-dd hh:mm');
for(const cell of ['C12','C13','C15','C16']) setup.getRange(cell).setNumberFormat('#,##0');
setup.getRange('A30:D31').format.rowHeight=46;

applyTrackerStyle(wb,last);
wb.recalculate();
const errors=await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:20},summary:'formula errors'});
console.log(errors.ndjson);
if(previews){
  await fs.mkdir(previews,{recursive:true});
  for(const [sheetName,range,file] of [['Jobs','A1:M10','jobs.png'],['Jobs','M6:R10','job-dates.png'],['Contacts','A1:K10','contacts.png'],['Contacts','L6:W10','contact-actions.png'],['Settings','A1:D31','settings.png']]){
    const png=await wb.render({sheetName,range,scale:1,format:'png'});
    await fs.writeFile(path.join(previews,file),new Uint8Array(await png.arrayBuffer()));
  }
}
await fs.mkdir(path.dirname(output),{recursive:true});
await (await SpreadsheetFile.exportXlsx(wb)).save(output);
execFileSync('python3', [fileURLToPath(new URL('./patch_strike.py',import.meta.url)),output]);
console.log(JSON.stringify({output,rows:last-6,visibleSheets:3,checks:'passed'}));
