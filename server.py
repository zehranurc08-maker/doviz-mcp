from datetime import date, datetime, timedelta
import xml.etree.ElementTree as ET

import httpx
from mcp.server import MCPServer

mcp = MCPServer("Doviz Kurlari")


def _xml_coz(icerik):
    """TCMB XML dosyasını okuyup kurları sözlük olarak döndürür."""
    kok = ET.fromstring(icerik)
    kurlar = {}
    for kur in kok.findall("Currency"):
        kod = kur.get("CurrencyCode")
        alis = kur.findtext("ForexBuying")
        satis = kur.findtext("ForexSelling")
        if alis and satis:
            birim = int(kur.findtext("Unit") or 1)  # JPY gibi 100 birimlik kurlar için
            kurlar[kod] = {
                "isim": kur.findtext("Isim"),
                "alis": float(alis) / birim,
                "satis": float(satis) / birim,
            }
    return kok.get("Tarih"), kurlar


def _kurlari_getir(tarih=None):
    """Bugünün ya da verilen tarihin kurlarını getirir.
    Hafta sonu veya tatilse bir önceki iş gününe gider."""
    if tarih is None:
        cevap = httpx.get("https://www.tcmb.gov.tr/kurlar/today.xml",
                          timeout=10, follow_redirects=True)
        cevap.raise_for_status()
        return _xml_coz(cevap.content)

    for _ in range(10):
        url = f"https://www.tcmb.gov.tr/kurlar/{tarih:%Y%m}/{tarih:%d%m%Y}.xml"
        cevap = httpx.get(url, timeout=10, follow_redirects=True)
        if cevap.status_code == 200:
            return _xml_coz(cevap.content)
        tarih -= timedelta(days=1)
    raise ValueError("Bu tarih için kur bulunamadı.")


def _bul(kurlar, doviz):
    kod = doviz.upper()
    if kod not in kurlar:
        raise ValueError(f"{kod} bulunamadı. Geçerli kodlar: {', '.join(kurlar)}")
    return kod, kurlar[kod]


@mcp.tool()
def guncel_kur(doviz: str = "USD") -> str:
    """Bir dövizin bugünkü TCMB alış ve satış kurunu TL olarak verir.
    doviz: USD, EUR, GBP, CHF, JPY gibi 3 harfli döviz kodu."""
    tarih, kurlar = _kurlari_getir()
    kod, k = _bul(kurlar, doviz)
    return f"{tarih} - {k['isim']} ({kod}): alış {k['alis']:.4f} TL, satış {k['satis']:.4f} TL"


@mcp.tool()
def tarihteki_kur(doviz: str, tarih: str) -> str:
    """Bir dövizin geçmiş bir tarihteki TCMB kurunu verir.
    tarih: YYYY-AA-GG biçiminde (örnek: 2026-12-01).
    Hafta sonu veya tatilse bir önceki iş gününün kuru verilir."""
    t = datetime.strptime(tarih, "%Y-%m-%d").date()
    bulunan_tarih, kurlar = _kurlari_getir(t)
    kod, k = _bul(kurlar, doviz)
    return f"{bulunan_tarih} - {k['isim']} ({kod}): alış {k['alis']:.4f} TL, satış {k['satis']:.4f} TL"


@mcp.tool()
def kur_karsilastir(doviz: str = "USD", gun: int = 7) -> str:
    """Bir dövizin son X günde yüzde kaç değiştiğini hesaplar (satış kuruna göre)."""
    bugun_tarih, bugun = _kurlari_getir()
    eski_tarih, eski = _kurlari_getir(date.today() - timedelta(days=gun))
    kod, yeni_k = _bul(bugun, doviz)
    _, eski_k = _bul(eski, doviz)
    degisim = (yeni_k["satis"] - eski_k["satis"]) / eski_k["satis"] * 100
    return (f"{kod}: {eski_tarih} tarihinde {eski_k['satis']:.4f} TL, "
            f"{bugun_tarih} tarihinde {yeni_k['satis']:.4f} TL. Değişim: %{degisim:+.2f}")


@mcp.tool()
def tl_cevir(miktar: float, doviz: str = "USD") -> str:
    """Verilen döviz miktarının bugünkü TCMB satış kuruyla kaç TL ettiğini hesaplar."""
    tarih, kurlar = _kurlari_getir()
    kod, k = _bul(kurlar, doviz)
    return f"{miktar} {kod} = {miktar * k['satis']:.2f} TL ({tarih} TCMB satış kuru)"


if __name__ == "__main__":
    mcp.run()