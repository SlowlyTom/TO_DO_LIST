import json,statistics as st,copy
from openpyxl import load_workbook
from openpyxl.styles import Font,PatternFill,Alignment
D=json.load(open('calc.json')); R=D['rows']; N=json.load(open('nov.json')); npx=json.load(open('nov_px.json')); P=json.load(open('prices.json'))
SECT=['전기·전자','통신','에너지','바이오·제약']
def elig(r): return r['ebit']>0 and r['roc'] is not None
def ranks(rows):
    out={}
    for s in SECT:
        L=[r for r in rows if r['sector']==s and elig(r)]
        eyk=lambda r:-(r['ey'] if r['ev']>0 else 99)
        e={r['code']:i for i,r in enumerate(sorted(L,key=eyk),1)}
        o={r['code']:i for i,r in enumerate(sorted(L,key=lambda r:-r['roc']),1)}
        t={r['code']:i for i,r in enumerate(sorted(L,key=lambda r:(e[r['code']]+o[r['code']],e[r['code']])),1)}
        out[s]=dict(ey=e,roc=o,tot=t,n=len(L))
    return out
def at_px(r,px_ratio):
    r=dict(r); m=r['mcap']*px_ratio; r['mcap']=m; r['ev']=m+r['debt']-r['cash']
    r['ey']=r['ebit']/r['ev'] if r['ev']>0 else None; return r
# 12월 재무 + 11/13 주가 (주가효과 분리용)
Rn=[]
for r in R:
    q=npx.get(r['code']); Rn.append(at_px(r,q/r['close']) if q else r)
