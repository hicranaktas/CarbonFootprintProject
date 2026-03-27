# """
# EasyOCR Modülü
# Fatura fotoğraflarından otomatik veri çıkarma
# """

# import os
# import gc
# import json
# import logging
# import re
# from typing import Optional, Dict, Any
# from PIL import Image
# import easyocr
# import datetime  # En üste eklendi

# # Logging yapılandırması
# logging.basicConfig(level=logging.INFO)
# logger = logging.getLogger(__name__)


# class DeepSeekOCR:
#     """
#     EasyOCR kullanarak fatura okuma sınıfı.
#     Türkçe ve İngilizce destekli, hafif ve hızlı.
#     """
    
#     def __init__(
#         self,
#         languages=['tr', 'en'],
#         use_gpu: bool = False,
#         load_in_8bit: bool = True  # Uyumluluk için tutuyoruz
#     ):
#         """
#         Args:
#             languages: Dil listesi (varsayılan: Türkçe ve İngilizce)
#             use_gpu: GPU kullanılsın mı?
#             load_in_8bit: EasyOCR için geçerli değil, uyumluluk için var
#         """
#         self.languages = languages
#         self.use_gpu = use_gpu
#         self.reader = None
        
#         logger.info(f"EasyOCR başlatıldı. GPU: {use_gpu}, Diller: {languages}")
    
#     def load_model(self):
#         """
#         OCR modelini bellege yükle.
#         İlk kullanımda model dosyaları indirilir (~100MB).
#         """
#         if self.reader is not None:
#             logger.info("Model zaten yüklü.")
#             return
        
#         try:
#             logger.info("EasyOCR modeli yükleniyor... İlk seferde 1-2 dakika sürebilir.")
            
#             # EasyOCR reader oluştur
#             self.reader = easyocr.Reader(
#                 self.languages,
#                 gpu=self.use_gpu,
#                 verbose=False
#             )
            
#             logger.info("✓ Model başarıyla yüklendi!")
            
#         except Exception as e:
#             logger.error(f"Model yüklenirken hata: {e}")
#             raise
    
#     def unload_model(self):
#         """
#         Modeli bellekten temizle.
#         """
#         if self.reader is not None:
#             del self.reader
#             self.reader = None
            
#             gc.collect()
#             logger.info("Model bellekten temizlendi.")
    
#     def read_invoice(
#         self,
#         image_path: str,
#         invoice_type: str = "electricity"
#     ) -> Dict[str, Any]:
#         """
#         Fatura görüntüsünü oku ve bilgileri çıkar.
        
#         Args:
#             image_path: Fatura görüntüsünün yolu
#             invoice_type: Fatura tipi ("electricity", "gas", "water")
        
#         Returns:
#             Dict: Çıkarılan bilgiler
#         """
#         # Model yüklü değilse yükle
#         if self.reader is None:
#             self.load_model()
        
#         try:
#             logger.info(f"Fatura işleniyor: {image_path}")
            
#             # OCR ile metni çıkar
#             result = self.reader.readtext(image_path)
            
#             # Metinleri birleştir
#             text = " ".join([detection[1] for detection in result])
            
#             logger.info(f"OCR Çıktısı: {text[:200]}...")  # İlk 200 karakter
            
#             # Fatura tipine göre bilgileri çıkar
#             extracted_data = self._extract_invoice_data(text, invoice_type)
            
#             logger.info("✓ Fatura başarıyla okundu!")
#             return extracted_data
            
#         except Exception as e:
#             logger.error(f"Fatura okuma hatası: {e}")
#             return {"error": str(e), "success": False}
    
#     def _extract_invoice_data(self, text: str, invoice_type: str) -> Dict[str, Any]:
#         """
#         OCR metninden fatura bilgilerini çıkar.
#         """
#         result = {
#             "success": False,
#             "fatura_tipi": invoice_type,
#             "raw_text": text
#         }
        
