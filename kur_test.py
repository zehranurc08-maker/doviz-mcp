import httpx
import xml.etree.ElementTree as ET

url = "https://www.tcmb.gov.tr/kurlar/today.xml"
cevap = httpx.get(url, timeout=10, follow_redirects=True)
kok = ET.fromstring(cevap.content)

print("Tarih:", kok.get("Tarih"))
for kur in kok.findall("Currency"):
    kod = kur.get("CurrencyCode")
    if kod in ("USD", "EUR", "GBP"):
        alis = kur.findtext("ForexBuying")
        satis = kur.findtext("ForexSelling")
        print(kod, "alış:", alis, "satış:", satis)