RD=ranks(R); RF=ranks(Rn)
name={r['code']:r['name'] for r in R}; byc={r['code']:r for r in R}
code_of={v['name']:k for k,v in P.items()}
TB={'1_이익수익률':'ey','2_자본수익률':'roc','3_총합점(마법공식)':'tot'}
summ=[];detail=[]
for t,key in TB.items():
    for s in SECT:
        nov=[x['종목명'] for x in N[t][s]]; novrk={x['종목명']:x['순위'] for x in N[t][s]}
        dec=sorted(RD[s][key].items(),key=lambda kv:kv[1])[:30]; dec=[name[c] for c,_ in dec]
        fin=sorted(RF[s][key].items(),key=lambda kv:kv[1])[:30]; fin=[name[c] for c,_ in fin]
        inn=[x for x in dec if x not in nov]; out=[x for x in nov if x not in dec]
        summ.append([t[2:],s,len(nov),len(dec),len(inn),len(out),len(set(fin)^set(nov))//2,len(set(dec)^set(fin))//2,', '.join(inn),', '.join(out)])
        if key=='tot':
            for nm in dict.fromkeys(nov+dec):
                c=code_of.get(nm); r=byc.get(c)
                nr=next((x for x in N[t][s] if x['종목명']==nm),None)
                px=(r['close']/npx[c]-1) if r and npx.get(c) else None
                detail.append([s,nm,novrk.get(nm),RD[s]['tot'].get(c) if r else None,RF[s]['tot'].get(c) if r else None,
                    px,nr['재무기준'] if nr else '',(r['base']+('' if r['fs']=='CFS' else '(별도)')) if r else '제외',
                    nr['TTM영업이익(억)'] if nr else None, round(r['ebit']/1e8) if r else None,
                    nr['이익수익률'] if nr else None, ('EV≤0' if r['ev']<=0 else r['ey']) if r else None,
                    nr['자본수익률'] if nr else None, r['roc'] if r else None])
# 넷넷
nn=[]
for s in SECT:
    nov={x['종목명']:x for x in N['4_넷넷주'][s]}
    dec={r['name']:r for r in R if r['sector']==s and r['ncav']>r['mcap']}
    for nm in dict.fromkeys(list(nov)+list(dec)):
        a=nov.get(nm); b=dec.get(nm); c=code_of.get(nm); px=(P[c]['close']/npx[c]-1) if c and npx.get(c) else None
        st_='유지' if a and b else ('신규' if b else '이탈')
        nn.append([s,nm,st_,a['NCAV/시총'] if a else None,(b['ncav']/b['mcap']) if b else (byc[c]['ncav']/byc[c]['mcap'] if c in byc else None),px,
                   a['재무기준'] if a else '',(byc[c]['base'] if c in byc else '')])
# 섹터 주가 변화
sec_px=[]
for s in SECT:
    ch=[r['close']/npx[r['code']]-1 for r in R if r['sector']==s and npx.get(r['code'])]
    mc0=sum(r['mcap']*npx[r['code']]/r['close'] for r in R if r['sector']==s and npx.get(r['code'])); mc1=sum(r['mcap'] for r in R if r['sector']==s and npx.get(r['code']))
    sec_px.append([s,len(ch),st.median(ch),mc1/mc0-1,sum(x>0 for x in ch)/len(ch)])
import collections
base=collections.Counter(r['base'] for r in R)
json.dump(dict(summ=summ,detail=detail,nn=nn,sec_px=sec_px,base=base,ndec=len(R)),open('compare.json','w'),ensure_ascii=False)
# 엑셀 시트 추가
wb=load_workbook('마법공식_4개섹터_20261222.xlsx')
HF=PatternFill('solid',fgColor='1F3864'); HFont=Font(bold=True,color='FFFFFF'); TF=Font(bold=True,size=13,color='1F3864')
def add(title,note,blocks):
    ws=wb.create_sheet(title,0 if title.startswith('0') else None); ws.append([title]); ws['A1'].font=TF; ws.append([note]); ws['A2'].font=Font(italic=True,size=9,color='595959')
    for sub,hdr,rows,fmt in blocks:
        ws.append([]); ws.append(['■ '+sub]); ws.cell(ws.max_row,1).font=Font(bold=True,size=12,color='1F3864')
        ws.append(hdr)
        for i in range(1,len(hdr)+1): x=ws.cell(ws.max_row,i); x.fill=HF; x.font=HFont; x.alignment=Alignment(wrap_text=True,horizontal='center')
        for r in rows:
            ws.append(r)
            for i,f in fmt.items(): ws.cell(ws.max_row,i).number_format=f
    for col,w in zip('ABCDEFGHIJKLMN',[12,18,10,10,10,10,12,12,12,12,12,12,12,12]): ws.column_dimensions[col].width=w
    return ws
ws=add('0_11월대비 변화','비교: 2026-11-13 종가·당시 재무 vs 2026-12-22 종가·최신 재무(3Q 반영). "재무효과"=12월 재무를 11/13 주가로 계산했을 때 바뀐 종목 수, "주가효과"=그 상태에서 주가만 12/22로 바꿨을 때 바뀐 종목 수.',[
 ('섹터별 주가 변화 (11/13→12/22)',['섹터','종목수','중앙값 등락','시총가중 등락','상승비율'],sec_px,{3:'0.0%',4:'0.0%',5:'0%'}),
 ('상위 30 구성 변화',['표','섹터','11월 수','12월 수','신규','이탈','재무효과','주가효과','신규 종목','이탈 종목'],summ,{}),
 ('총합점 상위 종목 순위 변화 (11월 또는 12월 상위 30)',['섹터','종목','11월 순위','12월 순위','12월재무·11월주가 순위','주가등락','11월 재무기준','12월 재무기준','11월 TTM영업이익(억)','12월 TTM영업이익(억)','11월 이익수익률','12월 이익수익률','11월 자본수익률','12월 자본수익률'],detail,{6:'0.0%',11:'0.0%',12:'0.0%',13:'0.0%',14:'0.0%'}),
 ('넷넷주 변화',['섹터','종목','상태','11월 NCAV/시총','12월 NCAV/시총','주가등락','11월 재무기준','12월 재무기준'],nn,{4:'0.00',5:'0.00',6:'0.0%'})])
ws.column_dimensions['I'].width=40; ws.column_dimensions['J'].width=40
wb.save('마법공식_4개섹터_20261222.xlsx'); print('ok')
