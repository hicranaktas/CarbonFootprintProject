"""
ISO 14067 ve GHG Protocol Standartları
Karbon ayak izi hesaplama metodolojisi
"""

class ISOStandards:
    """
    ISO 14067:2018 ve GHG Protocol standartlarına göre
    karbon ayak izi hesaplama yöntemleri
    """
    
    # Scope tanımları (GHG Protocol)
    SCOPE_1 = "direct_emissions"  # Doğrudan emisyonlar
    SCOPE_2 = "indirect_energy"   # Dolaylı enerji emisyonları
    SCOPE_3 = "other_indirect"    # Diğer dolaylı emisyonlar
    
    @staticmethod
    def calculate_total_emissions(scope1=0, scope2=0, scope3=0):
        """
        Toplam emisyonları hesapla (GHG Protocol)
        
        Args:
            scope1: Scope 1 emisyonlar (kg CO₂)
            scope2: Scope 2 emisyonlar (kg CO₂)
            scope3: Scope 3 emisyonlar (kg CO₂)
        
        Returns:
            dict: Scope bazında emisyonlar
        """
        return {
            'scope_1': scope1,
            'scope_2': scope2,
            'scope_3': scope3,
            'total': scope1 + scope2 + scope3,
            'method': 'GHG Protocol',
            'standard': 'ISO 14067:2018'
        }
    
    @staticmethod
    def categorize_energy_source(energy_type):
        """
        Enerji kaynağını GHG Protocol scope'larına göre kategorize et
        
        Args:
            energy_type: 'electricity', 'gas', 'water'
        
        Returns:
            str: Scope kategorisi
        """
        scope_mapping = {
            'electricity': ISOStandards.SCOPE_2,  # Satın alınan elektrik
            'gas': ISOStandards.SCOPE_1,          # Doğrudan yakma
            'water': ISOStandards.SCOPE_3,        # Diğer dolaylı
        }
        return scope_mapping.get(energy_type, ISOStandards.SCOPE_3)
    
    @staticmethod
    def calculate_uncertainty(consumption, emission_factor):
        """
        Hesaplama belirsizliğini tahmin et (ISO 14067)
        
        Tipik belirsizlik kaynakları:
        - Ölçüm hatası: ±2-5%
        - Emisyon faktörü belirsizliği: ±5-15%
        - Hesaplama yöntemi: ±1-3%
        
        Returns:
            dict: Minimum ve maksimum emisyon değerleri
        """
        emission = consumption * emission_factor
        
        # Konservatif belirsizlik: ±10%
        uncertainty = 0.10
        
        return {
            'nominal': round(emission, 2),
            'min': round(emission * (1 - uncertainty), 2),
            'max': round(emission * (1 + uncertainty), 2),
            'uncertainty_percent': uncertainty * 100
        }
    
    @staticmethod
    def verify_calculation(consumption, emission_factor, result):
        """
        Hesaplamanın doğruluğunu kontrol et
        
        Returns:
            dict: Doğrulama sonucu
        """
        expected = consumption * emission_factor
        difference = abs(result - expected)
        tolerance = 0.01  # %1 tolerans
        
        is_valid = difference / expected < tolerance if expected > 0 else False
        
        return {
            'is_valid': is_valid,
            'expected': round(expected, 2),
            'actual': round(result, 2),
            'difference': round(difference, 2),
            'difference_percent': round((difference / expected * 100) if expected > 0 else 0, 2)
        }
    
    @staticmethod
    def generate_report_metadata():
        """
        Rapor için metadata oluştur (ISO 14067 uyumlu)
        """
        from datetime import datetime
        
        return {
            'calculation_date': datetime.now().isoformat(),
            'standard': 'ISO 14067:2018',
            'methodology': 'GHG Protocol Corporate Standard',
            'version': '1.0',
            'data_quality': 'Primary data from utility bills',
            'geographic_scope': 'Turkey',
            'temporal_scope': 'Monthly',
        }


if __name__ == "__main__":
    # Test
    print("ISO 14067 Standart Test")
    print("=" * 50)
    
    # Örnek: Elektrik tüketimi
    consumption = 500  # kWh
    factor = 0.478     # kg CO₂/kWh
    
    # Belirsizlik hesapla
    uncertainty = ISOStandards.calculate_uncertainty(consumption, factor)
    print(f"\nEmisyon: {uncertainty['nominal']} kg CO₂")
    print(f"Belirsizlik aralığı: {uncertainty['min']} - {uncertainty['max']} kg CO₂")
    
    # Doğrulama
    result = consumption * factor
    verification = ISOStandards.verify_calculation(consumption, factor, result)
    print(f"\nDoğrulama: {'✓ Geçerli' if verification['is_valid'] else '✗ Geçersiz'}")