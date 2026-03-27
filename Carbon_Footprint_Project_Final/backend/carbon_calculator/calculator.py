"""
Karbon Ayak İzi Hesaplama Motoru
Ana hesaplama sınıfı
"""

import logging
from datetime import datetime
from typing import Dict, Any, Optional
from .emission_factors import EmissionFactors, ComparisonConstants
from .iso_standards import ISOStandards

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class CarbonCalculator:
    """
    Enerji tüketiminden karbon ayak izi hesaplayan ana sınıf
    """
    
    def __init__(self, country_code='TR'):
        """
        Args:
            country_code: Ülke kodu (varsayılan: Türkiye)
        """
        self.country_code = country_code
        self.emission_factors = EmissionFactors()
        self.iso_standards = ISOStandards()
        
        logger.info(f"CarbonCalculator başlatıldı. Ülke: {country_code}")
    
    def calculate_from_invoice(self, invoice_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Fatura verisinden karbon ayak izi hesapla
        
        Args:
            invoice_data: OCR'den gelen fatura verisi
        
        Returns:
            Dict: Detaylı karbon ayak izi raporu
        """
        try:
            fatura_tipi = invoice_data.get('fatura_tipi', '').lower()
            
            # Fatura tipine göre hesaplama yap
            if fatura_tipi in ['elektrik', 'electricity']:
                return self._calculate_electricity(invoice_data)
            elif fatura_tipi in ['gas', 'dogalgaz', 'doğalgaz']:
                return self._calculate_gas(invoice_data)
            elif fatura_tipi in ['water', 'su']:
                return self._calculate_water(invoice_data)
            else:
                raise ValueError(f"Bilinmeyen fatura tipi: {fatura_tipi}")
        
        except Exception as e:
            logger.error(f"Hesaplama hatası: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def _calculate_electricity(self, invoice_data: Dict[str, Any]) -> Dict[str, Any]:
        """Elektrik faturasından karbon hesapla"""
        tuketim = invoice_data.get('tuketim_kwh', 0)
        
        if tuketim <= 0:
            return {'success': False, 'error': 'Geçersiz tüketim değeri'}
        
        factor = EmissionFactors.get_factor('electricity', self.country_code)
        co2_kg = tuketim * factor
        scope = ISOStandards.categorize_energy_source('electricity')
        uncertainty = ISOStandards.calculate_uncertainty(tuketim, factor)
        comparisons = self._generate_comparisons(co2_kg)
        recommendations = self._generate_recommendations('electricity', tuketim, co2_kg)
        
        return {
            'success': True,
            'energy_type': 'electricity',
            'consumption': {'value': tuketim, 'unit': 'kWh'},
            'emissions': {
                'co2_kg': round(co2_kg, 2),
                'co2_ton': round(co2_kg / 1000, 3),
                'emission_factor': factor,
                'uncertainty': uncertainty
            },
            'ghg_protocol': {'scope': scope, 'category': 'Scope 2 - Indirect Energy'},
            'comparisons': comparisons,
            'recommendations': recommendations,
            'invoice_data': invoice_data,
            'calculation_metadata': ISOStandards.generate_report_metadata()
        }
    
    def _calculate_gas(self, invoice_data: Dict[str, Any]) -> Dict[str, Any]:
        """Doğalgaz faturasından karbon hesapla"""
        tuketim = invoice_data.get('tuketim_m3', 0)
        
        if tuketim <= 0:
            return {'success': False, 'error': 'Geçersiz tüketim değeri'}
        
        factor = EmissionFactors.NATURAL_GAS
        co2_kg = tuketim * factor
        scope = ISOStandards.categorize_energy_source('gas')
        uncertainty = ISOStandards.calculate_uncertainty(tuketim, factor)
        comparisons = self._generate_comparisons(co2_kg)
        recommendations = self._generate_recommendations('gas', tuketim, co2_kg)
        
        return {
            'success': True,
            'energy_type': 'natural_gas',
            'consumption': {'value': tuketim, 'unit': 'm³'},
            'emissions': {
                'co2_kg': round(co2_kg, 2),
                'co2_ton': round(co2_kg / 1000, 3),
                'emission_factor': factor,
                'uncertainty': uncertainty
            },
            'ghg_protocol': {'scope': scope, 'category': 'Scope 1 - Direct Emissions'},
            'comparisons': comparisons,
            'recommendations': recommendations,
            'invoice_data': invoice_data,
            'calculation_metadata': ISOStandards.generate_report_metadata()
        }
    
    def _calculate_water(self, invoice_data: Dict[str, Any]) -> Dict[str, Any]:
        """Su faturasından karbon hesapla"""
        tuketim = invoice_data.get('tuketim_m3', 0)
        
        if tuketim <= 0:
            return {'success': False, 'error': 'Geçersiz tüketim değeri'}
        
        factor = EmissionFactors.WATER
        co2_kg = tuketim * factor
        scope = ISOStandards.categorize_energy_source('water')
        uncertainty = ISOStandards.calculate_uncertainty(tuketim, factor)
        comparisons = self._generate_comparisons(co2_kg)
        recommendations = self._generate_recommendations('water', tuketim, co2_kg)
        
        return {
            'success': True,
            'energy_type': 'water',
            'consumption': {'value': tuketim, 'unit': 'm³'},
            'emissions': {
                'co2_kg': round(co2_kg, 2),
                'co2_ton': round(co2_kg / 1000, 3),
                'emission_factor': factor,
                'uncertainty': uncertainty
            },
            'ghg_protocol': {'scope': scope, 'category': 'Scope 3 - Other Indirect'},
            'comparisons': comparisons,
            'recommendations': recommendations,
            'invoice_data': invoice_data,
            'calculation_metadata': ISOStandards.generate_report_metadata()
        }
    
    def _generate_comparisons(self, co2_kg: float) -> Dict[str, Any]:
        """Karbon emisyonunu somutlaştıran karşılaştırmalar"""
        return {
            'trees_needed': ComparisonConstants.trees_needed(co2_kg),
            'car_km_equivalent': ComparisonConstants.car_km_equivalent(co2_kg),
            'days_of_living': ComparisonConstants.days_of_living(co2_kg),
            'comparisons_text': [
                f"{ComparisonConstants.trees_needed(co2_kg)} ağaç 1 yıl boyunca bu emisyonu emer",
                f"{ComparisonConstants.car_km_equivalent(co2_kg)} km araç yolculuğuna denktir",
                f"Ortalama bir kişinin {ComparisonConstants.days_of_living(co2_kg)} günlük ayak izine eşittir"
            ]
        }
    
    def _generate_recommendations(self, energy_type: str, consumption: float, co2_kg: float) -> list:
        """Enerji tasarrufu ve karbon azaltma önerileri"""
        recommendations = []
        
        if energy_type == 'electricity':
            if consumption > 300:
                recommendations.append({
                    'title': 'LED Ampul Kullanın',
                    'description': 'LED ampuller %80\'e kadar enerji tasarrufu sağlar',
                    'potential_savings_kwh': consumption * 0.15,
                    'potential_savings_co2_kg': co2_kg * 0.15
                })
                recommendations.append({
                    'title': 'Enerji Verimli Cihazlar',
                    'description': 'A+++ etiketli beyaz eşyalar tercih edin',
                    'potential_savings_kwh': consumption * 0.20,
                    'potential_savings_co2_kg': co2_kg * 0.20
                })
            
            recommendations.append({
                'title': 'Stand-by Modunu Kapatın',
                'description': 'Cihazları prize takılı bırakmayın, %10 tasarruf',
                'potential_savings_kwh': consumption * 0.10,
                'potential_savings_co2_kg': co2_kg * 0.10
            })
        
        elif energy_type == 'gas':
            if consumption > 500:
                recommendations.append({
                    'title': 'Termostat Ayarı',
                    'description': '1°C düşük sıcaklık %6 tasarruf sağlar',
                    'potential_savings_m3': consumption * 0.06,
                    'potential_savings_co2_kg': co2_kg * 0.06
                })
                recommendations.append({
                    'title': 'Yalıtım İyileştirme',
                    'description': 'Pencere ve kapı yalıtımı ile %20-30 tasarruf',
                    'potential_savings_m3': consumption * 0.25,
                    'potential_savings_co2_kg': co2_kg * 0.25
                })
            
            recommendations.append({
                'title': 'Kombi Bakımı',
                'description': 'Yıllık kombi bakımı ile %15 verimlilik artışı',
                'potential_savings_m3': consumption * 0.15,
                'potential_savings_co2_kg': co2_kg * 0.15
            })
        
        elif energy_type == 'water':
            recommendations.append({
                'title': 'Su Tasarruflu Musluklar',
                'description': 'Havalandırmalı musluklar %30 tasarruf sağlar',
                'potential_savings_m3': consumption * 0.30,
                'potential_savings_co2_kg': co2_kg * 0.30
            })
        
        return recommendations


if __name__ == "__main__":
    import json
    
    invoice_data = {
        "success": True,
        "fatura_tipi": "gas",
        "tuketim_m3": 923.74,
        "tutar_tl": 20965.0,
        "fatura_tarihi": "10.11.2025"
    }
    
    calculator = CarbonCalculator(country_code='TR')
    result = calculator.calculate_from_invoice(invoice_data)
    
    print(json.dumps(result, indent=2, ensure_ascii=False))