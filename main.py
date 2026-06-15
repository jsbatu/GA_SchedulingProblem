import pandas as pd
import streamlit as st
import random
import copy

# ==========================================
# STREAMLIT SAYFA AYARLARI VE BAŞLIK
# ==========================================
st.set_page_config(page_title="Nurse Scheduling GA", layout="wide")
st.title("👨‍⚕️ Sağlık Personeli Nöbet Çizelgeleme Otomasyonu")
st.subheader("Genetik Algoritma ile Akıllı Çizelgeleme Sistemi")

# ==========================================
# 1. VERİ HAZIRLIĞI VE AYARLAR
# ==========================================
st.sidebar.header("📊 Veri Kaynağı Seçimi")
uploaded_file = st.sidebar.file_uploader("Personel Listesi Yükle (CSV)", type=["csv"])

if uploaded_file is not None:
    df = pd.read_csv(uploaded_file)
    st.sidebar.success("Yeni veri seti başarıyla yüklendi!")
else:
    # Eğer dosya yüklenmediyse yereldeki hazır dosyayı okur
    try:
        df = pd.read_csv('staff_scheduling_dataset.csv')
        st.sidebar.info("Mevcut (test) 'staff_scheduling_dataset.csv' dosyası kullanılıyor.")
    except FileNotFoundError:
        st.error("Hata: 'staff_scheduling_dataset.csv' dosyası bulunamadı. Lütfen sol taraftan bir CSV dosyası yükleyin.")
        st.stop()

# === DİNAMİK DEPARTMAN SEÇİMİ ===
# Veri setindeki tüm benzersiz departmanları otomatik olarak çekiyoruz
mevcut_departmanlar = df['Department'].unique().tolist()

st.sidebar.header("🏢 Departman Seçimi")
secilen_departman = st.sidebar.selectbox(
    "Çizelgelenecek Departmanı Seçiniz:",
    options=mevcut_departmanlar,
    index=mevcut_departmanlar.index('ER') if 'ER' in mevcut_departmanlar else 0 # Varsa varsayılan ER açılır
)

# Seçilen departmandaki toplam uygun personel havuzunu oluşturalım
departman_havuzu = df[df['Department'] == secilen_departman].reset_index(drop=True)
max_personel = len(departman_havuzu)

st.sidebar.header("👥 Ölçeklendirilebilir Ayarlar")
# Arayüzden dinamik personel sayısı seçimi (Maksimum sınır seçilen departmanın toplam kişi sayısı olur)
secilen_personel_sayisi = st.sidebar.slider(
    f"Çizelgelenecek Personel Sayısı ({secilen_departman})", 
    min_value=5, 
    max_value=int(max_personel), 
    value=min(12, int(max_personel)), # Departmanda 12'den az kişi varsa otomatik maksimuma eşitler
    step=1
)

# Seçilen sayıya göre dinamik olarak personelleri filtreliyoruz
personel_listesi = departman_havuzu.head(secilen_personel_sayisi).reset_index(drop=True)

# Veri Önizlemesini Arayüzde Gösterelim
with st.expander(f"📋 Seçilen Personel Veri Seti Önizlemesi ({secilen_personel_sayisi} Personel - {secilen_departman})"):
    st.dataframe(personel_listesi)

NUM_STAFF = len(personel_listesi)  # Personel sayısı (Artık tamamen dinamik)
NUM_DAYS = 30                      # 30 günlük çizelge
POP_SIZE = 60                      # Popülasyondaki çizelge sayısı
GENERATIONS = 150                  # Algoritmanın kaç nesil döneceği
MUTATION_RATE = 0.05               # Rastgele mutasyon olasılığı

