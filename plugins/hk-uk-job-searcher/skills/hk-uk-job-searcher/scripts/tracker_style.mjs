// Shared presentation policy for new templates and existing activity workbooks.
// Use with @oai/artifact-tool, then export and run patch_strike.py.
export function applyTrackerStyle(wb, last = 206) {
  const ink = '#273747';
  for (const [name, end] of [['Jobs','R'],['Contacts','W'],['Settings','D']]) {
    const sheet = wb.worksheets.getItem(name);
    const bottom = name === 'Settings' ? 40 : last;
    for (const table of sheet.tables.items) {
      table.style = 'TableStyleLight1';
      table.showBandedColumns = false;
    }
    sheet.getRange(`A1:${end}${bottom}`).format.fill = '#FFFFFF';
    sheet.getRange(`A6:${end}6`).format.font = {name:'Arial',size:11,bold:true,color:'#20354B'};
    sheet.getRange(`A6:${end}6`).format.borders = {bottom:{style:'thin',color:'#AAB5C0'}};
  }
  const jobs = wb.worksheets.getItem('Jobs');
  const body = jobs.getRange(`A7:R${last}`);
  body.conditionalFormats.clear();
  body.format.font = {name:'Arial',size:11,color:ink};
  body.conditionalFormats.addCustom('$K7="Decline"',{fill:'#E7E7E7',font:{color:'#898989'}});
  body.conditionalFormats.addCustom('AND($K7="Apply",$L7="Applied")',{font:{color:'#800020'}});
  jobs.getRange(`K7:K${last}`).dataValidation = {rule:{type:'list',values:['Defer','Apply','Decline']}};
  jobs.getRange(`L7:L${last}`).dataValidation = {rule:{type:'list',values:['Not applied','Awaiting approval','Preparing','Information required','User action required','Verification required','Applied','Closed']}};
  jobs.getRange(`G7:G${last}`).dataValidation = {rule:{type:'list',values:['in person','hybrid','remote','Not disclosed']}};
  const rows = jobs.getRange(`A7:R${last}`).values;
  rows.forEach((row,i) => {
    if (!row[0]) return;
    const r = i + 7;
    if (row[6] == null || String(row[6]).trim() === '') jobs.getRange(`G${r}`).values = [['Not disclosed']];
    if (row[12] == null || row[12] === '') jobs.getRange(`M${r}`).values = [['No deadline specified']];
    if (row[10] == null || ['', 'Undecided', '待选择'].includes(row[10])) jobs.getRange(`K${r}`).values = [['Defer']];
  });
  jobs.getRange('M1:M'+last).format.columnWidth = 24;
}
