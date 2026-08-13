"""
GAIA-X Integration Layer
========================

This module implements GAIA-X concepts for sovereign data exchange in the
European data ecosystem. It provides:

1. Self-Descriptions: Machine-readable service/participant metadata (JSON-LD)
2. Data Contracts: Usage agreements expressed as ODRL policies
3. Connector Simulation: Eclipse Dataspace Connector (EDC) patterns

What this module does NOT do: it builds documents that are *shaped* like the
Gaia-X Trust Framework 22.06 and ODRL examples, as Python dictionaries. Nothing
is signed as a Verifiable Credential, validated against the Gaia-X SHACL shapes,
registered in a catalogue, or enforced by a policy engine. `verify_access()` is
a membership test on a list, not policy evaluation. Treat the output as a
teaching aid for the document structure, not as interoperable artefacts.

GAIA-X Architecture:
┌────────────────────────────────────────────────────────────────────┐
│                         GAIA-X FEDERATION                          │
├────────────────────────────────────────────────────────────────────┤
│  ┌──────────────┐   ┌──────────────┐   ┌──────────────┐           │
│  │  Federated   │   │    Trust     │   │  Compliance  │           │
│  │   Catalog    │   │   Services   │   │   Service    │           │
│  │  (Discovery) │   │   (Notary)   │   │  (GAIA-X)    │           │
│  └──────┬───────┘   └──────┬───────┘   └──────┬───────┘           │
│         │                  │                  │                    │
│         └──────────────────┼──────────────────┘                    │
│                            │                                       │
│              ┌─────────────▼─────────────┐                         │
│              │   Eclipse Dataspace       │                         │
│              │   Connector (EDC)         │                         │
│              │   ──────────────────      │                         │
│              │   • Control Plane         │                         │
│              │   • Data Plane            │                         │
│              │   • Identity (DID/VC)     │                         │
│              └─────────────┬─────────────┘                         │
│                            │                                       │
└────────────────────────────┼───────────────────────────────────────┘
                             │
                    ┌────────▼────────┐
                    │  Your Service   │
                    │  (ForestGuard)  │
                    └─────────────────┘

Key Concepts:
- DID (Decentralized Identifier): did:web:your-domain.example
- Self-Description: JSON-LD metadata about services/participants
- ODRL (Open Digital Rights Language): Usage policy specification
- Verifiable Credentials: Signed digital certificates

Production Resources:
- GAIA-X Hub Germany: https://gaia-x-hub.de
- Eclipse EDC: https://eclipse-edc.github.io/docs/
- GAIA-X Trust Framework: https://gaia-x.eu/trust-framework/
"""

import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import List


@dataclass
class GaiaXParticipant:
    """
    A GAIA-X Participant representing an organization in the ecosystem.
    
    Participants can be:
    - Service Providers (offer data/services)
    - Consumers (use data/services)
    - Federators (operate infrastructure)
    
    Attributes:
        did: Decentralized Identifier (e.g., did:web:company.example.com)
        legal_name: Official company name
        country_code: ISO 3166-1 alpha-2 (DE, FR, EU, etc.)
        registration_number: National business registry number
    
    The Self-Description is used for:
    - Federated catalog registration
    - Trust verification
    - Compliance checking
    """
    did: str
    legal_name: str
    country_code: str
    registration_number: str
    
    def to_self_description(self) -> dict:
        """
        Generate GAIA-X Self-Description in JSON-LD format.
        
        This describes the participant for:
        - Discovery in federated catalogs
        - Trust chain verification
        - Compliance with GAIA-X rules
        
        Based on: GAIA-X Trust Framework 22.06
        """
        return {
            "@context": [
                "https://www.w3.org/2018/credentials/v1",
                "https://registry.gaia-x.eu/v2206/api/shape"
            ],
            "@type": "gx:LegalParticipant",
            "@id": self.did,
            "gx:legalName": self.legal_name,
            "gx:headquarterAddress": {
                "@type": "gx:Address",
                "gx:countryCode": self.country_code
            },
            "gx:legalRegistrationNumber": {
                "@type": "gx:legalRegistrationNumber",
                "gx:local": self.registration_number
            }
        }


