"""
Forest Data Models
==================

Core data structures for forest and tree management: the "data layer" of this
prototype. The names here are generic domain vocabulary and refer to no existing
organisation, product or research project.

Key Concepts:
- TreeSpecies: Enumeration of tree types with CO₂ absorption rates
- GeoLocation: Geographic coordinates for spatial tracking
- Tree: Individual tree records with growth and environmental data
- ForestParcel: Collection of trees forming a managed forest area

CO₂ Absorption Rates:
The per-species rates below are round order-of-magnitude placeholders for a
mature tree in a temperate climate. They are NOT taken from a specific table
in a specific publication, and they must not be used for carbon accounting.
Real absorption depends on age, site, density, management and species mix, and
is estimated with allometric or growth-model methods (see e.g. the IPCC
Guidelines for National Greenhouse Gas Inventories for the accepted approach).
Swap these numbers for sourced values before drawing any conclusion from them.
"""

from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from enum import Enum
from typing import List, Optional


class TreeSpecies(Enum):
    """
    Common tree species with their German names and CO₂ absorption rates.
    
    Each species stores:
    - german_name: The German common name
    - co2_absorption_kg_year: Estimated annual CO₂ absorption in kg
    
    Note: Coffee plants are included for ForestGuard integration (coffee traceability).
    """
    OAK = ("Eiche", 22.0)       # Strong absorber, long-lived
    BEECH = ("Buche", 12.5)     # Common in European forests
    SPRUCE = ("Fichte", 11.0)   # Conifer, fast-growing
    PINE = ("Kiefer", 10.0)     # Drought-resistant conifer
    BIRCH = ("Birke", 5.0)      # Pioneer species
    MAPLE = ("Ahorn", 20.0)     # Good urban tree
    COFFEE = ("Kaffee", 8.0)    # Tropical shrub/small tree
    
    def __init__(self, german_name: str, co2_rate: float):
        self.german_name = german_name
        self.co2_absorption_kg_year = co2_rate


@dataclass
class GeoLocation:
    """
    Geographic coordinates for precise spatial tracking.
    
    Attributes:
        latitude: Decimal degrees (-90 to +90)
        longitude: Decimal degrees (-180 to +180)
        altitude_m: Elevation above sea level in meters (optional)
    
    Used for:
    - Parcel boundary definition
    - Individual tree positioning
    - EUDR compliance (deforestation-free verification)
    """
    latitude: float
    longitude: float
    altitude_m: Optional[float] = None
    
    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return asdict(self)
    
    def __str__(self) -> str:
        alt = f", {self.altitude_m}m" if self.altitude_m else ""
        return f"({self.latitude:.4f}, {self.longitude:.4f}{alt})"


@dataclass
class Tree:
    """
    Individual tree record for forest inventory tracking.
    
    Represents a single tree with:
    - Identification and species classification
    - Planting date for age calculation
    - Physical measurements (height, diameter)
    - Health status for monitoring
    - An optional reference_date to measure the age against, so that
      demos and tests stay reproducible instead of drifting with the clock

    Calculated Properties:
    - age_years: Time since planting
    - total_co2_absorbed_kg: Cumulative carbon sequestration estimate
    """
    tree_id: str
    species: TreeSpecies
    planted_date: datetime
    location: GeoLocation
    height_m: float = 0.0
    diameter_cm: float = 0.0
    health_status: str = "healthy"  # healthy | stressed | diseased | dead
    reference_date: Optional[datetime] = None  # "as of" date; None = wall clock

    @property
    def age_years(self) -> float:
        """
        Calculate tree age in years from planting date.

        Measured against reference_date if one is set, otherwise against the
        current wall clock. Pinning reference_date is what makes a demo
        reproducible: without it, every derived figure drifts with the date
        the code happens to run on.
        """
        planted = self.planted_date.replace(tzinfo=timezone.utc)
        as_of = self.reference_date or datetime.now(timezone.utc)
        if as_of.tzinfo is None:
            as_of = as_of.replace(tzinfo=timezone.utc)
        delta = as_of - planted
        return delta.days / 365.25
    
    @property
    def total_co2_absorbed_kg(self) -> float:
        """
        Estimate total CO₂ absorbed by this tree over its lifetime.
        
        Formula: age_years × species.co2_absorption_kg_year
        
        Note: This is a simplified linear model. Real absorption rates
        vary with tree age (typically lower when young, peak in middle age).
        """
        return self.age_years * self.species.co2_absorption_kg_year
    
    def to_dict(self) -> dict:
        """Convert to dictionary for blockchain/JSON storage."""
        return {
            "tree_id": self.tree_id,
            "species": self.species.name,
            "species_german": self.species.german_name,
            "planted_date": self.planted_date.isoformat(),
            "location": self.location.to_dict(),
            "height_m": self.height_m,
            "diameter_cm": self.diameter_cm,
            "health_status": self.health_status,
            "age_years": round(self.age_years, 2),
            "co2_absorbed_kg": round(self.total_co2_absorbed_kg, 2)
        }


