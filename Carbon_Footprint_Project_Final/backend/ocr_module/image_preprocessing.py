"""
Görüntü Ön İşleme Modülü
Fatura görüntülerini OCR için optimize eder
"""

import cv2
import numpy as np
from PIL import Image
import logging

logger = logging.getLogger(__name__)


class ImagePreprocessor:
    """
    Fatura görüntülerini OCR için hazırlar.
    - Gürültü temizleme
    - Kontrast artırma
    - Yeniden boyutlandırma
    - Döndürme düzeltme
    """
    
    def __init__(self):
        self.target_size = (1024, 1024)
    
    def preprocess(self, image_path: str, save_path: str = None) -> np.ndarray:
        """
        Görüntüyü ön işlemden geçir.
        
        Args:
            image_path: Giriş görüntüsü yolu
            save_path: İşlenmiş görüntüyü kaydet (opsiyonel)
        
        Returns:
            np.ndarray: İşlenmiş görüntü
        """
        try:
            # Görüntüyü oku
            image = cv2.imread(image_path)
            
            if image is None:
                raise ValueError(f"Görüntü okunamadı: {image_path}")
            
            # Ön işleme adımları
            processed = self._apply_preprocessing_pipeline(image)
            
            # Kaydet (istenirse)
            if save_path:
                cv2.imwrite(save_path, processed)
                logger.info(f"İşlenmiş görüntü kaydedildi: {save_path}")
            
            return processed
            
        except Exception as e:
            logger.error(f"Ön işleme hatası: {e}")
            raise
    
    def _apply_preprocessing_pipeline(self, image: np.ndarray) -> np.ndarray:
        """Ön işleme adımlarını sırayla uygula"""
        
        # 1. Gri tonlamaya çevir
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
        # 2. Gürültü temizleme
        denoised = cv2.fastNlMeansDenoising(gray, h=10)
        
        # 3. Kontrast artırma (CLAHE)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        enhanced = clahe.apply(denoised)
        
        # 4. Adaptif eşikleme (isteğe bağlı - metin netleştirme için)
        # thresh = cv2.adaptiveThreshold(
        #     enhanced, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        #     cv2.THRESH_BINARY, 11, 2
        # )
        
        # 5. BGR'ye geri çevir (model renkli görüntü bekliyor)
        result = cv2.cvtColor(enhanced, cv2.COLOR_GRAY2BGR)
        
        # 6. Yeniden boyutlandır
        result = self._resize_image(result)
        
        return result
    
    def _resize_image(self, image: np.ndarray) -> np.ndarray:
        """Görüntüyü hedef boyuta getir (aspect ratio korunur)"""
        h, w = image.shape[:2]
        target_w, target_h = self.target_size
        
        # Aspect ratio'yu koru
        scale = min(target_w / w, target_h / h)
        new_w = int(w * scale)
        new_h = int(h * scale)
        
        resized = cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_LANCZOS4)
        
        # Padding ekle (merkeze al)
        top = (target_h - new_h) // 2
        bottom = target_h - new_h - top
        left = (target_w - new_w) // 2
        right = target_w - new_w - left
        
        padded = cv2.copyMakeBorder(
            resized, top, bottom, left, right,
            cv2.BORDER_CONSTANT, value=[255, 255, 255]
        )
        
        return padded
    
    def detect_and_rotate(self, image_path: str) -> np.ndarray:
        """
        Görüntünün eğikliğini tespit et ve düzelt.
        """
        try:
            image = cv2.imread(image_path)
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            
            # Kenarları tespit et
            edges = cv2.Canny(gray, 50, 150, apertureSize=3)
            
            # Hough Transform ile çizgileri bul
            lines = cv2.HoughLines(edges, 1, np.pi / 180, 200)
            
            if lines is not None:
                # Açıları hesapla
                angles = []
                for rho, theta in lines[:, 0]:
                    angle = np.degrees(theta) - 90
                    angles.append(angle)
                
                # Medyan açıyı al
                median_angle = np.median(angles)
                
                # Eğer açı çok küçükse döndürme
                if abs(median_angle) > 0.5:
                    # Görüntüyü döndür
                    (h, w) = image.shape[:2]
                    center = (w // 2, h // 2)
                    M = cv2.getRotationMatrix2D(center, median_angle, 1.0)
                    rotated = cv2.warpAffine(
                        image, M, (w, h),
                        flags=cv2.INTER_CUBIC,
                        borderMode=cv2.BORDER_REPLICATE
                    )
                    logger.info(f"Görüntü {median_angle:.2f}° döndürüldü")
                    return rotated
            
            return image
            
        except Exception as e:
            logger.error(f"Döndürme hatası: {e}")
            return cv2.imread(image_path)
    
    def enhance_for_ocr(self, image_path: str) -> Image.Image:
        """
        OCR için optimize edilmiş görüntü hazırla (PIL Image döndürür).
        """
        # Ön işleme uygula
        processed = self.preprocess(image_path)
        
        # OpenCV'den PIL'e çevir
        rgb = cv2.cvtColor(processed, cv2.COLOR_BGR2RGB)
        pil_image = Image.fromarray(rgb)
        
        return pil_image
    
    def batch_preprocess(self, image_paths: list, output_dir: str = None) -> list:
        """
        Birden fazla görüntüyü toplu işle.
        
        Args:
            image_paths: Görüntü yolları listesi
            output_dir: Çıktı klasörü (opsiyonel)
        
        Returns:
            List[np.ndarray]: İşlenmiş görüntüler
        """
        results = []
        
        for i, image_path in enumerate(image_paths, 1):
            logger.info(f"Görüntü {i}/{len(image_paths)} işleniyor...")
            
            save_path = None
            if output_dir:
                import os
                filename = os.path.basename(image_path)
                save_path = os.path.join(output_dir, f"processed_{filename}")
            
            processed = self.preprocess(image_path, save_path)
            results.append(processed)
        
        return results


# Örnek kullanım
if __name__ == "__main__":
    preprocessor = ImagePreprocessor()
    
    # Tek görüntü
    processed = preprocessor.preprocess(
        "test_data/elektrik_faturasi.jpg",
        save_path="test_data/processed_fatura.jpg"
    )
    
    print(f"İşlenmiş görüntü boyutu: {processed.shape}")
    
    # OCR için optimize et
    pil_image = preprocessor.enhance_for_ocr("test_data/elektrik_faturasi.jpg")
    print(f"PIL Image boyutu: {pil_image.size}")