@dataclass
class GaiaXServiceOffering:
    """
    A GAIA-X Service Offering describing an available service.
    
    Service offerings are registered in the Federated Catalog
    for discovery by potential consumers.
    
    For ForestGuard, this could offer:
    - Forest parcel traceability data
    - CO₂ absorption records
    - Certification verification APIs
    - Supply chain tracking
    
    Attributes:
        service_id: Unique service identifier
        name: Human-readable service name
        description: Service description
        provider: The GaiaXParticipant offering this service
        data_resources: List of data asset IDs available
        access_type: How to access (API, File, Streaming)
    """
    service_id: str
    name: str
    description: str
    provider: GaiaXParticipant
    data_resources: List[str]
    access_type: str = "API"
    
    def to_self_description(self) -> dict:
        """
        Generate GAIA-X Service Self-Description.
        
        This enables:
        - Service discovery in federated catalogs
        - Automated contract negotiation
        - Compliance verification
        """
        return {
            "@context": [
                "https://www.w3.org/2018/credentials/v1",
                "https://registry.gaia-x.eu/v2206/api/shape"
            ],
            "@type": "gx:ServiceOffering",
            "@id": self.service_id,
            "gx:name": self.name,
            "gx:description": self.description,
            "gx:providedBy": {"@id": self.provider.did},
            "gx:dataResource": self.data_resources,
            "gx:dataAccessType": self.access_type
        }


@dataclass
class GaiaXDataContract:
    """
    A GAIA-X / EDC Data Contract defining terms of data exchange.
    
    Contracts specify:
    - WHO can access (consumer)
    - WHAT they can access (asset_id)
    - HOW they can use it (permissions)
    - WHEN it's valid (time constraints)
    - WHY (purpose limitation)
    
    The contract is enforced by the Eclipse Dataspace Connector
    using ODRL (Open Digital Rights Language) policies.
    
    Common Permissions:
    - read: View the data
    - verify: Check authenticity/validity
    - audit: Full audit access
    - derive: Create derivative works
    - aggregate: Use in aggregated statistics
    """
    contract_id: str
    provider: GaiaXParticipant
    consumer: GaiaXParticipant
    asset_id: str
    purpose: str
    permissions: List[str]
    valid_from: datetime
    valid_until: datetime
    
    def to_odrl_policy(self) -> dict:
        """
        Generate ODRL (Open Digital Rights Language) policy.
        
        ODRL is the W3C standard for expressing digital rights.
        The EDC uses this for policy enforcement.
        
        Structure:
        - Agreement: The contract type
        - assigner/assignee: Provider/Consumer
        - permission: What's allowed + constraints
        """
        return {
            "@context": "http://www.w3.org/ns/odrl.jsonld",
            "@type": "Agreement",
            "uid": self.contract_id,
            "assigner": self.provider.did,
            "assignee": self.consumer.did,
            "target": self.asset_id,
            "permission": [
                {
                    "action": perm,
                    "constraint": [
                        {
                            "leftOperand": "dateTime",
                            "operator": "gteq",
                            "rightOperand": self.valid_from.isoformat()
                        },
                        {
                            "leftOperand": "dateTime",
                            "operator": "lteq",
                            "rightOperand": self.valid_until.isoformat()
                        },
                        {
                            "leftOperand": "purpose",
                            "operator": "eq",
                            "rightOperand": self.purpose
                        }
                    ]
                }
                for perm in self.permissions
            ]
        }
    
    def summary_table(self) -> str:
        """Generate a compact contract summary."""
        lines = [
            f"┌{'─'*55}┐",
            f"│ {'GAIA-X DATA CONTRACT':<53} │",
            f"├{'─'*55}┤",
            f"│ ID: {self.contract_id[:48]:<50} │",
            f"│ Provider: {self.provider.legal_name[:43]:<44} │",
            f"│ Consumer: {self.consumer.legal_name[:43]:<44} │",
            f"├{'─'*55}┤",
            f"│ Asset:   {self.asset_id:<44} │",
            f"│ Purpose: {self.purpose:<44} │",
            f"│ Permissions: {', '.join(self.permissions):<40} │",
            f"├{'─'*55}┤",
            f"│ Valid: {self.valid_from.strftime('%Y-%m-%d')} → {self.valid_until.strftime('%Y-%m-%d'):<30} │",
            f"└{'─'*55}┘",
        ]
        return "\n".join(lines)


