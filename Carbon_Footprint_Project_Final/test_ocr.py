"""
OCR Modülü Test Scripti
Fatura fotoğraflarını okuyarak test eder
"""

import sys
import os
import json

# Backend modülünü import path'e ekle
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from ocr_module import DeepSeekOCR

def test_ocr_basic():
    """Basit OCR testi"""
    print("=" * 70)
    print("🔍 DeepSeek OCR Test Başlıyor...")
    print("=" * 70)
    
    # ADIM 1: OCR nesnesini oluştur
    print("\n📦 ADIM 1: OCR nesnesi oluşturuluyor...")
    ocr = DeepSeekOCR(
        use_gpu=False,      # GPU yoksa False (CPU kullan)
        load_in_8bit=True   # Hafif mod (RAM tasarrufu)
    )
    print("✓ OCR nesnesi hazır")
    
    # ADIM 2: Model yükle
    print("\n📥 ADIM 2: Model yükleniyor...")
    print("⚠️  İLK ÇALIŞTIRMADA 2-5 DAKİKA SÜREBİLİR!")
    print("⚠️  Model dosyaları (~3GB) indiriliyor...")
    
    try:
        ocr.load_model()
        print("✓ Model başarıyla yüklendi!")
    except Exception as e:
        print(f"❌ HATA: Model yüklenemedi: {e}")
        print("\n💡 ÇÖZÜM ÖNERİLERİ:")
        print("  1. İnternet bağlantınızı kontrol edin")
        print("  2. pip install transformers torch pillow komutunu çalıştırın")
        print("  3. En az 4GB boş RAM olduğundan emin olun")
        return
    
    # ADIM 3: Fatura oku
    print("\n📄 ADIM 3: Fatura okunuyor...")
    
    # Test faturası yolu (KENDİ FATURANIZIN YOLUNU YAZIN!)
    fatura_yolu = "test_data/fatmafatura.jpeg"
    
    # Dosya var mı kontrol et
    if not os.path.exists(fatura_yolu):
        print(f"❌ HATA: Fatura bulunamadı: {fatura_yolu}")
        print("\n💡 ÇÖZÜM:")
        print(f"  1. test_data/ klasörüne bir fatura fotoğrafı koyun")
        print(f"  2. Dosya adını 'elektrik_faturasi.jpg' olarak kaydedin")
        print(f"  VEYA bu scriptteki 'fatura_yolu' değişkenini değiştirin")
        ocr.unload_model()
        return
    
    print(f"📸 Fatura: {fatura_yolu}")
    
    try:
        result = ocr.read_invoice(
            image_path=fatura_yolu,
            invoice_type="gas"  # "electricity", "gas", veya "water"
        )
        
        # ADIM 4: Sonucu göster
        print("\n" + "=" * 70)
        print("📊 SONUÇ:")
        print("=" * 70)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        print("=" * 70)
        
        # Başarı durumu
        if result.get("success"):
            print("\n✅ BAŞARILI! Fatura başarıyla okundu!")
            
            # Özet bilgiler
            if "tuketim_kwh" in result:
                print(f"⚡ Tüketim: {result['tuketim_kwh']} kWh")
            if "tutar_tl" in result:
                print(f"💰 Tutar: {result['tutar_tl']} TL")
        else:
            print("\n⚠️  Fatura okunamadı veya bazı bilgiler eksik")
            print("💡 Fatura fotoğrafının net ve okunaklı olduğundan emin olun")
        
    except Exception as e:
        print(f"\n❌ HATA: Fatura okuma sırasında hata: {e}")
    
    # ADIM 5: Belleği temizle
    print("\n🧹 ADIM 5: Bellek temizleniyor...")
    ocr.unload_model()
    print("✓ Temizlendi")
    
    print("\n" + "=" * 70)
    print("🎉 TEST TAMAMLANDI!")
    print("=" * 70)


if __name__ == "__main__":
    print("""
    ╔══════════════════════════════════════════════════════════╗
    ║                                                          ║
    ║        🔍 KARBON AYAK İZİ PROJESİ - OCR TESTİ          ║
    ║                                                          ║
    ╚══════════════════════════════════════════════════════════╝
    """)
    
    test_ocr_basic()