from pathlib import Path
import pandas as pd
import streamlit as st
import altair as alt
st.set_page_config(page_title="Konversi • Online Shoppers",layout="wide")
base=Path(__file__).parent
@st.cache_data
def load():
    return [pd.read_csv(base/x) for x in ('sesi.csv','kpi.csv','uji.csv')]
s,k,u=load()
def fmt(x,n=2):
    return f'{x:,.{n}f}'.translate(str.maketrans('.,',',.'))
def pct(x):return fmt(x*100)+'%'
from html import escape

st.markdown("""<style>
.block-container{padding-top:4rem;max-width:1470px}
.hero{background:linear-gradient(110deg,#102a43 35%,#10576a);padding:22px 26px;border-radius:16px;color:white}
.hero .eyebrow{letter-spacing:.13em;font-size:12px;color:#99f6e4;font-weight:700}
.hero h1{color:white;font-size:clamp(24px,3vw,36px);padding:8px 0;letter-spacing:-.03em}
.hero .summary{color:#e0f2fe;font-size:15px}
.kpis{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:12px}
.tile{display:grid;grid-row:span 6;grid-template-rows:subgrid;background:var(--tint);border-top:4px solid var(--ink);padding:15px;border-radius:14px;color:#102a43;row-gap:6px;box-shadow:0 3px 9px #102a430c}
.tile strong{line-height:1.3;font-size:16px}
.tile em,.tile small{font-size:13px;color:#42556c;line-height:1.35}
.tile b{font-size:29px;letter-spacing:-.03em}
.tile .code{color:var(--ink);font-size:12px;font-weight:750;letter-spacing:.08em}
.tile .tag{justify-self:start;font-size:12px;font-weight:700;padding:4px 10px;border-radius:20px}
.tile .yes{color:#065f46;background:#bef3db}
.tile .no{color:#991b1b;background:#ffe0df}
[data-testid="stMetric"]{background:#e6f3ff;color:#103b61;padding:14px 18px;border-radius:14px;border-left:4px solid #2563eb}
[data-testid="stMetric"] *{color:#103b61}
@media(max-width:1100px){.kpis{grid-template-columns:repeat(3,1fr)}}
@media(max-width:760px){.kpis{grid-template-columns:repeat(2,1fr)}}
@media(max-width:440px){.kpis{grid-template-columns:1fr}}
</style>""",unsafe_allow_html=True)
st.markdown(f"""<div class="hero"><div class="eyebrow">ONLINE SHOPPERS &nbsp; / &nbsp; PERSPEKTIF PELANGGAN</div>
<h1>Konversi dan perilaku pengunjung</h1>
<div class="summary"><strong>{fmt(s.revenue_flag.sum(),0)} sesi pembelian dari {fmt(len(s),0)} sesi</strong> · {k.met.sum()} dari {len(k)} target simulasi tercapai</div></div>""",unsafe_allow_html=True)

styles={
    'KPI-01':('Tingkat Konversi Pembelian','#e5efff','#1d4ed8'),
    'KPI-02':('Rata-rata Halaman Produk per Sesi','#e1f8ef','#047857'),
    'KPI-03':('Tingkat Kunjungan Halaman Informasi','#f0eaff','#6d28d9'),
    'KPI-04':('Rata-rata Tingkat Pentalan','#fff0df','#a44308'),
    'KPI-05':('Rata-rata Tingkat Keluar','#ddf7fb','#0e657c'),
}
names=[v[0] for v in styles.values()]
cards=[]
for r in k.sort_values('KPI_ID').itertuples():
    name,tint,ink=styles[r.KPI_ID]
    unit='%' if r.Unit=='Percent' else ''
    status,label=('yes','Tercapai') if r.met else ('no','Belum tercapai')
    op='≥' if r.Operator=='>=' else '≤'
    cards.append(f'<div class="tile" style="--tint:{tint};--ink:{ink}">'
                 f'<span class="code">{r.KPI_ID}</span><strong>{name}</strong>'
                 f'<em lang="en">{escape(r.KPI_Name)}</em><b>{fmt(r.actual)}{unit}</b>'
                 f'<small>Target {op} {fmt(r.Target_Value)}{unit}</small>'
                 f'<span class="tag {status}">{label}</span></div>')
