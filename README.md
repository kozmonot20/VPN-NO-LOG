# 🛡️ VPN-NO-LOG

**VPN-NO-LOG**, ağ filtrelerini ve derin paket incelemesini (DPI) aşmak üzere tasarlanmış, trafiği standart HTTPS / WebSocket (`wss://`) protokolü içerisine gizleyen, sıfır kayıt (No-Log) prensibine dayalı hafif ve güvenli bir tünelleme aracıdır.

---

## ✨ Öne Çıkan Özellikler

* **🕵️ HTTPS / WebSocket Kamuflajı:** Tüm tünel trafiği standart WebSocket (`wss://`) bağlantısı üzerinden taşınır. Sunucuya yapılan normal tarayıcı (`HTTP GET`) isteklerine ise sahte bir *"Servis Aktif - API Gateway çalışıyor."* yanıtı dönülerek aktif tespit mekanizmaları atlatılır.
* **🔐 Güçlü Uçtan Uca Şifreleme:** Her veri paketi için dinamik olarak üretilen 16 baytlık rastgele IV (`os.urandom(16)`) ve `SHA-256` ile türetilmiş anahtar kullanılarak **AES-256-CBC** standardında şifrelenir.
* **🚫 Sıfır Kayıt (No-Log):** Ne istemci ne de sunucu tarafında bağlantı geçmişi, IP adresi veya trafik logları diske kaydedilmez.
* **🔄 Otomatik GitHub Güncelleyici (`auto_update`):** İstemci her başlatıldığında GitHub reposunu kontrol eder ve yeni bir güncelleme varsa otomatik olarak `git pull` ile kendini günceller.
* **⚙️ Otomatik Windows Proxy Yönetimi:** `client.py` çalıştırıldığında Windows Sistem Proxy ayarlarını (`127.0.0.1:9090`) otomatik olarak yapılandırır; `Ctrl + C` ile kapatıldığında ise sistem ayarlarını temiz bir şekilde eski haline döndürür.
* **☁️ Bulut Uyumlu Mimari:** Kredi kartı doğrulaması istemeyen ücretsiz bulut platformlarında (örn. Railway) sorunsuz çalışacak şekilde optimize edilmiştir.

---

## 🏗️ Mimari Yapı

```text
[Tarayıcı / Uygulama] 
        │  (HTTP/HTTPS İstekleri -> 127.0.0.1:9090)
        ▼
[client.py (Yerel Proxy)] 
        │  1. Dinamik IV + AES-256-CBC Şifreleme
        │  2. WebSocket (wss://) Kapsülleme (proxy=None)
        ▼
[Bulut Sunucu / Railway (server.py)]
        ├── Normal HTTP İsteği ──► "API Gateway Çalışıyor" (Kamuflaj Sayfası)
        └── WebSocket Upgrade  ──► Şifre Çözme ──► Hedef Sunucu (İnternet)
```

---

## 📂 Proje Dosyaları

* `server.py`: Bulut sunucusu üzerinde çalışan, WebSocket tünelleme ve HTTP kamuflaj işlemlerini yöneten sunucu betiği.
* `client.py`: Kullanıcı bilgisayarında çalışan yerel proxy, şifreleme, otomatik güncelleme ve Windows kayıt defteri (`winreg`) yöneticisi.
* `requirements.txt`: Gerekli Python kütüphaneleri (`pycryptodome`, `websockets`).
* `Procfile`: Bulut dağıtımları için başlangıç yapılandırması (`web: python server.py`).

---

## 🚀 Kurulum ve Kullanım

### 1. Sunucu Kurulumu (Railway / Bulut)
1. Bu repoyu fork'layın veya kendi [Railway](https://railway.app) hesabınıza bağlayın.
2. Ortam değişkeni (Environment Variable) olarak güçlü bir şifreleme parolası tanımlayın (varsayılan anahtarı değiştirmeniz önerilir).
3. Railway, `Procfile` ve `requirements.txt` dosyalarını otomatik algılayarak sunucuyu canlıya alacaktır.

### 2. İstemci Kurulumu (Windows)
1. Repoyu bilgisayarınıza klonlayın:
   ```bash
   git clone https://github.com/kozmonot20/VPN-NO-LOG/
   cd VPN-NO-LOG
   ```
2. Gerekli bağımlılıkları yükleyin:
   ```bash
   pip install -r requirements.txt
   ```
3. `client.py` içerisindeki sunucu adresini kendi Railway alan adınız (`wss://uygulama-adiniz.up.railway.app`) ile güncelleyin.
4. İstemciyi başlatın:
   ```bash
   python client.py
   ```
   > **Not:** Program açıldığında sunucu bağlantısını otomatik test eder ve Windows proxy ayarını aktif eder. Kapatmak için terminalde `Ctrl + C` tuşlarına basmanız yeterlidir; proxy ayarlarınız otomatik olarak sıfırlanacaktır.

---

## ⚠️ Yasal Uyarı
Bu proje eğitim, ağ güvenliği araştırmaları ve gizlilik farkındalığı amacıyla geliştirilmiştir. Kullanımından doğabilecek tüm sorumluluk kullanıcıya aittir.