#         try:
#             # Tüketim değerini bul
#             if invoice_type == "electricity":
#                 # kWh değerini ara - daha spesifik desenler
#                 kwh_patterns = [
#                     r'[tT][üÜ][kK][eE][tT][iİ][mM]\s+[eE][nN][eE][rR][jJ][iİ].*?[kK][wW][hH]\s*\)?\s*(\d+[.,]?\d*)',
#                     r'[tT][üÜ][kK][eE][tT][iİ][mM]\s+[mM][iİ][kK][tT][aA][rR].*?\([sS][mM]3\)\s*(\d+[.,]?\d*)',
#                     r'[tT][oO][pP][lL][aA][mM]\s+[tT][üÜ][kK][eE][tT][iİ][mM].*?(\d+[.,]?\d*)',
#                     r'(\d+[.,]?\d*)\s*[kK][wW][hH](?!\s*[/:])',  # kWh ama birim fiyatı değil
#                 ]
                
#                 for pattern in kwh_patterns:
#                     matches = re.findall(pattern, text, re.IGNORECASE)
#                     if matches:
#                         # En küçük makul değeri al (100-100000 arası)
#                         for match in matches:
#                             value_str = match.replace(',', '.').replace(' ', '')
#                             try:
#                                 value = float(value_str)
#                                 if 10 < value < 100000:  # Makul aralık
#                                     result["tuketim_kwh"] = value
#                                     break
#                             except:
#                                 continue
#                         if "tuketim_kwh" in result:
#                             break
            
#             elif invoice_type in ["gas", "water"]:
#                 # m³ değerini ara - OCR hatalarına toleranslı desenler
#                 m3_patterns = [
#                     # "Tüketim Miktarı (Sm3)" - esnek versiyon
#                     r'[tT][üÜuıiI][kKeEcC][eEaAıiI][tT][iİıIeE][mMnN]\s+[mM][iİıI][kKcC][tT][aAıiI][rRaA].*?\([sS][mMnN][ıiI3]\)\s*(\d+[.,]?\d*)',
#                     # "Düzeltilmiş Tüketim" 
#                     r'[dD][üÜuıiI][zZ][eEaAıiI][lL][tT][iİıI][lL][mM].*?[tT][üÜuıiI][kK][eEaAıiI][tT][iİıI][mMnN]\s*(\d+[.,]?\d*)',
#                     # "Sayaçtan Ölçülen Hacim (m3)"
#                     r'[sS][aAıiI][yY][aAıiI].*?[öÖoO][lL].*?[hH][aAıiI][cC][iİıI][mMnN].*?\([mMnN][ıiI3]\)\s*(\d+[.,]?\d*)',
#                     # Genel: sayı + m3 veya m³
#                     r'(\d+[.,]\d+)\s*[mMnN][ıiI3³](?!\s*[kK])',  # m3 ama km3 değil
#                     # "923,74" gibi virgüllü sayılar (900-10000 arası)
#                     r'\s([9]\d{2}[.,]\d{2})\s',  # 900-999,xx
#                     r'\s([1-9]\d{3}[.,]\d{2})\s',  # 1000-9999,xx
#                 ]
                
#                 found_values = []
#                 for pattern in m3_patterns:
#                     matches = re.findall(pattern, text, re.IGNORECASE)
#                     if matches:
#                         for match in matches:
#                             value_str = match.replace(',', '.').replace(' ', '').strip()
#                             try:
#                                 value = float(value_str)
#                                 if 10 < value < 10000:  # Makul aralık (10-10000 m³)
#                                     found_values.append(value)
#                             except:
#                                 continue
                
#                 # En büyük makul değeri seç (genelde gerçek tüketim düzeltilmişten büyüktür)
#                 if found_values:
#                     result["tuketim_m3"] = max(found_values)
            
#             # Tutar değerini bul
#             tutar_patterns = [
#                 r'(\d+[.,]?\d*)\s*[tT][lL]',
#                 r'(\d+[.,]?\d*)\s*₺',
#                 r'[tT]oplam.*?(\d+[.,]?\d*)',
#                 r'[öÖ][dD][eE][nN][eE][cC][eE][kK].*?(\d+[.,]?\d*)',
#             ]
            