st.markdown('<div class="kpis">'+''.join(cards)+'</div>',unsafe_allow_html=True)
st.caption('Seluruh sesi hasil ETL  ·  KPI-03 mengukur persentase sesi yang membuka setidaknya satu halaman informasi.')
left,right=st.columns([1.2,1],gap='large')
with left:
    st.subheader('Bandingkan per segmen')
    label=st.selectbox('Indikator',names)
    idx=names.index(label)
    mode=st.radio('Kelompok',['Pengunjung','Jenis hari','Bulan'],horizontal=True,label_visibility='collapsed')
    seg={'Pengunjung':s.visitor_type.replace({'New_Visitor':'Baru','Returning_Visitor':'Kembali','Other':'Lainnya'}),'Jenis hari':s.weekend_flag.map({0:'Hari kerja',1:'Akhir pekan'}),'Bulan':s.month_number.map(dict(enumerate('Jan Feb Mar Apr Mei Jun Jul Agu Sep Okt Nov Des'.split(),1)))}[mode]
    val=[s.revenue_flag,s.product_related_pages,s.informational_pages.gt(0),s.bounce_rate,s.exit_rate][idx]
    g=s.assign(Segmen=seg,Nilai=val).sort_values('month_number').groupby('Segmen',sort=False).agg(Sesi=('sesi_key','size'),Nilai=('Nilai','mean')).reset_index()
    if idx!=1:g.Nilai*=100
    if mode!='Bulan':g=g.sort_values('Nilai',ascending=False)
    g['Hasil']=g.Nilai.map(lambda x:fmt(x)+('%' if idx!=1 else ''))
    g['Jumlah sesi']=g.Sesi.map(lambda x:fmt(x,0))
    chart=alt.Chart(g).encode(y=alt.Y('Segmen:N',sort=g.Segmen.tolist(),title=None),x=alt.X('Nilai:Q',axis=None,scale=alt.Scale(domain=[0,g.Nilai.max()*1.3])),tooltip=['Segmen','Jumlah sesi','Hasil'])
    st.altair_chart((chart.mark_bar(color='#147c83' if idx else '#2563eb',size=16,cornerRadiusEnd=4)+chart.mark_text(align='left',dx=6).encode(text='Hasil:N')).properties(height=240 if mode=='Bulan' else 120).configure_view(stroke=None),use_container_width=True)
    best=g.loc[g.Nilai.idxmax() if idx<3 else g.Nilai.idxmin()]
    st.caption(f"Nilai {'tertinggi' if idx<3 else 'terendah'} pada kelompok {best.Segmen} ({best['Jumlah sesi']} sesi). "+{'Pengunjung':'Kelompok Lainnya hanya mencakup 85 sesi.','Bulan':'Januari dan April tidak tersedia.','Jenis hari':'Perbedaan ini belum membuktikan pengaruh hari kunjungan.'}[mode])
    with st.expander('Rincian segmen dan usulan tindakan'):
        st.dataframe(g[['Segmen','Jumlah sesi','Hasil']],hide_index=True)
        st.write(['Uji akses cepat ke produk yang pernah dilihat pengunjung lama.','Periksa apakah banyaknya halaman yang dibuka menandakan kesulitan menemukan produk.','Uji penempatan tautan informasi produk yang lebih mudah ditemukan.','Pantau kesesuaian halaman pertama dengan sumber kunjungan.','Telusuri halaman terakhir sebelum sesi berakhir untuk mencari hambatan.'][idx])
with right:
    st.subheader('Prioritas sejak awal sesi')
    st.caption('KLASIFIKASI  /  KPI-01  ·  Sampel uji historis')
    a=u[u.pred==1];n=len(a);tp=int(a.revenue_flag.sum());pos=int(u.revenue_flag.sum())
    st.metric('Proporsi sesi yang diprediksi membeli',pct(n/len(u)),f'{n} dari {fmt(len(u),0)} sesi uji',delta_color='off')
    st.write(f'Dari **{n} sesi prioritas**, {tp} menghasilkan pembelian ({pct(tp/n)}). Sebagai pembanding, konversi seluruh data uji sebesar {pct(pos/len(u))}.')
    st.info(f'**Usulan untuk tim pemasaran**  ·  Uji rekomendasi produk pada sebagian sesi prioritas dan bandingkan dengan kelompok kontrol acak. Hindari diskon otomatis karena {n-tp} sesi prioritas tidak membeli.')
    with st.expander('Evaluasi dan batas penggunaan'):
        tn=len(u)-n-pos+tp
        st.write(f'Decision Tree · ambang {fmt(u.threshold.iloc[0])} · validasi silang 5 bagian pada data latih. Horizon hingga akhir sesi yang sama.')
        st.write(f'Akurasi {pct((tn+tp)/len(u))} · Presisi {pct(tp/n)} · Recall {pct(tp/pos)} · F1 {pct(2*tp/(n+pos))}')
        st.write(f'TN {tn} · FP {n-tp} · FN {pos-tp} · TP {tp}')
        st.caption('Uji acak pada data historis. Hasil belum diuji pada periode baru. Skor tidak menjamin transaksi atau dampak promosi.')
        st.download_button('Unduh hasil uji',u.to_csv(index=False),'uji.csv','text/csv')
st.divider()
st.caption('Sumber • UCI Online Shoppers Purchasing Intention melalui ETL kelompok DWBI  |  Target simulasi dari kpi_targets.csv')
