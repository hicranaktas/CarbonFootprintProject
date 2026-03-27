"""
FastAPI Ana Uygulama
REST API Endpoints
"""

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional, Dict, Any
import os
import uuid
import logging
from datetime import datetime

# Backend modüllerini import et
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from ocr_module import DeepSeekOCR
from carbon_calculator import CarbonCalculator

# Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# FastAPI uygulaması
app = FastAPI(
    title="Karbon Ayak İzi API",
    description="Fatura fotoğraflarından karbon ayak izi hesaplama API'si",
    version="1.0.0"
)

# CORS ayarları (Flutter mobil uygulama için)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Production'da spesifik domainler belirtin
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Upload klasörü
UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Global OCR ve Calculator instance'ları
ocr_instance = None
calculator_instance = None


def get_ocr():
    """OCR instance'ını döndür (lazy loading)"""
    global ocr_instance
    if ocr_instance is None:
        ocr_instance = DeepSeekOCR(use_gpu=False, load_in_8bit=True)
        ocr_instance.load_model()
        logger.info("OCR modeli yüklendi")
    return ocr_instance


def get_calculator():
    """Calculator instance'ını döndür"""
    global calculator_instance
    if calculator_instance is None:
        calculator_instance = CarbonCalculator(country_code='TR')
        logger.info("Carbon Calculator başlatıldı")
    return calculator_instance


# ============= PYDANTIC MODELS =============

class InvoiceData(BaseModel):
    """Fatura verisi (OCR'den gelen)"""
    fatura_tipi: str
    tuketim_kwh: Optional[float] = None
    tuketim_m3: Optional[float] = None
    tutar_tl: Optional[float] = None
    fatura_tarihi: Optional[str] = None
    donem: Optional[str] = None
    musteri_no: Optional[str] = None


class CarbonRequest(BaseModel):
    """Karbon hesaplama isteği"""
    invoice_data: Dict[str, Any]


# ============= API ENDPOINTS =============

@app.get("/")
async def root():
    """API ana endpoint'i"""
    return {
        "message": "Karbon Ayak İzi API",
        "version": "1.0.0",
        "endpoints": {
            "health": "/health",
            "scan_invoice": "/api/ocr/scan",
            "calculate_carbon": "/api/carbon/calculate",
            "full_process": "/api/process"
        }
    }