#             for pattern in tutar_patterns:
#                 match = re.search(pattern, text, re.IGNORECASE)
#                 if match:
#                     value_str = match.group(1).replace(',', '.')
#                     try:
#                         tutar = float(value_str)
#                         # Makul bir tutar mı? (10-100000 TL arası)
#                         if 10 < tutar < 100000:
#                             result["tutar_tl"] = tutar
#                             break
#                     except:
#                         continue
            
#             # Müşteri numarası
#             musteri_patterns = [
#                 r'[mM][üÜ][şŞ][tT][eE][rR][iİ].*?(\d{6,})',
#                 r'[aA][bB][oO][nN][eE].*?(\d{6,})',
#             ]
            
#             for pattern in musteri_patterns:
#                 match = re.search(pattern, text)
#                 if match:
#                     result["musteri_no"] = match.group(1)
#                     break
            
#             # Tarih
#             tarih_patterns = [
#                 r'(\d{1,2}[./-]\d{1,2}[./-]\d{2,4})',
#             ]
            
#             for pattern in tarih_patterns:
#                 match = re.search(pattern, text)
#                 if match:
#                     result["fatura_tarihi"] = match.group(1)
#                     break
            
#             # Dönem
#             donem_patterns = [
#                 r'([A-Za-zğüşöçİĞÜŞÖÇ]+)\s*(\d{4})',
#                 r'(\d{2})[./-](\d{4})',
#             ]
            
#             for pattern in donem_patterns:
#                 match = re.search(pattern, text, re.IGNORECASE)
#                 if match:
#                     result["donem"] = match.group(0)
#                     break
            
#             # Başarı kontrolü
#             if "tuketim_kwh" in result or "tuketim_m3" in result:
#                 result["success"] = True
            
#             return result
            
#         except Exception as e:
#             logger.error(f"Veri çıkarma hatası: {e}")
#             result["error"] = str(e)
#             return result
    
#     def batch_read_invoices(
#         self,
#         image_paths: list,
#         invoice_type: str = "electricity"
#     ) -> list:
#         """
#         Birden fazla faturayı toplu olarak oku.
#         """
#         results = []
        
#         if self.reader is None:
#             self.load_model()
        
#         for i, image_path in enumerate(image_paths, 1):
#             logger.info(f"Fatura {i}/{len(image_paths)} işleniyor...")
#             result = self.read_invoice(image_path, invoice_type)
#             results.append(result)
        
#         return results


# # Örnek kullanım
# if __name__ == "__main__":
#     # DeepSeekOCR sınıfı bu dosyada tanımlı
#     ocr = DeepSeekOCR(use_gpu=False)
    
#     result = ocr.read_invoice(
#         image_path="test_data/fatmafatura.jpeg",
#         invoice_type="gas"
#     )
    
#     print("Sonuç:", json.dumps(result, indent=2, ensure_ascii=False))
    
#     ocr.unload_model()


"""
EasyOCR Modülü
Fatura fotoğraflarından otomatik veri çıkarma
"""

import os
import gc
import json
import logging
import re
import datetime
from typing import Optional, Dict, Any
from PIL import Image
import easyocr