class GaiaXConnector:
    """
    Simulated Eclipse Dataspace Connector (EDC) for GAIA-X integration.
    
    The EDC is the technical backbone for GAIA-X data exchange:
    
    ┌─────────────────────────────────────────────────────┐
    │              ECLIPSE DATASPACE CONNECTOR            │
    ├─────────────────────────────────────────────────────┤
    │  ┌─────────────────┐    ┌─────────────────┐        │
    │  │  Control Plane  │    │   Data Plane    │        │
    │  │  ─────────────  │    │  ─────────────  │        │
    │  │  • Catalog      │    │  • Transfer     │        │
    │  │  • Contracts    │◄──►│  • Transform    │        │
    │  │  • Policies     │    │  • Encrypt      │        │
    │  └─────────────────┘    └─────────────────┘        │
    │           │                                         │
    │           ▼                                         │
    │  ┌─────────────────┐                               │
    │  │  Identity Hub   │                               │
    │  │  (DID + VC)     │                               │
    │  └─────────────────┘                               │
    └─────────────────────────────────────────────────────┘
    
    This simulation provides:
    - Service registration (Federated Catalog)
    - Contract negotiation
    - Access verification
    
    For production, deploy the real EDC:
    https://github.com/eclipse-edc/Connector
    """
    
    def __init__(self, participant: GaiaXParticipant):
        """
        Initialize connector for a GAIA-X participant.
        
        Args:
            participant: The organization operating this connector
        """
        self.participant = participant
        self.catalog: List[GaiaXServiceOffering] = []
        self.contracts: List[GaiaXDataContract] = []
    
    def register_service(self, service: GaiaXServiceOffering) -> str:
        """
        Register a service in the federated catalog.
        
        In production, this would:
        1. Validate the Self-Description
        2. Submit to GAIA-X Compliance Service
        3. Publish to Federated Catalog
        
        Returns:
            Confirmation message
        """
        self.catalog.append(service)
        return f"✓ Service registered: {service.name}"
    
    def negotiate_contract(
        self,
        consumer: GaiaXParticipant,
        asset_id: str,
        purpose: str,
        permissions: List[str],
        duration_days: int = 365
    ) -> GaiaXDataContract:
        """
        Negotiate a data contract with a consumer.
        
        In production, this involves:
        1. Consumer sends ContractRequest
        2. Provider evaluates against policies
        3. If acceptable, ContractAgreement created
        4. Both parties sign (Verifiable Credentials)
        
        Args:
            consumer: The requesting organization
            asset_id: Which data asset to share
            purpose: Usage purpose (for policy enforcement)
            permissions: List of allowed actions
            duration_days: Contract validity period
            
        Returns:
            The negotiated GaiaXDataContract
        """
        now = datetime.now(timezone.utc)
        contract = GaiaXDataContract(
            contract_id=f"contract:{uuid.uuid4()}",
            provider=self.participant,
            consumer=consumer,
            asset_id=asset_id,
            purpose=purpose,
            permissions=permissions,
            valid_from=now,
            valid_until=now.replace(year=now.year + (duration_days // 365))
        )
        self.contracts.append(contract)
        return contract
    
    def verify_access(self, contract_id: str, action: str) -> bool:
        """
        Verify if an action is permitted under a contract.
        
        The EDC enforces this at the data plane level,
        checking each data request against:
        1. Contract validity (time constraints)
        2. Permitted actions
        3. Purpose constraints
        
        Args:
            contract_id: The contract to check
            action: The requested action (read, verify, etc.)
            
        Returns:
            True if permitted, False otherwise
        """
        for contract in self.contracts:
            if contract.contract_id == contract_id:
                now = datetime.now(timezone.utc)
                if contract.valid_from <= now <= contract.valid_until:
                    return action in contract.permissions
        return False
    
    def get_access_summary(self, contract_id: str) -> dict:
        """Get summary of permissions for a contract."""
        actions = ["read", "verify", "audit", "derive", "delete"]
        return {
            action: "✓" if self.verify_access(contract_id, action) else "✗"
            for action in actions
        }