@app.get("/health")
async def health_check():
    """Sistem sağlık kontrolü"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "services": {
            "ocr": "ready" if ocr_instance else "not_loaded",
            "calculator": "ready" if calculator_instance else "not_loaded"
        }
    }


@app.post("/api/ocr/scan")
async def scan_invoice(
    file: UploadFile = File(...),
    invoice_type: str = "gas"
):
    """
    Fatura fotoğrafını yükle ve OCR ile oku
    
    Args:
        file: Fatura fotoğrafı (JPEG, PNG)
        invoice_type: Fatura tipi (electricity, gas, water)
    
    Returns:
        JSON: OCR sonucu
    """
    try:
        # Dosya kontrolü
        if not file.content_type.startswith('image/'):
            raise HTTPException(400, "Sadece görüntü dosyaları kabul edilir")
        
        # Benzersiz dosya adı oluştur
        file_extension = file.filename.split('.')[-1]
        unique_filename = f"{uuid.uuid4()}.{file_extension}"
        file_path = os.path.join(UPLOAD_DIR, unique_filename)
        
        # Dosyayı kaydet
        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        logger.info(f"Fatura yüklendi: {file_path}")
        
        # OCR ile oku
        ocr = get_ocr()
        result = ocr.read_invoice(file_path, invoice_type)
        
        # Dosya yolunu sonuca ekle
        result['file_path'] = file_path
        result['file_id'] = unique_filename
        
        logger.info(f"OCR tamamlandı. Başarı: {result.get('success', False)}")
        
        return JSONResponse(content=result)
    
    except Exception as e:
        logger.error(f"OCR hatası: {e}")
        raise HTTPException(500, f"OCR işlemi başarısız: {str(e)}")


@app.post("/api/carbon/calculate")
async def calculate_carbon(request: CarbonRequest):
    """
    Fatura verisinden karbon ayak izi hesapla
    
    Args:
        request: Fatura verisi
    
    Returns:
        JSON: Karbon ayak izi raporu
    """
    try:
        calculator = get_calculator()
        result = calculator.calculate_from_invoice(request.invoice_data)
        
        logger.info(f"Karbon hesaplandı. CO2: {result.get('emissions', {}).get('co2_kg', 0)} kg")
        
        return JSONResponse(content=result)
    
    except Exception as e:
        logger.error(f"Hesaplama hatası: {e}")
        raise HTTPException(500, f"Karbon hesaplama başarısız: {str(e)}")
@app.post("/api/process")
async def full_process(
    file: UploadFile = File(...),
    invoice_type: str = "gas"
):
    try:
        # 1. OCR ile fatura oku
        # Content-type kontrolünü kaldıralım (bazen hatalı olabiliyor)
        # Dosya uzantısına bakalım
        if file.filename:
            ext = file.filename.lower().split('.')[-1]
            if ext not in ['jpg', 'jpeg', 'png', 'webp', 'bmp']:
                raise HTTPException(400, "Sadece görüntü dosyaları kabul edilir (jpg, png, etc)")
        file_extension = file.filename.split('.')[-1]
        unique_filename = f"{uuid.uuid4()}.{file_extension}"
        file_path = os.path.join(UPLOAD_DIR, unique_filename)
        
        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        logger.info(f"Tam işlem başladı: {file_path}")
        
        # OCR
        ocr = get_ocr()
        ocr_result = ocr.read_invoice(file_path, invoice_type)
        
        if not ocr_result.get('success'):
            return JSONResponse(content={
                'success': False,
                'error': 'OCR başarısız',
                'ocr_result': ocr_result
            })
        
        # 2. Karbon hesapla
        calculator = get_calculator()
        carbon_result = calculator.calculate_from_invoice(ocr_result)
        
        # 3. Birleştirilmiş sonuç
        full_result = {
            'success': True,
            'file_id': unique_filename,
            'ocr_result': ocr_result,
            'carbon_result': carbon_result,
            'timestamp': datetime.now().isoformat()
        }
        
        logger.info(f"Tam işlem tamamlandı. CO2: {carbon_result.get('emissions', {}).get('co2_kg', 0)} kg")
        
        return JSONResponse(content=full_result)
    
    except Exception as e:
        logger.error(f"Tam işlem hatası: {e}")
        raise HTTPException(500, f"İşlem başarısız: {str(e)}")


@app.get("/api/recommendations")
async def get_recommendations(energy_type: str = "gas"):
    """
    Enerji tasarrufu önerileri listesi
    
    Args:
        energy_type: Enerji tipi (electricity, gas, water)
    
    Returns:
        JSON: Öneri listesi
    """
    recommendations_db = {
        "electricity": [
            {
                "id": 1,
                "title": "LED Ampul Kullanın",
                "description": "LED ampuller %80'e kadar enerji tasarrufu sağlar",
                "category": "lighting",
                "savings_percent": 15
            },
            {
                "id": 2,
                "title": "Enerji Verimli Cihazlar",
                "description": "A+++ etiketli beyaz eşyalar tercih edin",
                "category": "appliances",
                "savings_percent": 20
            },
            {
                "id": 3,
                "title": "Stand-by Modunu Kapatın",
                "description": "Cihazları prize takılı bırakmayın",
                "category": "behavior",
                "savings_percent": 10
            }
        ],
        "gas": [
            {
                "id": 4,
                "title": "Termostat Ayarı",
                "description": "1°C düşük sıcaklık %6 tasarruf sağlar",
                "category": "heating",
                "savings_percent": 6
            },
            {
                "id": 5,
                "title": "Yalıtım İyileştirme",
                "description": "Pencere ve kapı yalıtımı ile %20-30 tasarruf",
                "category": "insulation",
                "savings_percent": 25
            },
            {
                "id": 6,
                "title": "Kombi Bakımı",
                "description": "Yıllık kombi bakımı ile %15 verimlilik artışı",
                "category": "maintenance",
                "savings_percent": 15
            }
        ],
        "water": [
            {
                "id": 7,
                "title": "Su Tasarruflu Musluklar",
                "description": "Havalandırmalı musluklar %30 tasarruf sağlar",
                "category": "fixtures",
                "savings_percent": 30
            }
        ]
    }
    
    recommendations = recommendations_db.get(energy_type, [])
    
    return JSONResponse(content={
        "energy_type": energy_type,
        "recommendations": recommendations,
        "count": len(recommendations)
    })


@app.delete("/api/files/{file_id}")
async def delete_file(file_id: str):
    """
    Yüklenmiş dosyayı sil
    
    Args:
        file_id: Dosya ID'si
    
    Returns:
        JSON: Silme durumu
    """
    try:
        file_path = os.path.join(UPLOAD_DIR, file_id)
        
        if not os.path.exists(file_path):
            raise HTTPException(404, "Dosya bulunamadı")
        
        os.remove(file_path)
        logger.info(f"Dosya silindi: {file_id}")
        
        return JSONResponse(content={
            "success": True,
            "message": "Dosya silindi",
            "file_id": file_id
        })
    
    except Exception as e:
        logger.error(f"Dosya silme hatası: {e}")
        raise HTTPException(500, f"Dosya silinemedi: {str(e)}")


# ============= STARTUP/SHUTDOWN =============

@app.on_event("startup")
async def startup_event():
    """API başlangıcında çalışır"""
    logger.info("API başlatılıyor...")
    logger.info("Modeller lazy loading ile yüklenecek")


@app.on_event("shutdown")
async def shutdown_event():
    """API kapanışında çalışır"""
    global ocr_instance
    if ocr_instance:
        ocr_instance.unload_model()
    logger.info("API kapatıldı")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)