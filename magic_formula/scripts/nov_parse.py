import json,openpyxl,sys
wb=openpyxl.load_workbook(sys.argv[1],data_only=True); out={}
for ws in wb.worksheets:
    if ws.title.startswith('기준'): continue
    sec=None; hdr=None; out[ws.title]={}
    for row in ws.iter_rows(values_only=True):
        a=row[0]
        if isinstance(a,str) and a.startswith('■'): sec=a[2:].split('  (')[0]; out[ws.title][sec]=[]; hdr=None; continue
        if a=='순위': hdr=[h for h in row]; continue
        if hdr and sec and a is not None: out[ws.title][sec].append(dict(zip(hdr,row)))
json.dump(out,open('nov.json','w'),ensure_ascii=False,default=str)
print({k:{s:len(v) for s,v in d.items()} for k,d in out.items()})
