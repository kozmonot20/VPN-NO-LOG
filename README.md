# 🛡️ VPN-NO-LOG — AES-256 Şifreli Hafif Tünel ve Proxy Sistemi

**VPN-NO-LOG**, istemci ile uzak sunucu arasındaki internet trafiğini **AES-256-CBC** ile uçtan uca şifreleyen, hiçbir bağlantı veya trafik kaydı (**No-Log**) tutmayan, Python tabanlı hafif bir tünel ve yerel proxy uygulamasıdır.

Standart HTTP `CONNECT` tünelleme mantığını özel bir paket çerçeveleme (framing) ve dinamik IV şifreleme katmanıyla birleştirerek, sansürsüz ve güvenli bir bağlantı altyapısı sunar.

---

## ✨ Öne Çıkan Özellikler

* **🔐 AES-256-CBC & Dinamik IV:** Her veri paketi için rastgele üretilen 16-byte IV (Initialization Vector) ve SHA-256 türetilmiş 256-bit anahtar ile güçlü şifreleme sağlar.
* **🚫 Sıfır Kayıt (No-Log) Mimarisi:** Sunucu veya istemci tarafında IP adresleri, ziyaret edilen siteler veya trafik geçmişi diske kaydedilmez ve konsola yazdırılmaz.
* **📦 Akıllı Paket Çerçeveleme (Framing):** TCP akışlarında büyük dosya veya video transferi sırasında yaşanan paket birleşmesi ve kopma sorunlarını önlemek için 4-byte uzunluk başlığı (`struct`) kullanır.
* **⚡ Hafif ve Bağımsız Yapı:** `server.py` (sunucu) ve `client.py` (istemci) olarak iki ayrı modülden oluşur; ek veritabanı veya karmaşık yapılandırma gerektirmez.

---

## 📂 Proje Yapısı

```text
VPN-NO-LOG/
├── server.py           # Uzak sunucuda (VPS) çalışacak şifreli tünel sunucusu
├── client.py           # Kullanıcı bilgisayarında çalışacak yerel proxy istemcisi
├── requirements.txt    # Gerekli Python kütüphanesi (pycryptodome)
└── LICENSE             # GNU GPL-3.0 Lisans dosyası
```

---

## 🚀 Kurulum ve Kullanım

Hem sunucu hem de istemci bilgisayarda Python 3.8+ yüklü olmalıdır.

### 1. Depoyu İndirin ve Bağımlılığı Kurun
```bash
git clone https://github.com
cd VPN-NO-LOG
pip install -r requirements.txt
```

### 2. Gizli Parolayı Ayarlayın (Önemli)
Sunucu ve istemcinin birbirini tanıması için aynı parolayı kullanması gerekir. Başlatmadan önce ortam değişkeni olarak kendi gizli parolanızı belirleyin:

**Linux / macOS:**
```bash
export VPN_SECRET="Cok_Gizli_Ve_Guclu_Parolaniz_2026"
```

**Windows (CMD):**
```cmd
set VPN_SECRET=Cok_Gizli_Ve_Guclu_Parolaniz_2026
```

### 3. Sunucuyu Başlatın (VPS Tarafı)
Uzak sunucunuzda `8585` portunun güvenlik duvarından (Firewall) açık olduğundan emin olun ve sunucuyu başlatın:
```bash
python server.py
```

### 4. İstemciyi Başlatın (Kendi Bilgisayarınız)
Sunucu IP adresinizi belirterek istemciyi çalıştırın:
```bash
python client.py <SUNUCU_IP_ADRESI> 8585
```

### 5. Tarayıcı / Sistem Proxy Ayarı
İstemci çalıştıktan sonra tarayıcınızın veya işletim sisteminizin **HTTP/HTTPS Proxy** ayarını şu şekilde güncelleyin:
* **Sunucu / Host:** `127.0.0.1`
* **Port:** `9090`

---

## ⚠️ Güvenlik Notu

* Varsayılan `VPN_SECRET` parolasını canlı sunucularda kesinlikle değiştirmeden kullanmayın.
* Bu yazılım eğitim ve kişisel gizlilik amaçlı geliştirilmiştir; yalnızca yasal sınırlar içerisinde kullanın.

---

## 📄 Lisans

Bu proje **GNU General Public License v3.0 (GPL-3.0)** ile lisanslanmıştır. Detaylar için `LICENSE` dosyasına göz atabilirsiniz.