# Logging yapılandırması
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DeepSeekOCR:
    """
    EasyOCR kullanarak fatura okuma sınıfı.
    Türkçe ve İngilizce destekli, hafif ve hızlı.
    """
    
    def __init__(
        self,
        languages=['tr', 'en'],
        use_gpu: bool = False,
        load_in_8bit: bool = True  # Uyumluluk için tutuyoruz
    ):
        """
        Args:
            languages: Dil listesi (varsayılan: Türkçe ve İngilizce)
            use_gpu: GPU kullanılsın mı?
            load_in_8bit: EasyOCR için geçerli değil, uyumluluk için var
        """
        self.languages = languages
        self.use_gpu = use_gpu
        self.reader = None
        
        logger.info(f"EasyOCR başlatıldı. GPU: {use_gpu}, Diller: {languages}")
    
    def load_model(self):
        """
        OCR modelini bellege yükle.
        İlk kullanımda model dosyaları indirilir (~100MB).
        """
        if self.reader is not None:
            logger.info("Model zaten yüklü.")
            return
        
        try:
            logger.info("EasyOCR modeli yükleniyor... İlk seferde 1-2 dakika sürebilir.")
            
            # EasyOCR reader oluştur
            self.reader = easyocr.Reader(
                self.languages,
                gpu=self.use_gpu,
                verbose=False
            )
            
            logger.info("✓ Model başarıyla yüklendi!")
            
        except Exception as e:
            logger.error(f"Model yüklenirken hata: {e}")
            raise
    
    def unload_model(self):
        """
        Modeli bellekten temizle.
        """
        if self.reader is not None:
            del self.reader
            self.reader = None
            
            gc.collect()
            logger.info("Model bellekten temizlendi.")
    
    def read_invoice(
        self,
        image_path: str,
        invoice_type: str = "electricity"
    ) -> Dict[str, Any]:
        """
        Fatura görüntüsünü oku ve bilgileri çıkar.
        
        Args:
            image_path: Fatura görüntüsünün yolu
            invoice_type: Fatura tipi ("electricity", "gas", "water")
        
        Returns:
            Dict: Çıkarılan bilgiler
        """
        # Model yüklü değilse yükle
        if self.reader is None:
            self.load_model()
        
        try:
            logger.info(f"Fatura işleniyor: {image_path}")
            
            # OCR ile metni çıkar
            result = self.reader.readtext(image_path)
            
            # Metinleri birleştir
            text = " ".join([detection[1] for detection in result])
            
            logger.info(f"OCR TAM ÇIKTI:\n{text}\n" + "="*80)
            
            # Fatura tipine göre bilgileri çıkar
            extracted_data = self._extract_invoice_data(text, invoice_type)
            
            logger.info("✓ Fatura başarıyla okundu!")
            return extracted_data
            
        except Exception as e:
            logger.error(f"Fatura okuma hatası: {e}")
            return {"error": str(e), "success": False}
    
    def _extract_invoice_data(self, text: str, invoice_type: str) -> Dict[str, Any]:
        """
        OCR metninden fatura bilgilerini çıkar.
        """
        result = {
            "success": False,
            "fatura_tipi": invoice_type,
            "raw_text": text
        }
        
        try:
            # Tüketim değerini bul
            if invoice_type == "electricity":
                # kWh değerini ara - daha spesifik desenler
                kwh_patterns = [
                    r'[tT][üÜ][kK][eE][tT][iİ][mM]\s+[eE][nN][eE][rR][jJ][iİ].*?[kK][wW][hH]\s*\)?\s*(\d+[.,]?\d*)',
                    r'[tT][üÜ][kK][eE][tT][iİ][mM]\s+[mM][iİ][kK][tT][aA][rR].*?\([sS][mM]3\)\s*(\d+[.,]?\d*)',
                    r'[tT][oO][pP][lL][aA][mM]\s+[tT][üÜ][kK][eE][tT][iİ][mM].*?(\d+[.,]?\d*)',
                    r'(\d+[.,]?\d*)\s*[kK][wW][hH](?!\s*[/:])',  # kWh ama birim fiyatı değil
                ]
                
                for pattern in kwh_patterns:
                    matches = re.findall(pattern, text, re.IGNORECASE)
                    if matches:
                        # En küçük makul değeri al (100-100000 arası)
                        for match in matches:
                            value_str = match.replace(',', '.').replace(' ', '')
                            try:
                                value = float(value_str)
                                if 10 < value < 100000:  # Makul aralık
                                    result["tuketim_kwh"] = value
                                    break
                            except:
                                continue
                        if "tuketim_kwh" in result:
                            break
            
            elif invoice_type in ["gas", "water"]:
    # BASIT PATTERN: "923, 14" veya "923,74"
                simple_patterns = [
                    r'(\d{3})\s*[.,]\s*(\d{1,2})',  # 3 hane + nokta/virgül + 1-2 hane
                    r'(\d{4})\s*[.,]\s*(\d{1,2})',  # 4 hane versiyonu (1000+)
                ]
                
                found_values = []
                for pattern in simple_patterns:
                    matches = re.findall(pattern, text)
                    for match in matches:
                        # "923, 14" → "923.14"
                        value_str = match[0] + '.' + match[1]
                        try:
                            value = float(value_str)
                            if 100 < value < 10000:  # Makul aralık
                                found_values.append(value)
                        except:
                            continue
                
                # "Tüketim Miktarı" etiketine en yakın olanı seç
                if found_values:
                    # Önce "Tüketim Miktarı" kelimesini bul
                    tuketim_index = -1
                    tuketim_keywords = ['Tuketim MIkatı', 'Tukelim MIkatı', 'Tüketim Miktarı', 
                                        'Tuketim Miktari', '(81n3)', '(Sm3)', 'MIkatı']
                    
                    for keyword in tuketim_keywords:
                        idx = text.find(keyword)
                        if idx != -1:
                            tuketim_index = idx
                            logger.info(f"'{keyword}' bulundu, pozisyon: {idx}")
                            break
                    
                    # Eğer etiket bulunduysa, ona en yakın sayıyı seç
                    if tuketim_index != -1:
                        # Her sayının metindeki pozisyonunu bul
                        best_value = None
                        min_distance = float('inf')
                        
                        for val in found_values:
                            # Bu sayının metinde nerede olduğunu bul - birden fazla format dene
                            val_formats = [
                                str(val).replace('.', ', '),     # 923.14 → 923, 14 (boşluklu)
                                str(val).replace('.', ','),      # 923.14 → 923,14
                                str(val).replace('.', '.'),      # 923.14 → 923.14
                                str(val),                        # 923.14
                            ]
                            
                            val_index = -1
                            for fmt in val_formats:
                                idx = text.find(fmt)
                                if idx != -1:
                                    val_index = idx
                                    break
                            
                            if val_index != -1:
                                distance = abs(val_index - tuketim_index)
                                logger.info(f"Değer: {val}, Pozisyon: {val_index}, Mesafe: {distance}")
                                if distance < min_distance:
                                    min_distance = distance
                                    best_value = val
                        
                        if best_value:
                            result["tuketim_m3"] = best_value
                            logger.info(f"✓ Seçilen (en yakın): {best_value} m³")
                        else:
                            result["tuketim_m3"] = found_values[0]
                            logger.info(f"✓ Seçilen (varsayılan): {found_values[0]} m³")
                    else:
                        # Etiket bulunamadıysa, ilk değeri seç
                        result["tuketim_m3"] = found_values[0]
                        logger.info(f"✓ Seçilen (etiket yok): {found_values[0]} m³")
                # EĞER BULAMADIYSA, ESKİ COMPLEX PATTERN'LERE BAK
                if "tuketim_m3" not in result:
                    m3_patterns = [
                        r'[tT][üÜuıiI][kKeEcC][eEaAıiI][tT][iİıIeE][mMnN]\s+[mM][iİıI][kKcC][tT][aAıiI][rRaA].*?\(.*?\)\s*(\d+[.,]?\d*)',
                        r'[dD][üÜuıiI][zZ][eEaAıiI][lL][tT][iİıI][lL][mM].*?[tT][üÜuıiI][kK][eEaAıiI][tT][iİıI][mMnN]\s*(\d+[.,]?\d*)',
                        r'(\d+[.,]\d+)\s*[mMnN][ıiI3³]',
                    ]
                    
                    for pattern in m3_patterns:
                        matches = re.findall(pattern, text, re.IGNORECASE)
                        if matches:
                            for match in matches:
                                value_str = match.replace(',', '.').replace(' ', '').strip()
                                try:
                                    value = float(value_str)
                                    if 100 < value < 10000:
                                        found_values.append(value)
                                except:
                                    continue
                    
                    if found_values:
                        result["tuketim_m3"] = min(found_values)  # Fallback: en küçük değer
            # Tutar değerini bul
            tutar_patterns = [
                r'(\d+[.,]?\d*)\s*[tT][lL]',
                r'(\d+[.,]?\d*)\s*₺',
                r'[tT]oplam.*?(\d+[.,]?\d*)',
                r'[öÖ][dD][eE][nN][eE][cC][eE][kK].*?(\d+[.,]?\d*)',
            ]
            
            for pattern in tutar_patterns:
                match = re.search(pattern, text, re.IGNORECASE)
                if match:
                    value_str = match.group(1).replace(',', '.')
                    try:
                        tutar = float(value_str)
                        # Makul bir tutar mı? (10-100000 TL arası)
                        if 10 < tutar < 100000:
                            result["tutar_tl"] = tutar
                            break
                    except:
                        continue
            
            # Müşteri numarası
            musteri_patterns = [
                r'[mM][üÜ][şŞ][tT][eE][rR][iİ].*?(\d{6,})',
                r'[aA][bB][oO][nN][eE].*?(\d{6,})',
            ]
            
            for pattern in musteri_patterns:
                match = re.search(pattern, text)
                if match:
                    result["musteri_no"] = match.group(1)
                    break
            
            # Tarih - İyileştirilmiş validasyon
            tarih_patterns = [
                # Etiketli tarihler (daha güvenilir)
                r'(?:Fatura Tarihi|Tarih|Düzenleme|Fatura Dönemi)[\s:]*(\d{1,2})[./-](\d{1,2})[./-](20\d{2})',
                r'(?:Fatura Tarihi|Tarih|Düzenleme)[\s:]*(\d{1,2})[./-](\d{1,2})[./-](\d{2})',
                # Serbest tarihler
                r'\b(\d{1,2})[./-](\d{1,2})[./-](20\d{2})\b',
                r'\b(\d{1,2})[./-](\d{1,2})[./-](\d{2})\b',
            ]
            
            found_dates = []
            for pattern in tarih_patterns:
                matches = re.findall(pattern, text, re.IGNORECASE)
                for match in matches:
                    if len(match) == 3:
                        day, month, year = match
                        
                        # Yıl 2 haneli ise 4 haneye çevir
                        if len(year) == 2:
                            year_str = '20' + year
                        else:
                            year_str = year
                        
                        try:
                            day_int = int(day)
                            month_int = int(month)
                            year_int = int(year_str)
                            
                            # Mantıklı aralıklar
                            if not (1 <= day_int <= 31 and 1 <= month_int <= 12 and 2020 <= year_int <= 2030):
                                continue
                            
                            # Gerçek tarih kontrolü
                            datetime.datetime(year_int, month_int, day_int)
                            found_dates.append(f"{day_int:02d}.{month_int:02d}.{year_int}")
                            
                        except (ValueError, TypeError):
                            continue
            
            # İlk geçerli tarihi al
            if found_dates:
                result["fatura_tarihi"] = found_dates[0]
            
            # Dönem
            donem_patterns = [
                r'([A-Za-zğüşöçİĞÜŞÖÇ]+)\s*(\d{4})',
                r'(\d{2})[./-](\d{4})',
            ]
            
            for pattern in donem_patterns:
                match = re.search(pattern, text, re.IGNORECASE)
                if match:
                    result["donem"] = match.group(0)
                    break
            
            # Başarı kontrolü
            if "tuketim_kwh" in result or "tuketim_m3" in result:
                result["success"] = True
            
            return result
            
        except Exception as e:
            logger.error(f"Veri çıkarma hatası: {e}")
            result["error"] = str(e)
            return result
    
    def batch_read_invoices(
        self,
        image_paths: list,
        invoice_type: str = "electricity"
    ) -> list:
        """
        Birden fazla faturayı toplu olarak oku.
        """
        results = []
        
        if self.reader is None:
            self.load_model()
        
        for i, image_path in enumerate(image_paths, 1):
            logger.info(f"Fatura {i}/{len(image_paths)} işleniyor...")
            result = self.read_invoice(image_path, invoice_type)
            results.append(result)
        
        return results


# Örnek kullanım
if __name__ == "__main__":
    # DeepSeekOCR sınıfı bu dosyada tanımlı
    ocr = DeepSeekOCR(use_gpu=False)
    
    result = ocr.read_invoice(
        image_path="test_data/fatmafatura.jpeg",
        invoice_type="gas"
    )
    
    print("Sonuç:", json.dumps(result, indent=2, ensure_ascii=False))
    
    ocr.unload_model()