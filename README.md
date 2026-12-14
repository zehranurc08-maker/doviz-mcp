# 💱 TCMB Döviz Kurları MCP Server

Claude gibi yapay zekâ asistanlarının **Türkiye Cumhuriyet Merkez Bankası (TCMB)** kur verilerine erişmesini sağlayan bir **MCP (Model Context Protocol) server**. Güncel kur sorgulama, geçmiş tarihli kur, kur değişimi analizi ve TL'ye çeviri olmak üzere dört araç sunar.

Yapay zekâ modelleri kendi başlarına canlı verilere ulaşamaz. Bu server sayesinde Claude, "Euro son 30 günde ne kadar değişti, 500 euro bugün kaç TL eder?" gibi bir soruyu parçalara ayırır, hangi araçları çağıracağına kendisi karar verir ve TCMB'nin resmi verileriyle cevap üretir.

![Demo](demo.png)

## Araçlar (Tools)

| Araç | Ne yapar? | Parametreler |
|---|---|---|
| `guncel_kur` | Bir dövizin bugünkü alış/satış kurunu getirir | `doviz` (varsayılan: USD) |
| `tarihteki_kur` | Geçmiş bir tarihteki kuru getirir | `doviz`, `tarih` (YYYY-AA-GG) |
| `kur_karsilastir` | Son X gündeki yüzdesel kur değişimini hesaplar | `doviz`, `gun` (varsayılan: 7) |
| `tl_cevir` | Verilen döviz miktarının TL karşılığını hesaplar | `miktar`, `doviz` |

`doviz` parametresi USD, EUR, GBP, CHF, JPY gibi TCMB'nin yayımladığı tüm 3 harfli döviz kodlarını kabul eder.

## Örnek Kullanım

**Soru:** "Euro son 30 günde ne kadar değişti? 500 euro bugün kaç TL eder?"

Claude bu soru için `kur_karsilastir` ve `tl_cevir` araçlarını kendisi seçip çağırır:

```
kur_karsilastir(doviz="EUR", gun=30)
→ EUR: 13.11.2026 tarihinde 55.6033 TL, 14.12.2026 tarihinde 55.1522 TL. Değişim: %-0.81

tl_cevir(miktar=500, doviz="EUR")
→ 500 EUR = 27576.10 TL (14.12.2026 TCMB satış kuru)
```

## Öne Çıkan Teknik Detaylar

- **Hafta sonu ve tatil kontrolü:** TCMB hafta sonu ve resmî tatillerde kur yayımlamaz, o günler için istek `404` döner. Server bu durumda otomatik olarak bir önceki iş gününe gider (en fazla 10 gün geriye). Örneğin 30 gün öncesi Cumartesi'ye denk gelirse Cuma günün kuru kullanılır.
- **Birim normalizasyonu:** TCMB bazı dövizleri (ör. Japon yeni) 100 birim üzerinden yayımlar. Server tüm kurları 1 birime çevirerek hesaplama hatalarını önler.
- **Anlaşılır hata mesajları:** Geçersiz bir döviz kodu girildiğinde geçerli kodların listesini döndürür. Böylece Claude kendi hatasını düzeltebilir.
- **Araç açıklamaları (docstring):** Claude hangi aracı ne zaman kullanacağını fonksiyon açıklamalarından öğrenir. Bu yüzden her araç, parametre biçimleriyle birlikte açıkça belgelenmiştir.

## Mimari

```
Kullanıcı ──► Claude Desktop ──(MCP / stdio)──► server.py ──HTTP──► TCMB XML
                                                    │
                                    today.xml  veya  YYYYMM/DDMMYYYY.xml
```

| Veri | TCMB adresi |
|---|---|
| Bugünün kurları | `https://www.tcmb.gov.tr/kurlar/today.xml` |
| Geçmiş bir günün kurları | `https://www.tcmb.gov.tr/kurlar/YYYYMM/DDMMYYYY.xml` |

## Kullanılan Teknolojiler

- **Python 3.12**
- **MCP Python SDK v2** (`MCPServer`)
- **httpx** (HTTP istekleri)
- **xml.etree.ElementTree** (XML ayrıştırma)
- **Claude Desktop** (MCP istemcisi)

## Kurulum

### 1. Projeyi indir ve bağımlılıkları yükle

```bash
git clone https://github.com/zehranurc08-maker/doviz-mcp.git
cd doviz-mcp
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Claude olmadan test et

```bash
python -c "import server; print(server.kur_karsilastir('EUR', 30))"
```

### 3. Claude Desktop'a bağla

`claude_desktop_config.json` dosyasına şu bölümü ekle (yolları kendi bilgisayarına göre düzenle):

```json
{
  "mcpServers": {
    "doviz": {
      "command": "C:\\Users\\KULLANICI\\doviz-mcp\\.venv\\Scripts\\python.exe",
      "args": ["C:\\Users\\KULLANICI\\doviz-mcp\\server.py"]
    }
  }
}
```

**Ayar dosyasının konumu (Windows):**
- Normal kurulum: `%APPDATA%\Claude\claude_desktop_config.json`
- Microsoft Store kurulumu: `%LOCALAPPDATA%\Claude-Data\<paket-adı>\claude_desktop_config.json`

> ⚠️ Claude Desktop ayar dosyasını yalnızca açılışta okur. Düzenlemeden önce uygulamayı sistem tepsisinden **Quit** ile tamamen kapat, sonra yeniden aç.

Bağlantı başarılıysa **+ → Plugins → Connectors** menüsünde `doviz` görünür.

## Geliştirme Sürecinde Karşılaşılan Sorunlar

| Sorun | Sebep | Çözüm |
|---|---|---|
| `No module named 'mcp.server.fastmcp'` riski | MCP SDK v2'de `FastMCP` sınıfının adı değişti | `from mcp.server import MCPServer` kullanıldı |
| Server Claude'da görünmüyordu | Microsoft Store sürümü ayarları `%APPDATA%` yerine farklı bir klasörde tutuyor | Gerçek ayar dosyası `dir /s` ile bulundu |
| Değişiklikler yansımıyordu | Uygulama X ile kapatılınca sistem tepsisinde çalışmaya devam ediyor | Uygulama tamamen kapatılıp yeniden açıldı |
| Hafta sonuna denk gelen tarihler `404` dönüyor | TCMB hafta sonu ve tatillerde kur dosyası yayımlamıyor | Önceki iş gününe otomatik geri gitme eklendi |

## Geliştirme Fikirleri

- Aynı gün içindeki tekrar eden isteklerde önbellek (cache) kullanarak yanıt süresini kısaltmak
- Altın fiyatlarını eklemek
- Dövizden dövize çeviri (ör. EUR → USD)
- Belirli bir dönem için kur grafiği üretmek

## Veri Kaynağı

Tüm kur verileri [TCMB Gösterge Niteliğindeki Döviz Kurları](https://www.tcmb.gov.tr/kurlar/today.xml) kaynağından alınmaktadır. Kurlar bilgi amaçlıdır. Bankalardaki alış/satış kurları farklılık gösterebilir.
