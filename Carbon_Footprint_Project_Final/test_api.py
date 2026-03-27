"""
API Test Scripti
FastAPI endpoint'lerini test eder
"""

import requests
import json
import os

API_URL = "http://localhost:8000"


def test_health():
    """Sağlık kontrolü testi"""
    print("\n" + "=" * 60)
    print("🏥 SAĞLIK KONTROLÜ TESTİ")
    print("=" * 60)
    
    response = requests.get(f"{API_URL}/health")
    
    if response.status_code == 200:
        print("✅ API çalışıyor!")
        print(json.dumps(response.json(), indent=2))
    else:
        print(f"❌ Hata: {response.status_code}")


def test_full_process():
    """Tam işlem testi: Fatura yükle → OCR → Karbon hesapla"""
    print("\n" + "=" * 60)
    print("🚀 TAM SİSTEM TESTİ")
    print("=" * 60)
    
    # Fatura dosyası
    file_path = "test_data/fatmafatura.jpeg"
    
    if not os.path.exists(file_path):
        print(f"❌ Fatura bulunamadı: {file_path}")
        return
    
    # API'ye gönder
    with open(file_path, 'rb') as f:
        files = {'file': ('fatura.jpeg', f, 'image/jpeg')}
        data = {'invoice_type': 'gas'}
        
        print(f"📤 Fatura gönderiliyor: {file_path}")
        response = requests.post(
            f"{API_URL}/api/process",
            files=files,
            data=data
        )
    
    if response.status_code == 200:
        result = response.json()
        
        print("✅ İşlem başarılı!")
        print("\n📄 OCR SONUCU:")
        ocr = result['ocr_result']
        print(f"  • Tüketim: {ocr.get('tuketim_m3', 'N/A')} m³")
        print(f"  • Tutar: {ocr.get('tutar_tl', 'N/A')} TL")
        
        print("\n🌍 KARBON EMİSYONU:")
        carbon = result['carbon_result']
        emissions = carbon['emissions']
        print(f"  • CO₂: {emissions['co2_kg']} kg")
        print(f"  • Ton: {emissions['co2_ton']} ton")
        
        print("\n🌳 KARŞILAŞTIRMALAR:")
        comp = carbon['comparisons']
        print(f"  • Ağaç: {comp['trees_needed']} ağaç/yıl")
        print(f"  • Araç: {comp['car_km_equivalent']} km")
        
        print("\n💡 ÖNERİLER:")
        for i, rec in enumerate(carbon['recommendations'], 1):
            print(f"  {i}. {rec['title']}")
        
        # JSON'ı kaydet
        with open('api_test_result.json', 'w', encoding='utf-8') as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
        
        print("\n💾 Sonuç 'api_test_result.json' dosyasına kaydedildi")
    
    else:
        print(f"❌ Hata: {response.status_code}")
        print(response.text)


def test_recommendations():
    """Öneri listesi testi"""
    print("\n" + "=" * 60)
    print("💡 ÖNERİLER TESTİ")
    print("=" * 60)
    
    for energy_type in ['electricity', 'gas', 'water']:
        response = requests.get(f"{API_URL}/api/recommendations?energy_type={energy_type}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"\n🔹 {energy_type.upper()}:")
            for rec in result['recommendations']:
                print(f"  • {rec['title']} ({rec['savings_percent']}% tasarruf)")
        else:
            print(f"❌ Hata: {response.status_code}")


def main():
    """Tüm testleri çalıştır"""
    print("""
    ╔══════════════════════════════════════════════════════════╗
    ║                                                          ║
    ║              🔥 API TEST BAŞLIYOR                       ║
    ║                                                          ║
    ╚══════════════════════════════════════════════════════════╝
    """)
    
    print("⚠️  API'nin çalıştığından emin olun:")
    print("    python -m uvicorn backend.api.main:app --reload")
    print("\n" + "=" * 60)
    
    try:
        # 1. Sağlık kontrolü
        test_health()
        
        # 2. Tam sistem testi
        test_full_process()
        
        # 3. Öneriler testi
        test_recommendations()
        
        print("\n" + "=" * 60)
        print("🎉 TÜM TESTLER TAMAMLANDI!")
        print("=" * 60)
    
    except requests.exceptions.ConnectionError:
        print("\n❌ API'ye bağlanılamadı!")
        print("Önce API'yi başlatın:")
        print("    python -m uvicorn backend.api.main:app --reload")
    except Exception as e:
        print(f"\n❌ Hata: {e}")


if __name__ == "__main__":
    main()