# ==========================================
# 2. UYGUNLUK FONKSİYONU (FITNESS & CEZA HESABI)
# ==========================================
def fitness_hesapla(kromozom):
    ceza = 0
    
    # --- SERT KISIT 1: Aylık Çalışma Gün Hedefi ---
    for i in range(NUM_STAFF):
        hedef_gun = personel_listesi.loc[i, 'Workdays per Month']
        fiili_gun = sum(kromozom[i])
        ceza += abs(fiili_gun - hedef_gun) * 100  # İhlal başına büyük ceza (Ağırlık: 100)

    # --- SERT KISIT 2: Günlük Minimum Personel Sayısı ---
    for gun in range(NUM_DAYS):
        o_gunku_kadro = sum(kromozom[i][gun] for i in range(NUM_STAFF))
        if o_gunku_kadro < 3:
            ceza += (3 - o_gunku_kadro) * 150  # Yetersiz personel cezası (Ağırlık: 150)
        elif o_gunku_kadro > 5:
            ceza += (o_gunku_kadro - 5) * 30   # Aşırı yığılma cezası (Ağırlık: 30)

    # --- ESNEK KISIT 1: Deneyim (Tecrübe) Dengesi ---
    for gun in range(NUM_DAYS):
        toplam_tecrube = 0
        nobetci_sayisi = 0
        for i in range(NUM_STAFF):
            if kromozom[i][gun] == 1:
                toplam_tecrube += personel_listesi.loc[i, 'Years of Experience']
                nobetci_sayisi += 1
        
        if nobetci_sayisi > 0:
            ort_tecrube = toplam_tecrube / nobetci_sayisi
            if (5 - ort_tecrube) > 0:
                ceza += (5 - ort_tecrube) * 20  # Hafif ceza (Ağıwliki 20)
                
    return ceza

# ==========================================
# 3. GENETİK ALGORİTMA OPERATÖRLERİ
# ==========================================
def rastgele_kromozom_uret():
    return [[random.choice([0, 1]) for _ in range(NUM_DAYS)] for _ in range(NUM_STAFF)]

def caprazlama(ebeveyn1, ebeveyn2):
    kesim_noktasi = random.randint(1, NUM_STAFF - 1)
    cocuk1 = ebeveyn1[:kesim_noktasi] + ebeveyn2[kesim_noktasi:]
    cocuk2 = ebeveyn2[:kesim_noktasi] + ebeveyn1[kesim_noktasi:]
    return cocuk1, cocuk2

def mutasyon(kromozom):
    for i in range(NUM_STAFF):
        for j in range(NUM_DAYS):
            if random.random() < MUTATION_RATE:
                kromozom[i][j] = 1 - kromozom[i][j]
    return kromozom

def turnuva_secimi(populasyon, turnuva_boyutu=3):
    en_iyi = random.choice(populasyon)
    for _ in range(turnuva_boyutu - 1):
        aday = random.choice(populasyon)
        if fitness_hesapla(aday) < fitness_hesapla(en_iyi):
            en_iyi = aday
    return copy.deepcopy(en_iyi)

