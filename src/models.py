"""Domain models demonstrating OOP Inheritance for CargoCrest Vehicle hierarchy."""

from dataclasses import dataclass
from typing import Optional


class Vehicle:
    """Base class representing a CargoCrest fleet vehicle."""

    vehicle_type: str = "GENERIC"

    def __init__(
        self,
        registration_no: str,
        max_payload_kg: float,
        fuel_type: str,
        home_hub_id: int,
        driver_id: Optional[int] = None,
        vehicle_id: Optional[int] = None,
    ) -> None:
        if max_payload_kg <= 0:
            raise ValueError("Max payload must be greater than 0 kg.")
        self.vehicle_id = vehicle_id
        self.registration_no = registration_no.strip().upper()
        self.max_payload_kg = float(max_payload_kg)
        self.fuel_type = fuel_type.strip().upper()
        self.home_hub_id = int(home_hub_id)
        self.driver_id = int(driver_id) if driver_id is not None else None

    def can_carry(self, weight_kg: float) -> bool:
        """Check if vehicle payload capacity supports the shipment weight."""
        return 0 < weight_kg <= self.max_payload_kg

    def estimate_delivery_cost(self, distance_km: float, weight_kg: float) -> float:
        """Base cost estimation formula overridden by specialized subclasses."""
        return round(50.0 + (distance_km * 8.0) + (weight_kg * 2.0), 2)

    def to_db_tuple(self) -> tuple:
        """Serialize attributes for parameterised SQLite insertion."""
        return (
            self.registration_no,
            self.vehicle_type,
            self.max_payload_kg,
            self.fuel_type,
            self.home_hub_id,
            self.driver_id,
        )

    def __str__(self) -> str:
        return (
            f"[{self.vehicle_type}] {self.registration_no} | "
            f"Cap: {self.max_payload_kg} kg | Fuel: {self.fuel_type} | Hub ID: {self.home_hub_id}"
        )


class Bike(Vehicle):
    """Two-wheeler courier vehicle optimized for fast hyperlocal Delhi parcels."""

    vehicle_type = "BIKE"

    def __init__(
        self,
        registration_no: str,
        home_hub_id: int,
        fuel_type: str = "PETROL",
        max_payload_kg: float = 25.0,
        driver_id: Optional[int] = None,
        vehicle_id: Optional[int] = None,
    ) -> None:
        if max_payload_kg > 35.0:
            raise ValueError("Bike payload cannot exceed 35 kg.")
        super().__init__(
            registration_no=registration_no,
            max_payload_kg=max_payload_kg,
            fuel_type=fuel_type,
            home_hub_id=home_hub_id,
            driver_id=driver_id,
            vehicle_id=vehicle_id,
        )

    def estimate_delivery_cost(self, distance_km: float, weight_kg: float) -> float:
        """Bikes have low per-km running cost and zero highway toll overhead."""
        return round(30.0 + (distance_km * 4.5) + (weight_kg * 1.2), 2)


class Van(Vehicle):
    """Mid-size commercial cargo van for intra-city multi-parcel hub transfers."""

    vehicle_type = "VAN"

    def __init__(
        self,
        registration_no: str,
        home_hub_id: int,
        fuel_type: str = "CNG",
        max_payload_kg: float = 800.0,
        driver_id: Optional[int] = None,
        vehicle_id: Optional[int] = None,
    ) -> None:
        if not (100.0 <= max_payload_kg <= 1500.0):
            raise ValueError("Van payload must be between 100 kg and 1500 kg.")
        super().__init__(
            registration_no=registration_no,
            max_payload_kg=max_payload_kg,
            fuel_type=fuel_type,
            home_hub_id=home_hub_id,
            driver_id=driver_id,
            vehicle_id=vehicle_id,
        )

    def estimate_delivery_cost(self, distance_km: float, weight_kg: float) -> float:
        """Vans balance fuel efficiency with medium bulk load charges."""
        return round(120.0 + (distance_km * 11.0) + (weight_kg * 1.8), 2)


class Truck(Vehicle):
    """Heavy-duty linehaul truck for high-volume inter-hub trunk routes."""

    vehicle_type = "TRUCK"

    def __init__(
        self,
        registration_no: str,
        home_hub_id: int,
        fuel_type: str = "DIESEL",
        max_payload_kg: float = 5000.0,
        driver_id: Optional[int] = None,
        vehicle_id: Optional[int] = None,
    ) -> None:
        if max_payload_kg < 1500.0:
            raise ValueError("Truck payload must be at least 1500 kg.")
        super().__init__(
            registration_no=registration_no,
            max_payload_kg=max_payload_kg,
            fuel_type=fuel_type,
            home_hub_id=home_hub_id,
            driver_id=driver_id,
            vehicle_id=vehicle_id,
        )

    def estimate_delivery_cost(self, distance_km: float, weight_kg: float) -> float:
        """Trucks incur heavy axle/toll fees plus bulk tonnage rates."""
        return round(350.0 + (distance_km * 18.5) + (weight_kg * 2.5), 2)


def create_vehicle_instance(
    vehicle_type: str,
    registration_no: str,
    home_hub_id: int,
    fuel_type: str,
    max_payload_kg: float,
    driver_id: Optional[int] = None,
) -> Vehicle:
    """Factory helper returning the appropriate Vehicle subclass."""
    v_type = vehicle_type.strip().upper()
    mapping = {
        "BIKE": Bike,
        "VAN": Van,
        "TRUCK": Truck,
    }
    if v_type not in mapping:
        raise ValueError(f"Unsupported vehicle type: {vehicle_type}. Choose BIKE, VAN, or TRUCK.")
    return mapping[v_type](
        registration_no=registration_no,
        home_hub_id=home_hub_id,
        fuel_type=fuel_type,
        max_payload_kg=max_payload_kg,
        driver_id=driver_id,
    )


@dataclass
class Shipment:
    """Data model representing a customer parcel shipment."""

    tracking_number: str
    customer_name: str
    weight_kg: float
    hub_id: int
    route_id: int
    vehicle_id: int
    shipment_date: str
    promised_delivery_date: str
    actual_delivery_date: Optional[str] = None
    status: str = "PENDING"
    delay_hours: float = 0.0
    weather_date: Optional[str] = None