@dataclass
class ForestParcel:
    """
    A forest parcel containing multiple trees - the core unit of this data layer.
    
    Represents a managed forest area with:
    - Unique identification and ownership (via GAIA-X DID)
    - Geographic center point and total area
    - Collection of individual trees
    - Certifications (EUDR, organic, FSC, etc.)
    
    This is the main unit for:
    - Carbon credit calculation
    - EUDR compliance verification
    - Supply chain traceability (ForestGuard)
    - GAIA-X data sharing
    """
    parcel_id: str
    name: str
    owner_did: str  # GAIA-X Decentralized Identifier
    center_location: GeoLocation
    area_hectares: float
    trees: List[Tree] = field(default_factory=list)
    certifications: List[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    
    @property
    def total_co2_absorbed_kg(self) -> float:
        """Total CO₂ absorbed by all trees in this parcel."""
        return sum(tree.total_co2_absorbed_kg for tree in self.trees)
    
    @property
    def tree_count(self) -> int:
        """Number of trees in this parcel."""
        return len(self.trees)
    
    @property
    def trees_per_hectare(self) -> float:
        """Tree density (trees per hectare)."""
        return self.tree_count / self.area_hectares if self.area_hectares > 0 else 0
    
    @property
    def co2_per_hectare(self) -> float:
        """CO₂ absorption density (kg per hectare)."""
        return self.total_co2_absorbed_kg / self.area_hectares if self.area_hectares > 0 else 0
    
    def add_tree(self, tree: Tree) -> None:
        """Add a tree to this parcel."""
        self.trees.append(tree)
    
    def get_species_breakdown(self) -> dict:
        """Get count of trees by species."""
        breakdown = {}
        for tree in self.trees:
            name = tree.species.german_name
            breakdown[name] = breakdown.get(name, 0) + 1
        return breakdown
    
    def to_dict(self) -> dict:
        """Convert to dictionary for blockchain/JSON storage."""
        return {
            "parcel_id": self.parcel_id,
            "name": self.name,
            "owner_did": self.owner_did,
            "center_location": self.center_location.to_dict(),
            "area_hectares": self.area_hectares,
            "tree_count": self.tree_count,
            "total_co2_absorbed_kg": round(self.total_co2_absorbed_kg, 2),
            "certifications": self.certifications,
            "created_at": self.created_at.isoformat(),
            "trees": [tree.to_dict() for tree in self.trees]
        }
    
    def summary_table(self) -> str:
        """Generate a compact summary table for display."""
        lines = [
            f"┌{'─'*50}┐",
            f"│ {'FOREST PARCEL: ' + self.name[:33]:<48} │",
            f"├{'─'*50}┤",
            f"│ ID:     {self.parcel_id:<40} │",
            f"│ Owner:  {self.owner_did[:40]:<40} │",
            f"│ Area:   {self.area_hectares:.1f} ha ({self.trees_per_hectare:.1f} trees/ha) {'':<14} │",
            f"├{'─'*50}┤",
            f"│ 🌳 Trees:    {self.tree_count:<36} │",
            f"│ 🌿 CO₂:      {self.total_co2_absorbed_kg:.2f} kg ({self.co2_per_hectare:.1f}/ha) {'':<10} │",
            f"│ 📜 Certs:    {len(self.certifications):<36} │",
            f"└{'─'*50}┘",
        ]
        return "\n".join(lines)
