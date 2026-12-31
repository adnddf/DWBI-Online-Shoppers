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
st.markdown("""<style>.block-container{padding-top:4rem;max-width:1470px}
h1,h2,h3{letter-spacing:-.03em}.tile{border:1px solid #d9e2e8;border-radius:14px;padding:13px;min-height:155px;background:white;color:#15334d}
.tile b{font-size:27px;display:block;margin:5px 0}.tag{font-size:13px;font-weight:650}
.tile small{color:#48627b}</style>""",unsafe_allow_html=True)
st.caption("ONLINE SHOPPERS   /   PERSPEKTIF PELANGGAN")
st.title("Konversi dan perilaku pengunjung")
st.write(f"**{fmt(s.revenue_flag.sum(),0)} sesi pembelian dari {fmt(len(s),0)} sesi**  ·  {k.met.sum()} dari 5 target simulasi tercapai")
names=['Konversi pembelian','Halaman produk / sesi','Kunjungan info','Bounce rate','Exit rate']
for col,(_,r),name in zip(st.columns(5),k.iterrows(),names):
    unit='%' if r.Unit=='Percent' else ''
    color,label=('#087462','Tercapai') if r.met else ('#ad4022','Belum tercapai')
    op='≥' if r.Operator=='>=' else '≤'
    col.markdown(f'<div class="tile">{name}<b>{fmt(r.actual)}{unit}</b><small>Target {op} {fmt(r.Target_Value)}{unit}</small><br><span class="tag" style="color:{color}">{r.KPI_ID} · {label}</span></div>',unsafe_allow_html=True)
st.caption('Seluruh sesi hasil ETL  ·  Kunjungan info dihitung dari sesi yang membuka sedikitnya satu halaman informasi.')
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
    st.altair_chart((chart.mark_bar(color='#167786',size=16,cornerRadiusEnd=4)+chart.mark_text(align='left',dx=6).encode(text='Hasil:N')).properties(height=240 if mode=='Bulan' else 120).configure_view(stroke=None),use_container_width=True)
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