# ==========================================
# 4. EVRİM DÖNGÜSÜ VE WEB TETİKLEME BUTTONU
# ==========================================
st.sidebar.header("🚀 Algoritma Kontrolü")
if st.sidebar.button("Genetik Algoritmayı Çalıştır"):
    
    st.info(f"Genetik Algoritma {secilen_departman} departmanı ve {NUM_STAFF} personel için evrimsel süreci başlattı. Lütfen bekleyiniz...")
    
    # Canlı log takibi için bir alan oluşturuyoruz
    log_alani = st.empty()
    log_icerik = f"{secilen_departman} Departmanı İçin Genetik Algoritmaya Başlanıyor...\n\n"
    
    # İlk popülasyonu oluştur
    populasyon = [rastgele_kromozom_uret() for _ in range(POP_SIZE)]

    for nesil in range(GENERATIONS):
        populasyon = sorted(populasyon, key=fitness_hesapla)
        en_iyi_ceza = fitness_hesapla(populasyon[0])
        
        if nesil % 20 == 0 or en_iyi_ceza == 0:
            log_icerik += f"Nesil {nesil} -> En İyi Çizelge Ceza Puanı: {en_iyi_ceza}\n"
            log_alani.code(log_icerik) # Canlı olarak web ekranına yazdırır
        
        if en_iyi_ceza == 0:
            log_icerik += "\nMükemmel Çizelge Bulundu (Sıfır Ceza)!\n"
            log_alani.code(log_icerik)
            break
            
        yeni_nesil = [copy.deepcopy(populasyon[0]), copy.deepcopy(populasyon[1])]
        
        while len(yeni_nesil) < POP_SIZE:
            eb1 = turnuva_secimi(populasyon)
            eb2 = turnuva_secimi(populasyon)
            
            c1, c2 = caprazlama(eb1, eb2)
            c1 = mutasyon(c1)
            c2 = mutasyon(c2)
            
            yeni_nesil.extend([c1, c2])
            
        populasyon = yeni_nesil

    # ==========================================
    # 5. EN İYİ SONUCU GÖRSELLEŞTİRME VE ÇIKTI
    # ==========================================
    en_iyi_cizelge = sorted(populasyon, key=fitness_hesapla)[0]
    st.success(f"{secilen_departman} Departmanı Optimizasyonu Başarıyla Tamamlandı!")

    st.markdown(f"### 🗓️ OPTİMİZE EDİLMİŞ 30 GÜNLÜK NÖBET ÇİZELGESİ ({secilen_departman})")
    
    # Orijinal Terminal Biçimindeki Görünümü (X ve . şeklinde) Web'e Aktarma
    terminal_metni = ""
    gun_basliklari = "".join([f"G{d+1:<3}" for d in range(NUM_DAYS)])
    terminal_metni += f"{'Personel ID':<13} | {gun_basliklari} | Toplam Nöbet / Hedef\n"
    terminal_metni += "-" * (16 + NUM_DAYS * 4 + 20) + "\n"

    for i in range(NUM_STAFF):
        p_id = personel_listesi.loc[i, 'Staff ID']
        hedef = personel_listesi.loc[i, 'Workdays per Month']
        fiili = sum(en_iyi_cizelge[i])
        satir_gorunumu = "".join([f"{'X' if en_iyi_cizelge[i][d] == 1 else '.':<4}" for d in range(NUM_DAYS)])
        terminal_metni += f"{p_id:<13} | {satir_gorunumu} | {fiili} / {hedef}\n"

    # Terminal çıktısını blok kod olarak şık bir kutuda gösterelim
    st.code(terminal_metni)

    # === NİHAİ CEZA PUANI ===
    final_ceza = fitness_hesapla(en_iyi_cizelge)
    st.metric(label="🎯 Nihai Çizelgenin Toplam Ceza Puanı", value=int(final_ceza))
    
    # Ekstra Profesyonellik: Çıktıyı dinamik, renkli bir Web Tablosu olarak da sunalım
    with st.expander("📊 İnteraktif Matris Tablosu Olarak Görüntüle"):
        tablo_verisi = []
        for i in range(NUM_STAFF):
            satir = {"Personel ID": personel_listesi.loc[i, 'Staff ID'], "Departman": secilen_departman}
            for d in range(NUM_DAYS):
                satir[f"Gün {d+1}"] = "🟢 NÖBET" if en_iyi_cizelge[i][d] == 1 else "⚪ İZİN"
            satir["Fiili Nöbet"] = sum(en_iyi_cizelge[i])
            satir["Hedef Nöbet"] = personel_listesi.loc[i, 'Workdays per Month']
            tablo_verisi.append(satir)
        st.dataframe(pd.DataFrame(tablo_verisi), use_container_width=True)

else:
    st.warning("Çizelgeleme işlemini başlatmak için sol paneldeki 'Genetik Algoritmayı Çalıştır' butonuna basın.")

# ==========================================
# 6. PROJECT METADATA & CREDITS (ENGLISH)
# ==========================================
st.markdown("---")
st.markdown("""
<div style="background-color:#f1f3f6; padding:20px; border-radius:10px; border-left: 5px solid #1f77b4;">
    <h4 style="margin-top:0; color:#1f77b4;">GRADUATION PROJECT: NURSE SCHEDULING OPTIMIZATION</h4>
    <p><b>Algorithm:</b> Genetic Algorithm (GA)</p>
    <p><b>Developed by:</b></p>
    <ul>
        <li>Batuhan Taşkın</li>
        <li>Ali Okan Gözel</li>
    </ul>
    <p><i>Department of Management Information Systems</i></p>
    <p style="font-size:12px; color:grey;">All Rights Reserved © 2026</p>
</div>
""", unsafe_allow_html=True)