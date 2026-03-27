"""
Emisyon Katsayıları
Türkiye için güncel emisyon faktörleri
Kaynak: T.C. Çevre, Şehircilik ve İklim Değişikliği Bakanlığı
"""

class EmissionFactors:
    """
    Enerji türlerine göre CO₂ emisyon katsayıları (kg CO₂/birim)
    """
    
    # Türkiye Elektrik Şebekesi Emisyon Faktörü (2024)
    # Kaynak: TEİAŞ - Türkiye Elektrik İletim A.Ş.
    ELECTRICITY_TR = 0.478  # kg CO₂/kWh
    
    # Doğalgaz Emisyon Faktörü
    # Kaynak: IPCC Guidelines
    NATURAL_GAS = 1.963  # kg CO₂/m³ (Sm³ için)
    
    # Su - Doğrudan emisyon yok ama arıtma/pompalama var
    WATER = 0.298  # kg CO₂/m³ (işleme ve dağıtım)
    
    # Alternatif Enerji Kaynakları (ileride kullanılabilir)
    SOLAR = 0.045  # kg CO₂/kWh
    WIND = 0.011  # kg CO₂/kWh
    HYDRO = 0.024  # kg CO₂/kWh
    
    # Ülke bazlı elektrik emisyon faktörleri (opsiyonel)
    ELECTRICITY_BY_COUNTRY = {
        'TR': 0.478,  # Türkiye
        'DE': 0.420,  # Almanya
        'US': 0.417,  # ABD
        'UK': 0.233,  # İngiltere
        'FR': 0.056,  # Fransa (nükleer ağırlıklı)
        'NO': 0.017,  # Norveç (hidroelektrik)
    }
    
    @classmethod
    def get_electricity_factor(cls, country_code='TR'):
        """Ülkeye göre elektrik emisyon faktörünü döndür"""
        return cls.ELECTRICITY_BY_COUNTRY.get(country_code, cls.ELECTRICITY_TR)
    
    @classmethod
    def get_factor(cls, energy_type, country_code='TR'):
        """
        Enerji tipine göre emisyon faktörünü döndür
        
        Args:
            energy_type: 'electricity', 'gas', 'water'
            country_code: Ülke kodu (varsayılan: 'TR')
        
        Returns:
            float: Emisyon faktörü (kg CO₂/birim)
        """
        if energy_type == 'electricity':
            return cls.get_electricity_factor(country_code)
        elif energy_type == 'gas':
            return cls.NATURAL_GAS
        elif energy_type == 'water':
            return cls.WATER
        else:
            raise ValueError(f"Bilinmeyen enerji tipi: {energy_type}")


# Karşılaştırma için sabitler
class ComparisonConstants:
    """Karbon emisyonunu somutlaştırmak için karşılaştırma sabitleri"""
    
    # Bir ağaç yılda ortalama ne kadar CO₂ emer (kg)
    TREE_CO2_ABSORPTION_PER_YEAR = 22  # kg CO₂/yıl/ağaç
    
    # Bir arabanın kilometre başına emisyonu (ortalama)
    CAR_CO2_PER_KM = 0.192  # kg CO₂/km (ortalama benzinli araç)
    
    # Bir uçak yolculuğu (İstanbul-Ankara)
    FLIGHT_ISTANBUL_ANKARA = 73  # kg CO₂ (tek yön)
    
    # Bir kişinin günlük ortalama ayak izi
    DAILY_FOOTPRINT_PER_PERSON = 13.7  # kg CO₂/gün (Türkiye ortalaması)
    
    @classmethod
    def trees_needed(cls, co2_kg):
        """Bu emisyonu nötralize etmek için kaç ağaç gerekir?"""
        return round(co2_kg / cls.TREE_CO2_ABSORPTION_PER_YEAR, 1)
    
    @classmethod
    def car_km_equivalent(cls, co2_kg):
        """Bu emisyon kaç km araç kullanımına denk?"""
        return round(co2_kg / cls.CAR_CO2_PER_KM, 1)
    
    @classmethod
    def days_of_living(cls, co2_kg):
        """Bu emisyon kaç günlük yaşama denk?"""
        return round(co2_kg / cls.DAILY_FOOTPRINT_PER_PERSON, 1)


if __name__ == "__main__":
    # Test
    print(f"Elektrik (TR): {EmissionFactors.ELECTRICITY_TR} kg CO₂/kWh")
    print(f"Doğalgaz: {EmissionFactors.NATURAL_GAS} kg CO₂/m³")
    print(f"Su: {EmissionFactors.WATER} kg CO₂/m³")
    
    # Örnek: 500 kWh elektrik
    co2 = 500 * EmissionFactors.ELECTRICITY_TR
    print(f"\n500 kWh elektrik = {co2} kg CO₂")
    print(f"→ {ComparisonConstants.trees_needed(co2)} ağaç gerekli")
    print(f"→ {ComparisonConstants.car_km_equivalent(co2)} km araç yolculuğuna denk")