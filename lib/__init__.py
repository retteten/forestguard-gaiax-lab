# forestguard-gaiax-lab -- learning prototype
# ===========================================
#
# INDEPENDENT REBUILD. This package is not affiliated with, endorsed by, or
# derived from the Fraunhofer IML project "ForestGuard"
# (https://github.com/fraunhofer-iml/forestguard, Apache-2.0) and contains none
# of its code. The names are reused because the concepts are; nothing else.
#
# Three layers, all simulated in one process:
# - forest data: trees and parcels with a crude CO₂ estimate
# - traceability: a hash-linked chain with a toy proof-of-work (NOT a blockchain
#   in any meaningful sense: no network, no peers, no consensus, no signatures)
# - data exchange: Gaia-X style Self-Descriptions, ODRL policy documents and an
#   Eclipse Dataspace Connector sketched as plain Python objects
#
# Modules:
# - forest_models: Data classes for trees, parcels, and certifications
# - blockchain: Simple blockchain implementation for immutable record-keeping
# - gaiax_integration: GAIA-X Self-Descriptions, contracts, and EDC simulation

from .forest_models import (
    TreeSpecies,
    GeoLocation,
    Tree,
    ForestParcel,
)

from .blockchain import (
    Block,
    ForestGuardBlockchain,
)

from .gaiax_integration import (
    GaiaXParticipant,
    GaiaXServiceOffering,
    GaiaXDataContract,
    GaiaXConnector,
)

__version__ = "0.1.0"
__all__ = [
    # Forest data
    "TreeSpecies", "GeoLocation", "Tree", "ForestParcel",
    # Blockchain
    "Block", "ForestGuardBlockchain",
    # GAIA-X
    "GaiaXParticipant", "GaiaXServiceOffering", "GaiaXDataContract", "GaiaXConnector",
]
