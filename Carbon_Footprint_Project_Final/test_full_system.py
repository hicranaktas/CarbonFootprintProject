"""
TAM SİSTEM TESTİ
OCR → Karbon Hesaplama → Rapor
"""

import sys
import os
import json

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from ocr_module import DeepSeekOCR
from carbon_calculator import CarbonCalculator

def full_system_test():
    """OCR'dan karbon hesaplamaya kadar tam sistem testi"""
    print("=" * 80)
    print(" 🌍 KARBON AYAK İZİ TAM SİSTEM TESTİ")
    print("=" * 80)
    
    # ADIM 1: OCR İLE FATURA OKU
    print("\n📸 ADIM 1: Fatura Okuma (OCR)")
    print("-" * 80)
    
    ocr = DeepSeekOCR(use_gpu=False, load_in_8bit=True)
    ocr.load_model()
    
    fatura_yolu = "test_data/fatmafatura.jpeg"
    
    if not os.path.exists(fatura_yolu):
        print(f"❌ Fatura bulunamadı: {fatura_yolu}")
        return
    
    print(f"📄 Fatura: {fatura_yolu}")
    
    invoice_result = ocr.read_invoice(fatura_yolu, "gas")
    
    if not invoice_result.get('success'):
        print("❌ Fatura okunamadı!")
        return
    
    print("✅ Fatura başarıyla okundu!")
    print(f"   Tüketim: {invoice_result.get('tuketim_m3', 'N/A')} m³")
    print(f"   Tutar: {invoice_result.get('tutar_tl', 'N/A')} TL")
    
    ocr.unload_model()
    
    # ADIM 2: KARBON AYAK İZİ HESAPLA
    print("\n🧮 ADIM 2: Karbon Ayak İzi Hesaplama")
    print("-" * 80)
    
    calculator = CarbonCalculator(country_code='TR')
    carbon_result = calculator.calculate_from_invoice(invoice_result)
    
    if not carbon_result.get('success'):
        print("❌ Hesaplama başarısız!")
        return
    
    print("✅ Hesaplama tamamlandı!")
    
    # ADIM 3: DETAYLI RAPOR
    print("\n" + "=" * 80)
    print(" 📊 KARBON AYAK İZİ RAPORU")
    print("=" * 80)
    
    consumption = carbon_result['consumption']
    print(f"\n📈 TÜKETİM BİLGİLERİ:")
    print(f"   • Miktar: {consumption['value']} {consumption['unit']}")
    print(f"   • Enerji Tipi: Doğalgaz")
    print(f"   • Dönem: {invoice_result.get('fatura_tarihi', 'Belirtilmemiş')}")
    
    emissions = carbon_result['emissions']
    print(f"\n🌍 KARBON EMİSYONU:")
    print(f"   • Toplam: {emissions['co2_kg']} kg CO₂")
    print(f"   • Ton: {emissions['co2_ton']} ton CO₂")
    print(f"   • Emisyon Faktörü: {emissions['emission_factor']} kg CO₂/m³")
    
    uncertainty = emissions['uncertainty']
    print(f"\n📉 BELİRSİZLİK ANALİZİ (ISO 14067):")
    print(f"   • Nominal: {uncertainty['nominal']} kg CO₂")
    print(f"   • Aralık: {uncertainty['min']} - {uncertainty['max']} kg CO₂")
    print(f"   • Belirsizlik: ±{uncertainty['uncertainty_percent']}%")
    
    ghg = carbon_result['ghg_protocol']
    print(f"\n🔬 GHG PROTOCOL KATEGORİZASYONU:")
    print(f"   • Kategori: {ghg['category']}")
    print(f"   • Scope: {ghg['scope']}")
    
    comparisons = carbon_result['comparisons']
    print(f"\n🌳 KARŞILAŞTIRMALAR:")
    print(f"   • {comparisons['trees_needed']} ağacın 1 yıllık emeceği CO₂")
    print(f"   • {comparisons['car_km_equivalent']} km araç yolculuğuna denk")
    print(f"   • {comparisons['days_of_living']} günlük ortalama ayak izi")
    
    recommendations = carbon_result['recommendations']
    print(f"\n💡 ENERJİ TASARRUFU ÖNERİLERİ:")
    for i, rec in enumerate(recommendations, 1):
        print(f"\n   {i}. {rec['title']}")
        print(f"      → {rec['description']}")
        savings_m3 = rec.get('potential_savings_m3', 0)
        savings_co2 = rec.get('potential_savings_co2_kg', 0)
        if savings_m3 > 0:
            print(f"      → Potansiyel Tasarruf: {round(savings_m3, 1)} m³ / {round(savings_co2, 1)} kg CO₂")
    
    print("\n" + "=" * 80)
    print(" 📋 ÖZET")
    print("=" * 80)
    
    print(f"\n✅ Fatura başarıyla işlendi!")
    print(f"✅ Karbon ayak izi hesaplandı!")
    print(f"✅ {len(recommendations)} adet tasarruf önerisi sunuldu!")
    
    total_savings = sum(rec.get('potential_savings_co2_kg', 0) for rec in recommendations)
    print(f"\n🎯 TOPLAM POTANSİYEL TASARRUF: {round(total_savings, 1)} kg CO₂")
    print(f"   (Mevcut emisyonun %{round(total_savings/emissions['co2_kg']*100, 1)}'i)")
    
    print("\n" + "=" * 80)
    print(" 🎉 TEST TAMAMLANDI!")
    print("=" * 80)
    
    report_data = {
        'invoice': invoice_result,
        'carbon_footprint': carbon_result
    }
    
    with open('carbon_report.json', 'w', encoding='utf-8') as f:
        json.dump(report_data, f, indent=2, ensure_ascii=False)
    
    print("\n💾 Detaylı rapor 'carbon_report.json' dosyasına kaydedildi.")


if __name__ == "__main__":
    full_system_test()