"""
Metin Çıkarma ve Validasyon Modülü
OCR çıktılarını doğrular ve düzenler
"""

import re
import json
import logging
from typing import Dict, Any, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class TextExtractor:
    """
    OCR çıktılarından anlamlı bilgi çıkaran ve doğrulayan sınıf.
    """
    
    def __init__(self):
        # Regex desenleri
        self.patterns = {
            'kwh': r'(\d+[.,]?\d*)\s*(?:kWh|kwh|KWH)',
            'm3': r'(\d+[.,]?\d*)\s*(?:m³|m3|M³)',
            'tl': r'(\d+[.,]?\d*)\s*(?:TL|₺|tl)',
            'musteri_no': r'(?:Müşteri|Abone|Hesap)?\s*(?:No|Numarası)?:?\s*(\d{6,})',
            'tarih': r'(\d{1,2}[./-]\d{1,2}[./-]\d{2,4})',
        }
    
    def extract_consumption(self, text: str, unit_type: str = 'kwh') -> Optional[float]:
        """
        Metinden tüketim değerini çıkar.
        
        Args:
            text: OCR çıktı metni
            unit_type: Birim tipi ('kwh', 'm3')
        
        Returns:
            float: Tüketim değeri
        """
        try:
            pattern = self.patterns.get(unit_type)
            if not pattern:
                return None
            
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                value_str = match.group(1).replace(',', '.')
                return float(value_str)
            
            return None
            
        except Exception as e:
            logger.error(f"Tüketim çıkarma hatası: {e}")
            return None
    
    def extract_amount(self, text: str) -> Optional[float]:
        """Metinden tutar (TL) değerini çıkar"""
        try:
            match = re.search(self.patterns['tl'], text, re.IGNORECASE)
            if match:
                value_str = match.group(1).replace(',', '.')
                return float(value_str)
            return None
        except Exception as e:
            logger.error(f"Tutar çıkarma hatası: {e}")
            return None
    
    def extract_customer_number(self, text: str) -> Optional[str]:
        """Metinden müşteri numarasını çıkar"""
        try:
            match = re.search(self.patterns['musteri_no'], text, re.IGNORECASE)
            if match:
                return match.group(1)
            return None
        except Exception as e:
            logger.error(f"Müşteri no çıkarma hatası: {e}")
            return None
    
    def extract_date(self, text: str) -> Optional[str]:
        """Metinden tarihi çıkar ve standartlaştır"""
        try:
            match = re.search(self.patterns['tarih'], text)
            if match:
                date_str = match.group(1)
                # Tarihi parse et ve standartlaştır
                for fmt in ['%d.%m.%Y', '%d/%m/%Y', '%d-%m-%Y', '%d.%m.%y']:
                    try:
                        date_obj = datetime.strptime(date_str, fmt)
                        return date_obj.strftime('%Y-%m-%d')
                    except ValueError:
                        continue
            return None
        except Exception as e:
            logger.error(f"Tarih çıkarma hatası: {e}")
            return None
    
    def validate_invoice_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Fatura verilerini doğrula ve düzenle.
        
        Args:
            data: OCR'den gelen ham veri
        
        Returns:
            Dict: Doğrulanmış ve düzenlenmiş veri
        """
        validated = {
            "success": data.get("success", False),
            "validation_errors": []
        }
        
        # Fatura tipi kontrolü
        invoice_type = data.get("fatura_tipi", "unknown")
        validated["fatura_tipi"] = invoice_type
        
        # Tüketim kontrolü
        if invoice_type == "elektrik":
            consumption_key = "tuketim_kwh"
        elif invoice_type in ["dogalgaz", "su"]:
            consumption_key = "tuketim_m3"
        else:
            consumption_key = None
        
        if consumption_key and consumption_key in data:
            consumption = data[consumption_key]
            if self._is_valid_consumption(consumption):
                validated[consumption_key] = consumption
            else:
                validated["validation_errors"].append(
                    f"Geçersiz tüketim değeri: {consumption}"
                )
        else:
            validated["validation_errors"].append("Tüketim verisi bulunamadı")
        
        # Tutar kontrolü
        if "tutar_tl" in data:
            amount = data["tutar_tl"]
            if self._is_valid_amount(amount):
                validated["tutar_tl"] = amount
            else:
                validated["validation_errors"].append(
                    f"Geçersiz tutar: {amount}"
                )
        else:
            validated["validation_errors"].append("Tutar verisi bulunamadı")
        
        # Dönem kontrolü
        if "donem" in data:
            validated["donem"] = data["donem"]
        
        # Müşteri no
        if "musteri_no" in data:
            validated["musteri_no"] = data["musteri_no"]
        
        # Fatura tarihi
        if "fatura_tarihi" in data:
            validated["fatura_tarihi"] = data["fatura_tarihi"]
        
        # Ham veriyi de ekle
        validated["raw_data"] = data
        
        # Hata varsa success=False
        if validated["validation_errors"]:
            validated["success"] = False
        
        return validated
    
    def _is_valid_consumption(self, value: Any) -> bool:
        """Tüketim değerinin geçerli olup olmadığını kontrol et"""
        try:
            val = float(value)
            # Makul aralıkta mı?
            return 0 < val < 100000  # 0 ile 100,000 arası
        except (ValueError, TypeError):
            return False
    
    def _is_valid_amount(self, value: Any) -> bool:
        """Tutar değerinin geçerli olup olmadığını kontrol et"""
        try:
            val = float(value)
            # Makul aralıkta mı?
            return 0 < val < 1000000  # 0 ile 1,000,000 TL arası
        except (ValueError, TypeError):
            return False
    
    def extract_all_from_text(self, text: str, invoice_type: str = "electricity") -> Dict[str, Any]:
        """
        Ham OCR metninden tüm bilgileri çıkar (fallback metod).
        Model JSON vermezse bu metod kullanılır.
        
        Args:
            text: OCR çıktı metni
            invoice_type: Fatura tipi
        
        Returns:
            Dict: Çıkarılan bilgiler
        """
        result = {
            "success": True,
            "fatura_tipi": invoice_type,
            "extraction_method": "regex_fallback"
        }
        
        # Tüketim
        if invoice_type == "electricity":
            consumption = self.extract_consumption(text, 'kwh')
            if consumption:
                result["tuketim_kwh"] = consumption
        else:
            consumption = self.extract_consumption(text, 'm3')
            if consumption:
                result["tuketim_m3"] = consumption
        
        # Tutar
        amount = self.extract_amount(text)
        if amount:
            result["tutar_tl"] = amount
        
        # Müşteri no
        customer_no = self.extract_customer_number(text)
        if customer_no:
            result["musteri_no"] = customer_no
        
        # Tarih
        date = self.extract_date(text)
        if date:
            result["fatura_tarihi"] = date
        
        # Hiçbir veri çıkarılamamışsa
        if len(result) <= 3:  # Sadece success, fatura_tipi, extraction_method
            result["success"] = False
            result["error"] = "Hiçbir veri çıkarılamadı"
        
        return result
    
    def format_for_display(self, data: Dict[str, Any]) -> str:
        """
        Fatura verilerini kullanıcı dostu formatta göster.
        """
        try:
            lines = ["=" * 50]
            lines.append("FATURA BİLGİLERİ")
            lines.append("=" * 50)
            
            # Fatura tipi
            fatura_tipi = data.get("fatura_tipi", "Bilinmiyor")
            lines.append(f"Fatura Tipi: {fatura_tipi.upper()}")
            
            # Tüketim
            if "tuketim_kwh" in data:
                lines.append(f"Tüketim: {data['tuketim_kwh']} kWh")
            elif "tuketim_m3" in data:
                lines.append(f"Tüketim: {data['tuketim_m3']} m³")
            
            # Tutar
            if "tutar_tl" in data:
                lines.append(f"Tutar: {data['tutar_tl']:.2f} TL")
            
            # Dönem
            if "donem" in data:
                lines.append(f"Dönem: {data['donem']}")
            
            # Tarih
            if "fatura_tarihi" in data:
                lines.append(f"Fatura Tarihi: {data['fatura_tarihi']}")
            
            # Müşteri no
            if "musteri_no" in data:
                lines.append(f"Müşteri No: {data['musteri_no']}")
            
            lines.append("=" * 50)
            
            return "\n".join(lines)
            
        except Exception as e:
            logger.error(f"Format hatası: {e}")
            return json.dumps(data, indent=2, ensure_ascii=False)


# Örnek kullanım
if __name__ == "__main__":
    extractor = TextExtractor()
    
    # Örnek OCR metni
    sample_text = """
    ELEKTRIK FATURASI
    Müşteri No: 123456789
    Dönem: Kasım 2024
    Toplam Tüketim: 150 kWh
    Tutar: 450.50 TL
    Fatura Tarihi: 15.11.2024
    """
    
    # Bilgileri çıkar
    result = extractor.extract_all_from_text(sample_text, "electricity")
    print(json.dumps(result, indent=2, ensure_ascii=False))
    
    # Görsel format
    print("\n" + extractor.format_for_display(result))